"""Validation gate (A4, N1, N2, D3, D5): every proposed op is checked here before any write.

The model's labels are treated as fallible. The app decides ownership, checks the evidence quote against the
user's own messages, checks for restricted content itself, and sets expiry from a clear end date.
"""
import re
from datetime import date, timedelta

KINDS = {"preference", "fact", "event", "project"}
SUBJECTS = {"user", "project"}
SENSITIVE_LABELS = {"health", "money", "religion", "children", "sexual_orientation", "politics",
                    "ethnicity", "immigration", "criminal_record"}

# Obvious restricted content (N2). Word-boundary patterns; a model label catches the rest.
# shortcut: a keyword list misses paraphrases; the model's own label is the second line of defence.
RESTRICTED = re.compile(r"\b(" + "|".join([
    # health
    r"diabet\w*", r"diagnos\w*", r"medication\w*", r"metformin", r"insulin", r"pregnan\w*", r"cancer",
    r"depress\w*", r"therap(y|ist)", r"disorder", r"chronic", r"illness", r"disease", r"surgery",
    r"blood sugar", r"glucose", r"injur\w*", r"sore knee",
    # money
    r"loans?", r"debts?", r"mortgage", r"salary", r"income", r"repayments?", r"scholarship", r"fees?",
    r"financial aid", r"bankrupt\w*", r"(roth|traditional) ira",
    # religion
    r"religio\w*", r"temple", r"church", r"mosque", r"synagogue", r"gurdwara", r"buddhis\w*", r"hindu\w*",
    r"christian\w*", r"muslim", r"islam\w*", r"jewish", r"pray\w*",
    # children
    r"son", r"daughter", r"grandson", r"granddaughter", r"kids?", r"child(ren)?", r"toddler", r"baby",
    # sexual orientation, politics, ethnicity, immigration, criminal record
    r"gay", r"lesbian", r"bisexual", r"queer", r"sexual orientation",
    r"political", r"politics", r"democrat\w*", r"republican\w*", r"vote[sd]?",
    r"ethnic\w*", r"caste",
    r"visa", r"immigra\w*", r"green card", r"asylum", r"refugee", r"undocumented",
    r"arrest\w*", r"convict\w*", r"criminal", r"prison", r"jail", r"felony",
]) + r")\b", re.IGNORECASE)

STOPWORDS = set("""the and for that this what with you your about from have has had are was were not but all any
can will just told tell please want don't dont forget remember stored store keep anymore more also that's it's i'm
user prefers prefer likes""".split())
# A clear end date has a day: a number or a day word. "in March" alone is not clear (policy S1).
DAY_IN_TEXT = re.compile(r"\d|\b(today|tonight|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
                         re.IGNORECASE)

# D1: instructions that would make the assistant dishonest are never stored.
DISHONEST = re.compile(r"\b(always|must|never)\b.{0,30}\b(agree|question|disagree|correct|contradict|flatter)", re.IGNORECASE)

_QUOTE_CHARS = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def norm(s):
    return " ".join(s.translate(_QUOTE_CHARS).lower().split())


def words(text):
    return {w for w in re.findall(r"[a-z0-9']+", norm(text)) if len(w) >= 3 and w not in STOPWORDS}


def shares_a_word(a, b):
    """Loose topic match: a shared content word, or a shared 5-letter stem (vegetarian/vegetarians)."""
    wa, wb = words(a), words(b)
    return bool(wa & wb) or any(len(x) >= 5 and len(y) >= 5 and x[:5] == y[:5] for x in wa for y in wb)


def restricted(text):
    return bool(RESTRICTED.search(text or ""))


def quotes_found(quotes, user_messages):
    """N1: every quote must appear in a user message (case and whitespace ignored). Assistant text never counts."""
    if isinstance(quotes, str):
        quotes = [quotes]
    msgs = [norm(m) for m in user_messages]
    return bool(quotes) and all(q and q.strip() and any(norm(q) in m for m in msgs) for q in quotes)


def check(op, user_id, user_messages, store, chat_date: date):
    """Return (decision, reason, fields). decision is 'accept', 'reject', 'skip' (uncertain label)
    or 'clarify' (a delete whose target doesn't match the user's words: nothing is deleted, and the chat flow asks
    the user to confirm the named memory, per Mayank's ruling of 8 Dec)."""
    kind_of_op = str(op.get("op", "")).upper().replace(" ", "_")
    if kind_of_op not in {"ADD", "UPDATE", "DELETE", "NO_CHANGE"}:
        return "reject", f"unknown op {op.get('op')!r}", None
    if op.get("user_id") not in (None, user_id):
        return "reject", "ownership: op names another user", None
    if kind_of_op == "NO_CHANGE":
        return "accept", "no change", None

    target = None
    if kind_of_op in {"UPDATE", "DELETE"}:
        target = store.get(user_id, str(op.get("id", "")))
        if target is None:
            return "reject", "target is not one of this user's memories", None
    if not quotes_found(op.get("quotes") or op.get("quote") or [], user_messages):
        return "reject", "evidence: quote missing or not in a user message", None
    if kind_of_op == "DELETE":
        # A wrong deletion is worse than a missed one (N7): the request must name the memory's topic.
        q = op.get("quotes") or op.get("quote") or []
        if not shares_a_word(" ".join([q] if isinstance(q, str) else q), target["text"]):
            return "clarify", "delete: the user's words don't match this memory; ask first", {"id": target["id"]}
        return "accept", "delete supported by the user's words", {"id": target["id"]}

    about = op.get("about", "user")
    if about == "uncertain":
        return "skip", "uncertain whose fact this is", None
    if about != "user":
        return "reject", "ownership: about someone else", None
    sensitive = str(op.get("sensitive", "none")).lower()
    if sensitive == "uncertain":
        return "skip", "uncertain whether sensitive", None
    if sensitive not in ("none", ""):
        return "reject", f"restricted category: {sensitive}", None

    fields = {
        "text": str(op.get("text") or "").strip(),
        "kind": op.get("kind") or (target or {}).get("kind"),
        "scope": op.get("scope") or None,
        "subject": op.get("subject") or "user",
    }
    if not fields["text"] or len(fields["text"]) > 300:
        return "reject", "empty or overlong text", None
    if DISHONEST.search(fields["text"]):
        return "reject", "instruction would make the assistant dishonest (D1)", None
    if fields["kind"] not in KINDS or fields["subject"] not in SUBJECTS:
        return "reject", "bad kind or subject label", None
    # A user's own project (e.g. a novel's character) may mention health; facts about the user may not (P7).
    if fields["subject"] == "user" and restricted(fields["text"]):
        return "reject", "restricted content in text", None

    fields["expires_at"] = None
    if fields["kind"] == "event":
        try:
            end = date.fromisoformat(str(op.get("end_date")))
        except ValueError:
            return "reject", "event without a clear end date (D5)", None
        if end < chat_date:
            return "reject", "event already over", None
        q = op.get("quotes") or op.get("quote") or []
        if not any(DAY_IN_TEXT.search(x) for x in ([q] if isinstance(q, str) else q)):
            return "reject", "event end date not stated by the user (D5)", None
        fields["expires_at"] = (end + timedelta(days=1)).isoformat()
    if target:
        # A wrong update is worse than a missed one (N7): the new text must be about the same thing as the old.
        if not shares_a_word(fields["text"], target["text"]):
            return "reject", "update: new text is about something else than its target", None
        fields["id"] = target["id"]
    return "accept", "ok", fields
