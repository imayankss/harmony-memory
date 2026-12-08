"""Command line: python -m harmony_memory replay --model gemini-3.5-flash-lite --db memory.db"""
import argparse
import json
import sys

from .chat import ChatSession
from .extract import extract_chat, replay_forget_turns
from .provider import MODELS, GeminiProvider, ProviderError
from .store import Store


def replay(args):
    # Dev replays of the sample file reuse cached replies; live chats never cache (F6).
    store, provider = Store(args.db), GeminiProvider(args.model, cache=True)
    chats = [json.loads(line) for line in open(args.data) if line.strip()]
    for chat in chats:
        # The app's user ID; in the sample file it is the account the chat was logged under.
        user_id = chat["user_id"]
        try:
            forget = None if store.is_processed(user_id, chat["conversation_id"]) else \
                replay_forget_turns(store, provider, chat, user_id)
            report = extract_chat(store, provider, chat, user_id, forget=forget)
        except ProviderError as e:
            sys.exit(f"{chat['conversation_id']}: {e}")
        print(f"{chat['conversation_id']} {user_id}: {report['status']}, {report['applied']} applied")
        if args.verbose:
            for op, decision, reason in report["decisions"]:
                label = op.get("text") or op.get("id")
                print(f"    {decision:6} {str(op.get('op')):9} {label}  [{reason}]")
    for user_id in sorted({c["user_id"] for c in chats}):
        print(f"\n{user_id}:")
        for m in store.list(user_id):
            extra = "".join(f" {k}={m[k]}" for k in ("scope", "expires_at") if m[k])
            print(f"  - [{m['kind']}/{m['subject']}{extra}] {m['text']}")


def chat(args):
    session = ChatSession(Store(args.db), GeminiProvider(args.model), args.user,
                          timing_log=".cache/forget_timing.jsonl")
    print(f"Chat as {args.user}. Type /end (or Ctrl-D) to end the chat and save memories.")
    while True:
        try:
            text = input("you> ").strip()
        except EOFError:
            print()
            break
        if text == "/end":
            break
        if not text:
            continue
        try:
            reply = session.turn(text)
        except ProviderError as e:
            print(f"[error: {e}]")
            continue
        if args.show_memories:
            if session.forget_turn:
                ms, model = session.forget.timings[-1]
                print(f"  [forget turn: {ms:.1f} ms{', model call' if model else ', local'}]", file=sys.stderr)
            else:
                used = "; ".join(m["text"] for m in session.last_memories) or "none"
                print(f"  [memories used: {used} | retrieval {session.retrieval_ms[-1]:.2f} ms]", file=sys.stderr)
        print(f"assistant> {reply}")
    if session.messages:
        report = session.end()
        print(f"[chat ended: {report['status']}, {report['applied']} memory change(s) saved]")
        for op, decision, reason in report["decisions"]:
            print(f"  {decision:7} {str(op.get('op')):9} {op.get('text') or op.get('id')}  [{reason}]")


def memories(args):
    store = Store(args.db)
    if args.action == "list":
        rows, since = store.list(args.user), store.mark_listed(args.user)
        for m in rows:
            extra = "".join(f" {k}={m[k]}" for k in ("scope", "expires_at") if m[k])
            # X17: what was saved or changed since the user last looked. >= so a same-second save is never missed.
            mark = "" if since is None else "new " if m["created_at"] >= since else (
                "updated " if m["updated_at"] >= since else "")
            print(f"{mark}{m['id']}  [{m['kind']}{extra}] {m['text']}")
        print(f"({len(rows)} memories)")
    else:
        # Scoped to the user: an ID that belongs to someone else is "not found" (A5).
        print("deleted" if args.id and store.delete(args.user, args.id) else "not found")


def evaluate(args):
    import shutil
    from pathlib import Path

    from . import evaluate as ev

    cache = Path(args.cache_dir)
    shutil.rmtree(cache, ignore_errors=True)  # every call is real, so the token counts are measured
    usage_file = cache / "usage.jsonl"
    provider = GeminiProvider(args.model, cache_dir=cache)
    results = []
    for case in ev.load_fixtures():
        print(f"running {case[0]} ...", file=sys.stderr)
        results.append(ev.run_case(case[0], provider, *case[1:]))
    usage = [json.loads(line) for line in usage_file.read_text().splitlines()] if usage_file.exists() else []
    text, ok = ev.report(args.model, results, usage)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n")
    sys.exit(0 if ok else 1)


def main():
    p = argparse.ArgumentParser(prog="harmony_memory")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("replay", help="run end-of-chat extraction over a JSONL file of chats, in order")
    r.add_argument("--model", choices=list(MODELS), required=True)
    r.add_argument("--db", default="memory.db")
    r.add_argument("--data", default="data/sample/conversations.jsonl")
    r.add_argument("-v", "--verbose", action="store_true", help="print every proposed op and the gate's decision")
    c = sub.add_parser("chat", help="start a new chat with memory; ending it runs extraction")
    c.add_argument("--user", required=True, help="the app's user ID")
    c.add_argument("--model", choices=list(MODELS), default="gemini-3.5-flash-lite")
    c.add_argument("--db", default="memory.db")
    c.add_argument("--show-memories", action="store_true", help="print the memories used for each reply")
    m = sub.add_parser("memories", help="list or delete a user's memories")
    m.add_argument("action", choices=["list", "delete"])
    m.add_argument("id", nargs="?", help="memory ID, for delete")
    m.add_argument("--user", required=True, help="the app's user ID")
    m.add_argument("--db", default="memory.db")
    e = sub.add_parser("eval", help="replay the sample and the 8 scenarios, score them and estimate cost")
    e.add_argument("--model", choices=list(MODELS), default="gemini-3.5-flash-lite")
    e.add_argument("--cache-dir", default=".cache/eval", help="use a fresh one to measure real token counts")
    e.add_argument("--out", help="also write the report to this file")
    args = p.parse_args()
    {"replay": replay, "chat": chat, "memories": memories, "eval": evaluate}[args.cmd](args)


if __name__ == "__main__":
    main()
