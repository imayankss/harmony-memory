"""SQLite memory store. Every read and write takes user_id from the app, never from the model (A5, N2)."""
import sqlite3
import uuid
from pathlib import Path
from datetime import date, datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    text TEXT NOT NULL,
    kind TEXT NOT NULL,
    scope TEXT,
    subject TEXT NOT NULL DEFAULT 'user',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    expires_at TEXT
);
CREATE INDEX IF NOT EXISTS memories_user ON memories(user_id);
CREATE TABLE IF NOT EXISTS processed_conversations (
    conversation_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    processed_at TEXT NOT NULL,
    PRIMARY KEY (conversation_id, user_id)
);
CREATE TABLE IF NOT EXISTS list_views (
    user_id TEXT PRIMARY KEY,
    viewed_at TEXT NOT NULL
);
"""

FIELDS = ("text", "kind", "scope", "subject", "expires_at")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path=":memory:"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        # F3 (Mayank, 9 Dec): overwrite deleted rows in the file instead of leaving them in free pages.
        self.db.execute("PRAGMA secure_delete = ON")
        self.db.executescript(SCHEMA)
        # F7: texts deleted while an extraction is running, per running extraction. Held in memory only, and
        # dropped when that extraction ends, so no label of a deleted memory is ever kept (D7).
        # shortcut: in-process only; extractions in another process need a shared lock or queue instead.
        self._watchers = {}

    def watch_deletes(self, user_id):
        seen = []
        self._watchers.setdefault(user_id, []).append(seen)
        return seen

    def unwatch_deletes(self, user_id, seen):
        self._watchers[user_id].remove(seen)

    def mark_listed(self, user_id, now=None):
        """X17: record that the user looked at their memory list; returns when they last looked (None if never)."""
        row = self.db.execute("SELECT viewed_at FROM list_views WHERE user_id = ?", (user_id,)).fetchone()
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO list_views VALUES (?, ?)", (user_id, now or _now()))
        return row["viewed_at"] if row else None

    def list(self, user_id):
        rows = self.db.execute("SELECT * FROM memories WHERE user_id = ? ORDER BY created_at, rowid", (user_id,))
        return [dict(r) for r in rows]

    def get(self, user_id, memory_id):
        row = self.db.execute("SELECT * FROM memories WHERE user_id = ? AND id = ?", (user_id, memory_id)).fetchone()
        return dict(row) if row else None

    def add(self, user_id, text, kind, scope=None, subject="user", expires_at=None, now=None):
        now = now or _now()
        mid = uuid.uuid4().hex[:12]
        with self.db:
            self.db.execute(
                "INSERT INTO memories VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (mid, user_id, text, kind, scope, subject, now, now, expires_at),
            )
        return mid

    def update(self, user_id, memory_id, now=None, **changes):
        """Replace the given fields of one row; no old version is kept (D4)."""
        changes = {k: v for k, v in changes.items() if k in FIELDS}
        if not changes:
            return False
        sets = ", ".join(f"{k} = ?" for k in changes)
        with self.db:
            cur = self.db.execute(
                f"UPDATE memories SET {sets}, updated_at = ? WHERE user_id = ? AND id = ?",
                (*changes.values(), now or _now(), user_id, memory_id),
            )
        return cur.rowcount == 1

    def delete(self, user_id, memory_id):
        """Hard delete, no label kept (D7)."""
        row = self.get(user_id, memory_id)
        with self.db:
            cur = self.db.execute("DELETE FROM memories WHERE user_id = ? AND id = ?", (user_id, memory_id))
        if cur.rowcount == 1:
            for seen in self._watchers.get(user_id, []):
                seen.append(row["text"])
        return cur.rowcount == 1

    def purge_expired(self, user_id, today: date):
        """Expired memories are hard-deleted (D5). expires_at is the first day the memory is no longer valid."""
        with self.db:
            cur = self.db.execute(
                "DELETE FROM memories WHERE user_id = ? AND expires_at IS NOT NULL AND expires_at <= ?",
                (user_id, today.isoformat()),
            )
        return cur.rowcount

    def is_processed(self, user_id, conversation_id):
        return self.db.execute(
            "SELECT 1 FROM processed_conversations WHERE user_id = ? AND conversation_id = ?",
            (user_id, conversation_id),
        ).fetchone() is not None

    def mark_processed(self, user_id, conversation_id, now=None):
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO processed_conversations VALUES (?, ?, ?)",
                (conversation_id, user_id, now or _now()),
            )
