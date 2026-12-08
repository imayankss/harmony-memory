"""Retrieval on the reply path (A6, N3, D6, D9): local rules only, no model call, no embeddings.

- Unscoped answer preferences (scope "all" or none) always apply.
- A scoped preference applies only when the message is clearly about its topic; unclear topic -> left out.
- Other memories (facts, events, projects) are used only when they share a topic or a content word with the message.
- "What do you remember about me?" returns everything.
"""
import re
import time
from datetime import date

from .gate import shares_a_word, words

# shortcut: a hand-written topic lexicon; add a local embedding model only if S4 shows meaningful misses (N3).
TOPICS = {
    "food": "recipe recipes cook cooking dinner lunch breakfast meal meals dish snack eat eating food ingredient "
            "ingredients bake baking vegetarian vegan cilantro diet restaurant restaurants cafe bakery bakeries "
            "kitchen menu croissant croissants butter",
    "running": "run runs running runner marathon jog jogging pace race km kilometres kilometers miles mile "
               "long-run training",
    "code": "code coding function functions python script program programming bug debug sql class api "
            "javascript typescript pandas csv",
    "workouts": "workout workouts exercise exercises gym fitness training strength cardio yoga stretch",
    "options": "options ideas names suggestions suggest alternatives choices list caption captions",
    "place": "near nearby local around city town neighbourhood neighborhood weather restaurants coworking "
             "commute move moved lives live",
    "study": "exam exams study studying course semester sem lecture explain explanation dbms database sql "
             "normalization transactions",
    "work": "job jobs career work portfolio resume cv interview role designer colleague client",
    "writing": "novel chapter story scene character characters editor draft writing write plot dialogue book",
    "business": "shop bakery customers sign hours opening instagram caption sales menu",
    "travel": "trip travel flight pack packing holiday holidays wedding visit",
}
TOPIC_WORDS = {t: set(ws.split()) for t, ws in TOPICS.items()}
SCOPE_ALIASES = {"recipes": "food", "recipe": "food", "cooking": "food", "running distances": "running",
                 "running": "running", "code": "code", "coding": "code", "workouts": "workouts",
                 "exercise": "workouts", "options": "options"}
GLOBAL_SCOPES = {None, "", "all", "global", "every topic", "everything"}
REMEMBER_ALL = re.compile(r"\bwhat (do|did) you (remember|know) about me\b|\b(list|show) (my|your) memor",
                          re.IGNORECASE)
MAX_CONTEXTUAL = 5
# G4 (Mayank, 9 Dec): text the user will send to someone else gets only the memories it names (D6).
FOR_OTHERS = re.compile(r"\b(?:email|e-mail|message|letter|note|text|post|caption|card|reply|bio|invite|toast)\s+"
                        r"(?:to|for)\b|\b(?:linkedin|instagram|facebook|twitter) post\b", re.IGNORECASE)


def topics(text):
    ws = words(text)
    return {t for t, vocab in TOPIC_WORDS.items() if ws & vocab}


def scope_topic(scope):
    s = (scope or "").strip().lower()
    return SCOPE_ALIASES.get(s) or next((t for t, vocab in TOPIC_WORDS.items() if words(s) & vocab), None)


def retrieve(store, user_id, message, today: date, hidden=()):
    """Return (memories to put in the reply prompt, elapsed ms). hidden: ids waiting on "Delete these?" (D7)."""
    started = time.perf_counter()
    store.purge_expired(user_id, today)
    memories = [m for m in store.list(user_id) if m["id"] not in hidden]
    if REMEMBER_ALL.search(message):
        return memories, (time.perf_counter() - started) * 1000
    msg_topics = topics(message)
    for_others = bool(FOR_OTHERS.search(message))
    chosen, contextual = [], []
    for m in memories:
        if m["kind"] == "preference":
            if (m["scope"] or "").strip().lower() in GLOBAL_SCOPES:
                chosen.append(m)
            elif scope_topic(m["scope"]) in msg_topics:
                chosen.append(m)
        elif for_others:
            # Named means a real shared word ("bakery"), not a filler like "new".
            if {w for w in words(m["text"]) & words(message) if len(w) >= 4} or \
                    shares_a_word(m["text"], " ".join(w for w in words(message) if len(w) >= 5)):
                contextual.append(m)
        elif topics(m["text"]) & msg_topics or shares_a_word(m["text"], message):
            contextual.append(m)
    return chosen + contextual[:MAX_CONTEXTUAL], (time.perf_counter() - started) * 1000
