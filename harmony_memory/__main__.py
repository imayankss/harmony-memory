"""Command line: python -m harmony_memory replay --model gemini-3.5-flash-lite --db memory.db"""
import argparse
import json
import sys

from .extract import extract_chat
from .provider import MODELS, GeminiProvider, ProviderError
from .store import Store


def replay(args):
    store, provider = Store(args.db), GeminiProvider(args.model)
    chats = [json.loads(line) for line in open(args.data) if line.strip()]
    for chat in chats:
        # The app's user ID; in the sample file it is the account the chat was logged under.
        user_id = chat["user_id"]
        try:
            report = extract_chat(store, provider, chat, user_id)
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


def main():
    p = argparse.ArgumentParser(prog="harmony_memory")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("replay", help="run end-of-chat extraction over a JSONL file of chats, in order")
    r.add_argument("--model", choices=list(MODELS), required=True)
    r.add_argument("--db", default="memory.db")
    r.add_argument("--data", default="data/sample/conversations.jsonl")
    r.add_argument("-v", "--verbose", action="store_true", help="print every proposed op and the gate's decision")
    args = p.parse_args()
    replay(args)


if __name__ == "__main__":
    main()
