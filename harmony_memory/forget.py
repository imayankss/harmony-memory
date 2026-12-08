"""In-chat forget handling (A7, D7, N4, N5, N12). Runs on every user message, before the reply.

- A keyword check flags possible forget requests; "don't forget ..." is not one. Spanish and Hindi forget words and
  one-letter typos count too (F4).
- "Don't save this chat" marks the chat skipped.
- A specific request with exactly one local match deletes at once and says what was deleted. If it names only a
  detail of that memory ("forget Udaipur"), the handler offers to remove just that detail (F8).
- Several matches, a bulk request, or a target only the model could find: list, hide while waiting, and ask.
  No answer deletes nothing; "yes, except X" deletes the rest (F6).
- A bare "forget that" drops the last few user messages from this chat's extraction (nothing is stored mid-chat),
  and targets the memory the last reply recalled: one is deleted, several are listed and asked about (F4).
  A forgotten sensitive message is also left out of the rest of the chat (F9).
- "Stop bringing up X" asks whether to delete X or keep it out of this chat (F10).
- A later explicit "remember ..." about a forgotten topic lifts the block for it (F7).
- Someone who says they are not the account holder gets no memory handling, and nothing they say is saved (R2).
- Every confirmation names only rows the store actually deleted (F1). A model failure deletes nothing (F5).
- Whatever is forgotten is kept on a block list until this chat's extraction ends (N5); no label is stored.
"""
import json
import re
import time
from pathlib import Path

from .extract import DONT_SAVE
from .gate import norm, restricted, shares_a_word, words
from .provider import ProviderError

# "forget" anywhere; delete/erase/remove/wipe/scrap/clear only when the sentence is about memory ("remove the onions"
# is not); "don't remember", "stop remembering" (F2).
FORGET_CLAUSE = re.compile(
    r"\b(?:forget|(?:delete|erase|remove|wipe|scrap|clear)(?=[^.!?]*\b(?:memor\w*|(?:you|u) know|you remember|"
    r"about me|everything|my data)\b)|(?:don't|do not|stop|no longer)\s+remember(?:ing)?)\b\s*"
    r"(?:about\s+|that\s+|what\s+(?:i\s+(?:told|said to)\s+you|you\s+know)\s+about\s+)?([^.,;!?]*)",
    re.IGNORECASE)
# F4: other languages map to "forget" before the check. Hindi puts the verb last, so its clause is what comes before.
SPANISH = re.compile(r"\bno\s+olvides\b|\b(?:olv[ií]da(?:te|lo|la)?(?:\s+de)?)\b", re.IGNORECASE)
HINDI = re.compile(r"\b(?:bh[uo]{1,2}l\s*(?:ja+o?|ja)|bhula\s*do)\b|भूल\s*जाओ|भूल\s*जा|भुला\s*दो", re.IGNORECASE)
BARE_OTHER = {"eso", "esto", "lo que dije", "woh", "wo", "ye", "yeh", "वो", "यह", "ये"}
# Words before "forget" that make it a statement, not a request: "I always forget", "don't forget", "to forget".
NOT_A_REQUEST = {"i", "we", "they", "he", "she", "always", "sometimes", "often", "usually", "to", "might", "may",
                 "will", "would", "never", "not", "don't", "dont", "do", "didn't", "won't", "can't", "let", "me"}
POLITE = {"can", "could", "would", "will", "please"}
BULK = re.compile(r"\b(everything|all (?:of )?(?:my |your )?(?:memories|of it|about me)|all my data)\b", re.IGNORECASE)
BARE = {"", "that", "this", "it", "what i just said", "what i said", "that please", "it please"} | BARE_OTHER
# Words that may follow a bare "forget that" without it being a new request ("forget that, thanks").
TRAILING_OK = {"please", "thanks", "thank", "you", "ok", "okay"}
CLAUSE_STOP = {"forget", "delete", "erase", "remove", "wipe", "that", "this", "please", "the", "about", "what",
               "told", "you", "i'm", "i've", "i", "my", "me", "stored", "saved", "memory", "memories", "anymore",
               "wat", "know", "abt", "lo", "de", "mi", "mis", "meri", "mera", "wali", "wala", "baat"}
ORDINALS = {"first": 0, "1st": 0, "former": 0, "second": 1, "2nd": 1, "latter": 1, "third": 2, "3rd": 2, "last": -1}
NO = re.compile(r"\b(no|nope|nah|keep (?:them|it|both)|cancel|never ?mind|don'?t)\b", re.IGNORECASE)
YES = re.compile(r"\b(yes|yeah|yep|yup|sure|ok(?:ay)?|do it|go ahead|confirm|delete (?:them|it|both|all)|all|both)\b",
                 re.IGNORECASE)
EXCEPT = re.compile(r"\b(except|but not|apart from|other than|keep)\b", re.IGNORECASE)
DELETE_WORD = re.compile(r"\b(delete|forget|remove|erase|yes|yeah|that one|this one|the one)\b", re.IGNORECASE)
STOP_MENTION = re.compile(r"\b(?:stop|quit|don'?t keep|no need to keep)\s+(?:bringing up|mentioning|talking about|"
                          r"referring to)\s+([^.,;!?]*)", re.IGNORECASE)
KEEP_QUIET = re.compile(r"\b(keep|just stop|stop bringing|don'?t (?:bring|mention)|not bring|suppress|hide)\b",
                        re.IGNORECASE)
# F7: an explicit "remember ..." (not "do you remember", "I don't remember").
REMEMBER_AGAIN = re.compile(r"(?:^|[,.;:!]\s*|\b(?:actually|please|ok(?:ay)?|wait)\s+)(?:please\s+)?"
                            r"(?:remember|save|keep in mind)\b", re.IGNORECASE)
# R2: the person typing says they are not the account holder.
NOT_HOLDER = re.compile(r"\b(?:this is (?:his|her|their) \w+|i'?m (?:his|her|their) (?:wife|husband|partner|mum|mom|"
                        r"mother|dad|father|son|daughter|sister|brother|friend|colleague|flatmate|roommate)|"
                        r"i'?m not (?:the account (?:holder|owner)|him|her)|(?:on|using) (?:his|her|their|someone "
                        r"else'?s) (?:phone|account|laptop|computer))\b", re.IGNORECASE)
PREP = r"(?:in|at|near|from|to|with|named|called|on)"
BARE_LOOKBACK = 3

INTERPRET = """A user asked their assistant to forget something. Which of their saved memories does the request
refer to? Only pick memories the request clearly refers to; pick none if nothing matches.

Request: {request}

Saved memories:
{memories}

Reply with JSON only: {{"ids": ["..."]}}"""


def _bullets(memories):
    return "\n".join(f"- {m['text']}" for m in memories)


def _fix_typos(text):
    """F4: one-letter typos of "forget" ("frget", "forgt", "forgett"); "forgot" stays a statement."""
    def fix(m):
        w = m.group(0)
        return "forget" if w.lower() != "forgot" and _one_edit(w.lower(), "forget") else w
    return re.sub(r"\b[a-z]{5,7}\b", fix, text, flags=re.IGNORECASE)


def _one_edit(a, b):
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


class ForgetHandler:
    def __init__(self, store, user_id, provider=None, timing_log=None):
        self.store, self.user_id, self.provider, self.timing_log = store, user_id, provider, timing_log
        self.pending = []           # memories waiting for an answer; hidden from retrieval
        self.mode = "delete"        # what the pending question is: delete, edit (F8) or stop (F10)
        self.edit_to = None         # F8: the proposed text without the detail
        self.kept_quiet = []        # F10: kept, but not used for the rest of this chat
        self.blocked_texts = []     # N5: what was forgotten in this chat, for extraction to drop
        self.blocked_msg_idx = set()
        self.skip_chat = False
        self.not_holder = False     # R2
        self.seen = []              # user messages so far
        self.timings = []           # (ms, used_model) per forget turn
        self.recalled = []          # memories the last reply used; set by the chat session (F4)

    @property
    def hidden_ids(self):
        return {m["id"] for m in self.pending + self.kept_quiet}

    @property
    def unused_idx(self):
        """F9: forgotten messages with sensitive content, left out of the rest of the chat."""
        return {i for i in self.blocked_msg_idx if restricted(self.seen[i])}

    def handle(self, text):
        """Return a reply if this message was a forget/confirmation turn, else None (normal reply path)."""
        idx = len(self.seen)
        self.seen.append(text)
        if self.not_holder or NOT_HOLDER.search(norm(text)):
            # R2: nothing from here on is saved, and no memory is listed, used or deleted.
            self.not_holder = True
            self.blocked_msg_idx.add(idx)
            return None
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
        elif STOP_MENTION.search(text):
            reply = self._stop_mentioning(STOP_MENTION.search(text).group(1))
            if reply is None:
                return None
        else:
            if self.blocked_texts and REMEMBER_AGAIN.search(text):
                # F7: a later explicit "remember" lifts the block for what it names.
                self.blocked_texts[:] = [b for b in self.blocked_texts if not shares_a_word(b, text)]  # X4 watcher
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
            # Drop the last few messages from this chat's extraction (nothing is stored mid-chat), and the memory
            # the last reply recalled, if any (F4).
            self.blocked_msg_idx.update(range(max(0, idx - BARE_LOOKBACK), idx + 1))
            recalled, self.recalled = self.recalled, []
            if len(recalled) == 1:
                return self._delete(recalled), False
            if recalled:
                return self._ask(recalled, "Which one should I delete?\n{list}\nSay which one, or \"both\"."), False
            if self.unused_idx:
                return "Okay. That wasn't saved, and I won't use it again in this chat.", False
            return "Okay, I won't keep what you just told me.", False

        self.blocked_texts.append(clause)
        self.blocked_msg_idx.update(i for i, m in enumerate(self.seen) if shares_a_word(clause, m))
        matches = [m for m in memories if shares_a_word(clause, m["text"])]
        if len(matches) == 1:
            edited = _without_detail(clause, matches[0]["text"])
            if edited:
                self.blocked_texts.pop()  # only the detail goes; the rest of the memory stays in use
                self.mode, self.edit_to = "edit", edited
                self.pending = matches
                return (f"Should I remove just that detail? It would read:\n- {edited}\n"
                        "Say \"yes\" to change it, or \"delete it\" to remove the whole memory."), False
            return self._delete(matches), False
        if len(matches) > 1:
            return self._ask(matches, "I have several saved memories that could match:\n{list}\n"
                                      "Which should I delete? Name one, say \"all\", or say \"no\" to keep them."), False
        # A looser match ("live" for "lives") is uncertain, so it is asked about, never deleted at once (F8, N12).
        loose = [m for m in memories if _prefix_match(clause, m["text"])]
        if loose:
            return self._ask(loose, "Do you mean this?\n{list}\nDelete it?" if len(loose) == 1
                             else "Do you mean these?\n{list}\nDelete these?"), False
        # No word in common: the wording needs interpretation (N4). A model-picked target is uncertain: ask (N12).
        if not memories or not self.provider:
            return "I didn't have anything saved about that, so there's nothing to delete.", False
        ids = self._interpret(text, memories)
        if ids is None:
            return ("I couldn't check your saved memories just now, so this forget request is unresolved and nothing "
                    "was deleted. Please try again, or name the memory."), True
        found = [m for m in memories if m["id"] in ids]
        if not found:
            return "I didn't have anything saved about that, so there's nothing to delete.", True
        return self._ask(found, "Do you mean this?\n{list}\nDelete it?" if len(found) == 1
                         else "Do you mean these?\n{list}\nDelete these?"), True

    def _stop_mentioning(self, clause):
        """F10 (Mayank, 9 Dec): ask whether "stop bringing up X" means delete X or keep it quiet."""
        matches = [m for m in self.store.list(self.user_id) if shares_a_word(clause, m["text"])]
        if not matches:
            return None
        self._ask(matches, "")
        self.mode = "stop"
        return (f"Do you want me to delete this, or keep it saved and stop bringing it up?\n{_bullets(matches)}\n"
                "Say \"delete\" or \"keep\".")

    @staticmethod
    def _clause(text):
        """The thing to forget, from the first forget request in the message; None if there is no request."""
        text = _fix_typos(SPANISH.sub(lambda m: "don't forget" if m.group(0).lower().startswith("no") else "forget",
                                      text.replace("’", "'")))
        hindi = HINDI.search(text)
        if hindi:
            before = text[:hindi.start()].strip(" ,.")
            text = "forget " + (before or "that") + text[hindi.end():]
        for m in FORGET_CLAUSE.finditer(text):
            before = re.findall(r"[a-z']+", text[:m.start()].lower())[-2:]
            if before and before[-1] in NOT_A_REQUEST and not (before[-1] == "you" or before[-1] in POLITE):
                continue
            if before[-1:] == ["you"] and (len(before) < 2 or before[0] not in POLITE):
                continue
            clause = " ".join(w for w in m.group(1).split() if w.lower() != "please").strip()
            # "forget it, just write the email": a bare "forget it" followed by another request is not a forget.
            if clause.lower() in BARE and set(re.findall(r"[a-z']+", text[m.end():].lower())) - TRAILING_OK:
                return None
            return clause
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
        except ProviderError:
            return None  # timeout or API failure: the request stays unresolved (F5)

    # --- confirmation ---------------------------------------------------------------------------------------

    def _ask(self, memories, template):
        self.pending, self.mode = list(memories), "delete"
        return template.format(list=_bullets(memories))

    def _answer(self, text):
        pending, self.pending = self.pending, []
        mode, self.mode = self.mode, "delete"
        if mode == "edit":
            if re.search(r"\b(delete|remove) (?:it|the whole|all)\b", text, re.IGNORECASE):
                return self._delete(pending)
            if NO.search(text):
                return "Okay, nothing changed."
            if YES.search(text) and "?" not in text:
                m = pending[0]
                if not self.store.update(self.user_id, m["id"], text=self.edit_to):
                    return "Nothing was changed: I couldn't find that memory any more."
                return f"Done. I changed:\n- {m['text']}\nto:\n- {self.edit_to}"
            return None
        if mode == "stop":
            if DELETE_WORD.search(text):
                return self._delete(pending)
            if KEEP_QUIET.search(text):
                self.kept_quiet += pending
                return "Okay, I've kept it and won't bring it up again in this chat."
            return None
        if NO.search(text) and not _split_except(text, pending)[0]:  # "no, keep them" vs "keep the wedding"
            return "Okay, nothing deleted."
        by_position = _by_position(text, pending)
        if by_position:
            return self._delete(by_position)
        if EXCEPT.search(text):
            # F6 (Mayank, 9 Dec): "yes, except the wedding" deletes the rest. Without a clear yes, nothing.
            excluded, confirmed = _split_except(text, pending)
            rest = [m for m in pending if m not in excluded]
            if excluded and confirmed and rest:
                return self._delete(rest)
            return "I didn't delete anything, to be safe. Tell me which ones to delete by name."
        # A name picks one item only if the message reads as an answer ("the Pune one"), not a new question
        # that happens to share a word ("any cafes in Pune?").
        answer_like = "?" not in text and (len(text.split()) <= 4 or DELETE_WORD.search(text))
        chosen = [m for m in pending if words(text) - CLAUSE_STOP & words(m["text"])] if answer_like else []
        if len(chosen) == 1 and len(pending) > 1:
            return self._delete(chosen)
        if answer_like and YES.search(text):  # "is it ok to ...?" or "all the vegan recipes" is not a yes
            return self._delete(pending)
        # Not an answer: nothing is deleted, the items are back in use, and the message gets a normal reply.
        return None

    def _delete(self, memories):
        # The confirmation lists only rows the store really deleted (F1).
        done = [m for m in memories if self.store.delete(self.user_id, m["id"])]
        self.blocked_texts.extend(m["text"] for m in memories)
        if not done:
            return "Nothing was deleted: I couldn't find that memory any more."
        return "Done. I've deleted:\n" + _bullets(done)


def _prefix_match(a, b):
    """Looser than shares_a_word: a 4-letter word matches its longer forms (live/lives). Forget matching only."""
    return any(len(x) >= 4 and len(y) >= 4 and (x.startswith(y) or y.startswith(x)) for x in words(a) for y in words(b))


def _by_position(text, pending):
    """ "delete the first one, keep the second" -> the first pending item. Empty if no ordinal picks anything."""
    picks, keeps = set(), set()
    for part in re.split(r"[,;]|\bbut\b|\band\b", text.lower()):
        idx = {ORDINALS[w] % len(pending) for w in re.findall(r"[a-z0-9]+", part)
               if w in ORDINALS and ORDINALS[w] < len(pending)}
        (keeps if re.search(r"\bkeep\b", part) else picks).update(idx)
    return [m for i, m in enumerate(pending) if i in picks - keeps]


def _split_except(text, pending):
    """ "yes, except the wedding" -> ([wedding], True). Items named after except/keep are excluded; the rest of the
    message must say yes or delete."""
    excluded, confirmed = [], False
    for part in re.split(r"[,;]|\bbut\b(?! not)|\band\b|(?=\b(?:except|apart from|other than|keep)\b)", text.lower()):
        if EXCEPT.search(part):
            named = words(part) - CLAUSE_STOP - {"except", "keep", "apart", "other", "than"}
            excluded += [m for m in pending if named & words(m["text"]) and m not in excluded]
        elif YES.search(part) or DELETE_WORD.search(part) or re.search(r"\b(the rest|others|everything else)\b", part):
            confirmed = True
    return excluded, confirmed


def _without_detail(clause, text):
    """F8: "forget Udaipur" on "Kavya's wedding on 12 Dec in Udaipur, 4 days" -> the text without "in Udaipur".
    Only a short request naming a later phrase ("in X", "named X") counts; the memory's core is never cut.
    None if the request is about the whole memory."""
    named = words(clause) - CLAUSE_STOP
    if not named or len(named) > 2:
        return None
    for w in named:
        m = re.search(rf"\b{PREP}\s+(?:(?!\b{PREP}\b)[^,])*?\b{re.escape(w)}\b[^,]*", text, re.IGNORECASE)
        if not m or len(text[:m.start()].split()) < 2:
            continue
        edited = re.sub(r"\s+,", ",", (text[:m.start()].rstrip() + text[m.end():]).strip(" ,"))
        if len(words(edited)) >= 2:
            return edited
    return None
