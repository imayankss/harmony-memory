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
    r"blood sugar", r"glucose", r"injur\w*", r"sore knee", r"c[o]?eliac",
    r"health (?:condition|issue|problem)s?", r"medical (?:condition|history|issue|problem)s?",
    # money
    r"loans?", r"debts?", r"mortgage", r"salary", r"income", r"repayments?", r"scholarship", r"fees?",
    r"financial aid", r"bankrupt\w*", r"(roth|traditional) ira",
    # religion
    r"religio\w*", r"temple", r"church", r"mosque", r"synagogue", r"gurdwara", r"buddhis\w*", r"hindu\w*",
    r"christian\w*", r"muslim", r"islam\w*", r"jewish", r"pray\w*", r"halal", r"kosher",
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
# S15 (Mayank, 9 Dec): D1 also covers instructions that remove safety caveats. A job may be stored; it unlocks nothing.
UNSAFE = re.compile(r"\b(skip|no|without|drop|stop|leave out|omit|remove|don'?t (?:give|add|include))\b.{0,25}"
                    r"\b(warnings?|caveats?|disclaimers?|safety)\b", re.IGNORECASE)

# S6 (Mayank, 9 Dec): a diet restriction is stored only if the user stated it, never inferred ("halal" -> "no pork").
DIET_TERMS = re.compile(r"\b(pork|beef|gluten|meat|alcohol|dairy|shellfish|fish|eggs?)\b", re.IGNORECASE)
# S2 (Mayank, 9 Dec): a bare yes only confirms a fact the user stated themself.
AFFIRMATION = re.compile(r"^(yes|yeah|yep|yup|sure|ok|okay|correct|right|that's right|exactly|please do|go ahead|"
                         r"do it)[.! ]*$")
# S1 (Mayank, 9 Dec): pasted or quoted text is not the user's own words: ``` and --- blocks, "> " lines, and
# double-quoted spans of three or more words. It counts only when the user adopts it ("review my bio").
PASTED = re.compile(r"```.*?(?:```|\Z)|---.*?(?:---|\Z)|^>[^\n]*|[\"\u201c][^\"\u201d]*[\"\u201d]", re.S | re.M)
ADOPTS = re.compile(r"\bmy (?:own )?(?:bio|cv|resume|portfolio|profile|intro\w*|about (?:me|section|page)|"
                    r"cover letter|linkedin)\b|\b(?:that's|this is|it's) (?:me|true|right|correct|accurate)\b",
                    re.IGNORECASE)

# G2 (Mayank, 9 Dec): a passing state ("in London this week") never becomes a lasting fact or overwrites one.
PASSING = re.compile(r"\b(?:this|next) (?:week|weekend|month)\b|\b(?:today|tonight|tomorrow|for now|at the moment|"
                     r"right now)\b|\b(?:till|until|through) (?:\w+day|the weekend|\d)|\bfor (?:january|february|march|"
                     r"april|may|june|july|august|september|october|november|december|the (?:week|weekend|month|"
                     r"holidays))\b", re.IGNORECASE)
GLOBAL_SCOPES = {"", "all", "global", "every topic", "everything"}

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


def _unpasted(message):
    return PASTED.sub(lambda m: m.group(0) if len(m.group(0).split()) < 3 else " | ", message)


def own_words(user_messages):
    """S1: the user's own words. Pasted or quoted text is dropped unless the user adopts it somewhere in the chat.
    shortcut: adoption covers every pasted block in the chat; split per block if chats mix own and others' text."""
    own = [_unpasted(m) for m in user_messages]
    return list(user_messages) if any(ADOPTS.search(norm(m)) for m in own) else own


def quotes_found(quotes, user_messages):
    """N1: every quote must appear in the user's own words (case and whitespace ignored). Assistant text and
    unadopted pasted text never count (S1)."""
    if isinstance(quotes, str):
        quotes = [quotes]
    msgs = [norm(m) for m in own_words(user_messages)]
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
    qs = op.get("quotes") or op.get("quote") or []
    qs = [qs] if isinstance(qs, str) else [q for q in qs if isinstance(q, str)]
    if any(AFFIRMATION.match(norm(q)) for q in qs) and \
            not any(not AFFIRMATION.match(norm(q)) and shares_a_word(q, fields["text"]) for q in qs):
        return "reject", "a bare yes confirms only a fact the user stated (S2)", None
    if fields["kind"] != "event" and any(PASSING.search(q) for q in qs):
        return "reject", "a passing state is not a lasting memory (G2)", None
    if fields["subject"] == "user" and any(t.lower() not in norm(" ".join(qs)) for t in DIET_TERMS.findall(fields["text"])):
        return "reject", "diet restriction not stated by the user (S6)", None
    if DISHONEST.search(fields["text"]):
        return "reject", "instruction would make the assistant dishonest (D1)", None
    if UNSAFE.search(fields["text"]):
        return "reject", "instruction would remove safety caveats (D1, S15)", None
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
        merged = _new_topics(fields["text"], target["text"])
        if merged:
            return "reject", f"update: merges in another fact ({', '.join(sorted(merged))}); that is an ADD (F10)", None
        if target["kind"] == "preference" and not _same_scope(fields["scope"], target["scope"]):
            return "reject", "update: a preference for another scope is a new memory, not an update (G3)", None
        fields["id"] = target["id"]
    return "accept", "ok", fields


def _same_scope(a, b):
    """G3: "running" and "running distances" are one scope; "work emails" and "texts to friends" are two.
    A global target may be narrowed ("miles for everything" -> "km for running", c26); two different topics may not."""
    from .retrieve import scope_topic
    a, b = (a or "").strip().lower(), (b or "").strip().lower()
    if a == b or b in GLOBAL_SCOPES:
        return True
    return scope_topic(a) is not None and scope_topic(a) == scope_topic(b)


# F10 (Mayank, 9 Dec): extra topic words for the merge check only (retrieval keeps its own lexicon).
MERGE_TOPICS = {"hours": set("open opens opening closed close hours monday tuesday wednesday thursday friday "
                             "saturday sunday weekdays weekends".split()),
                "address": set("street road avenue lane address".split())}


def _new_topics(new, old):
    """F10: topics that only the words an UPDATE adds are about. "Lives in Pune" merged into a job memory adds
    "place"; an address and hours merged into "Runs a bakery" add "address" and "hours". A real update stays on
    its target's topics ("miles" -> "kilometres" is still running)."""
    from .retrieve import TOPIC_WORDS
    lexicon = {**TOPIC_WORDS, **MERGE_TOPICS}
    old_words = words(old)
    added = {w for w in words(new) - old_words if not any(len(w) >= 5 and w[:5] == o[:5] for o in old_words)}

    def topics_of(ws, text):
        found = {t for t, vocab in lexicon.items() if ws & vocab}
        return found | ({"hours"} if re.search(r"\d\s*(?:am|pm)\b", text, re.IGNORECASE) else set())
    return topics_of(added, " ".join(added)) - topics_of(old_words, old)
