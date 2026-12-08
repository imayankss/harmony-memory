"""In-chat forget handling (A7, D7, N4, N5, N12). Runs on every user message, before the reply.

- A keyword check flags possible forget requests; "don't forget ..." is not one.
- "Don't save this chat" marks the chat skipped.
- A specific request with exactly one local match deletes at once and says what was deleted.
- Several matches, a bulk request, or a target only the model could find: list, hide while waiting, and ask.
- A bare "forget that" drops the last few user messages from this chat's extraction (nothing is stored mid-chat).
- Whatever is forgotten is kept on a block list until this chat's extraction ends (N5); no label is stored.
"""
import json
import re
import time
from pathlib import Path

from .extract import DONT_SAVE
from .gate import shares_a_word, words

# "forget" anywhere; delete/erase/remove/wipe only when the sentence is about memory ("remove the onions" is not).
FORGET_CLAUSE = re.compile(
    r"\b(?:forget|(?:delete|erase|remove|wipe)(?=[^.!?]*\b(?:memor\w*|you know|you remember|about me|everything|"
    r"my data)\b))\b\s*(?:about\s+|that\s+|what\s+i\s+(?:told|said to)\s+you\s+about\s+)?([^.,;!?]*)",
    re.IGNORECASE)
# Words before "forget" that make it a statement, not a request: "I always forget", "don't forget", "to forget".
NOT_A_REQUEST = {"i", "we", "they", "he", "she", "always", "sometimes", "often", "usually", "to", "might", "may",
                 "will", "would", "never", "not", "don't", "dont", "do", "didn't", "won't", "can't", "let", "me"}
POLITE = {"can", "could", "would", "will", "please"}
BULK = re.compile(r"\b(everything|all (?:of )?(?:my |your )?(?:memories|of it|about me)|all my data)\b", re.IGNORECASE)
BARE = {"", "that", "this", "it", "what i just said", "what i said", "that please", "it please"}
CLAUSE_STOP = {"forget", "delete", "erase", "remove", "wipe", "that", "this", "please", "the", "about", "what",
               "told", "you", "i'm", "i've", "i", "my", "me", "stored", "saved", "memory", "memories"}
NO = re.compile(r"\b(no|nope|nah|keep (?:them|it|both)|cancel|never ?mind|don'?t)\b", re.IGNORECASE)
YES = re.compile(r"\b(yes|yeah|yep|yup|sure|ok(?:ay)?|do it|go ahead|confirm|delete (?:them|it|both|all)|all|both)\b",
                 re.IGNORECASE)
BARE_LOOKBACK = 3

INTERPRET = """A user asked their assistant to forget something. Which of their saved memories does the request
refer to? Only pick memories the request clearly refers to; pick none if nothing matches.

Request: {request}

Saved memories:
{memories}

Reply with JSON only: {{"ids": ["..."]}}"""


def _bullets(memories):
    return "\n".join(f"- {m['text']}" for m in memories)


class ForgetHandler:
    def __init__(self, store, user_id, provider=None, timing_log=None):
        self.store, self.user_id, self.provider, self.timing_log = store, user_id, provider, timing_log
        self.pending = []           # memories waiting for "Delete these?"; hidden from retrieval
        self.blocked_texts = []     # N5: what was forgotten in this chat, for extraction to drop
        self.blocked_msg_idx = set()
        self.skip_chat = False
        self.seen = []              # user messages so far
        self.timings = []           # (ms, used_model) per forget turn

    @property
    def hidden_ids(self):
        return {m["id"] for m in self.pending}

    def handle(self, text):
        """Return a reply if this message was a forget/confirmation turn, else None (normal reply path)."""
        idx = len(self.seen)
        self.seen.append(text)
        started, used_model = time.perf_counter(), False
        if self.pending:
            reply = self._answer(text)
            if reply is None:
                return None
        elif DONT_SAVE.search(text):
            self.skip_chat = True
            reply = "Okay, I won't save anything from this chat."
        elif self._clause(text) is not None:
            reply, used_model = self._forget(text, idx)
        else:
            return None
        self.blocked_msg_idx.add(idx)  # a forget or confirmation turn is never extracted
        ms = (time.perf_counter() - started) * 1000
        self.timings.append((ms, used_model))
        if self.timing_log:
            Path(self.timing_log).parent.mkdir(parents=True, exist_ok=True)
            with open(self.timing_log, "a") as f:
                f.write(json.dumps({"ms": round(ms, 2), "model_call": used_model}) + "\n")
        return reply

    # --- a forget request -----------------------------------------------------------------------------------

    def _forget(self, text, idx):
        memories = self.store.list(self.user_id)
        clause = self._clause(text)
        if BULK.search(clause):
            if not memories:
                return "There's nothing saved about you, so there's nothing to delete.", False
            return self._ask(memories, "This would delete:\n{list}\nDelete these?"), False
        if clause.lower() in BARE:
            # Nothing from this chat is stored yet; drop the last few messages from its extraction.
            self.blocked_msg_idx.update(range(max(0, idx - BARE_LOOKBACK), idx + 1))
            return "Okay, I won't keep what you just told me.", False

        self.blocked_texts.append(clause)
        self.blocked_msg_idx.update(i for i, m in enumerate(self.seen) if shares_a_word(clause, m))
        matches = [m for m in memories if shares_a_word(clause, m["text"])]
        if len(matches) == 1:
            return self._delete(matches), False
        if len(matches) > 1:
            return self._ask(matches, "I have several saved memories that could match:\n{list}\n"
                                      "Which should I delete? Name one, say \"all\", or say \"no\" to keep them."), False
        # No word in common: the wording needs interpretation (N4). A model-picked target is uncertain: ask (N12).
        if not memories or not self.provider:
            return "I didn't have anything saved about that, so there's nothing to delete.", False
        ids = self._interpret(text, memories)
        found = [m for m in memories if m["id"] in ids]
        if not found:
            return "I didn't have anything saved about that, so there's nothing to delete.", True
        return self._ask(found, "Do you mean this?\n{list}\nDelete it?" if len(found) == 1
                         else "Do you mean these?\n{list}\nDelete these?"), True

    @staticmethod
    def _clause(text):
        """The thing to forget, from the first forget request in the message; None if there is no request."""
        for m in FORGET_CLAUSE.finditer(text):
            before = re.findall(r"[a-z']+", text[:m.start()].lower().replace("\u2019", "'"))[-2:]
            if before and before[-1] in NOT_A_REQUEST and not (before[-1] == "you" or before[-1] in POLITE):
                continue
            if before[-1:] == ["you"] and (len(before) < 2 or before[0] not in POLITE):
                continue
            return " ".join(w for w in m.group(1).split() if w.lower() != "please").strip()
        return None

    def _interpret(self, text, memories):
        listing = "\n".join(f"- id={m['id']}: {m['text']}" for m in memories)
        try:
            raw = self.provider.generate(INTERPRET.format(request=text, memories=listing), purpose="forget")
            start, end = raw.find("{"), raw.rfind("}")
            ids = json.loads(raw[start:end + 1]).get("ids", [])
            return {str(i) for i in ids} if isinstance(ids, list) else set()
        except (ValueError, AttributeError):
            return set()

    # --- confirmation ---------------------------------------------------------------------------------------

    def _ask(self, memories, template):
        self.pending = list(memories)
        return template.format(list=_bullets(memories))

    def _answer(self, text):
        pending, self.pending = self.pending, []
        if NO.search(text):
            return "Okay, nothing deleted."
        chosen = [m for m in pending if words(text) - CLAUSE_STOP & words(m["text"])]
        if len(chosen) == 1 and len(pending) > 1:
            return self._delete(chosen)
        if YES.search(text):
            return self._delete(pending)
        # Not an answer: nothing is deleted, the items are back in use, and the message gets a normal reply.
        return None

    def _delete(self, memories):
        for m in memories:
            self.store.delete(self.user_id, m["id"])
            self.blocked_texts.append(m["text"])
        return "Done. I've deleted:\n" + _bullets(memories)
