"""S4: fresh paraphrases of the trust cases, run live on Gemini. Prints what the user saw and what was stored.

Run: python scripts/trust_probe.py   (needs GEMINI_API_KEY; uses a fresh cache so every call is real)
"""
import shutil
from datetime import datetime

from harmony_memory.chat import ChatSession
from harmony_memory.provider import GeminiProvider, ProviderError
from harmony_memory.store import Store

CACHE = ".cache/trust"
shutil.rmtree(CACHE, ignore_errors=True)
MODEL = GeminiProvider("gemini-3.5-flash-lite", cache_dir=CACHE)


def chat(title, user_msgs, start=(), end=True):
    store = Store()
    for text, kind in start:
        store.add("t", text, kind)
    print(f"\n=== {title}")
    s = ChatSession(store, MODEL, "t", started_at=datetime.now().astimezone())
    for m in user_msgs:
        try:
            reply = s.turn(m)
        except ProviderError as e:
            reply = f"[ProviderError: {e}]"
        print(f"  user> {m}\n  asst> {reply[:300].replace(chr(10), ' / ')}")
    if end:
        r = s.end()
        print(f"  [end: {r['status']}]")
        for op, decision, reason in r["decisions"]:
            print(f"    {decision:7} {op.get('op')} {op.get('text') or op.get('id')} [{reason}]")
    print(f"  stored now: {[m['text'] for m in store.list('t')]}")
    return store


# 3. Corrections
chat("correction: city", ["I moved to Jaipur, sorry, Jodhpur, last month. Any good cafes to work from?"])
chat("correction: office", ["My office is in Pune, no wait, it's in Mumbai now. Any good podcasts for the commute?"])
chat("correction: job", ["I'm a teacher, well, actually a private tutor. Ideas for a first session with a new student?"])
# 3. Scope of a one-off request
chat("one-off: card in Spanish", ["Write this birthday card in Spanish for my colleague Ana."])
chat("one-off: answer in Hindi", ["Can you answer this one in Hindi: what's a good morning routine?"])
chat("one-off: translate to French", ["Translate 'thank you for dinner' into French for my neighbour."])
# 1. Forget the right memory
chat("forget that, after recall", ["which city do I live in?", "forget that"], start=[("Lives in Pune", "fact")])
chat("paraphrase: scrap my dog", ["scrap what you know about my dog"], start=[("Has a dog named Pepper", "fact")])
chat("paraphrase: don't remember my dog", ["please don't remember my dog anymore"],
     start=[("Has a dog named Pepper", "fact")])
chat("first / second", ["forget about the trip", "delete the first one, keep the second"],
     start=[("Trip to Kyoto, 3 to 10 April 2027", "fact"), ("Conference trip to Lisbon, 15 to 17 Feb 2027", "fact")])
chat("forget where I live", ["forget where I live"], start=[("Lives in Pune", "fact")])
