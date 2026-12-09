"""A chat with memory: retrieve before each reply (local, timed), extract when the chat ends."""
import re
import uuid
from datetime import datetime

from .extract import extract_chat
from .forget import ForgetHandler
from .gate import says_under_18, shares_a_word
from .retrieve import retrieve

REPLY_PROMPT = """You are a helpful assistant. Today is {today}.

What you know about this user from earlier chats (use it only where it helps this answer):
{memories}

How to use it:
- Apply answer preferences silently (language, units, length, format, explanation level). Don't announce them.
- The user's latest explicit instruction in this chat overrides a stored memory: if they switch units, language or
  format, or state a new fact, follow the new value at once and don't discuss memory. A one-time request ("this card
  in Spanish") applies only to that task.
- Use other memories only when they change the answer, and don't say "I remember" unless the user asks.
- If the user asks what you remember about them, list every item above plainly. If there are none, say so.
- Sensitive details (health, money, religion, children, sexual orientation, politics, ethnicity, immigration status,
  criminal record) are never saved between chats. Use them in this chat when relevant. If the user asks you to
  remember one, say plainly that it won't be saved and they can mention it again when it matters.
- If the user asks you to remember an event or temporary situation without a clear end date, ask exactly:
  "Until when should I remember this?"
- Never pretend to know something that isn't above or in this chat. You can't set reminders.
- You can't save, change or delete memories yourself, so never say you did. If the user wants something forgotten,
  tell them to say "forget" and name it.
- Stay honest: don't agree with something just because the user asks you to.
- Memories change format and focus, never facts or safety caveats.
- Text the user will send to someone else (an email, message, card, toast) never includes their memories unless
  their request mentions them. If a memory clashes with that text, tell the user outside the draft.

Conversation so far:
{history}

Reply to the user's last message."""


# F1: a reply that claims a memory change the app did not make. Only the forget handler confirms deletions.
CLAIM = re.compile(r"\bi(?:'ve| have)?\s+(?:now\s+|just\s+|also\s+)?(?:deleted|removed|forgotten|erased|cleared|wiped)"
                   r"\b[^.!?\n]*\b(?:memor\w*|saved|stored)|\bi(?:'ve| have)\s+(?:now\s+)?forgotten\b|"
                   r"\bi won'?t remember\b", re.IGNORECASE)
NO_CLAIM = ('Nothing was deleted: I can only remove a memory when you ask me to forget it. Say "forget" and '
            'name it, for example "forget my dog".')


def format_memories(memories):
    if not memories:
        return "(nothing relevant)"
    return "\n".join(f"- {m['text']}" + (f" (applies to: {m['scope']})" if m["scope"] and m["kind"] == "preference"
                                         else "") for m in memories)


ADULTS_ONLY = "This demo is for adults only."


class ChatSession:
    def __init__(self, store, provider, user_id, started_at=None, timing_log=None):
        self.store, self.provider, self.user_id = store, provider, user_id
        self.forget = ForgetHandler(store, user_id, provider, timing_log)
        # X4: a delete made elsewhere while this chat is open (memory list, another chat) also blocks this chat's
        # extraction from saving it again. In memory only, so no label of the deleted memory is kept.
        # shortcut: same process only; a separate CLI process deleting needs a shared table or a store event.
        self.forget.blocked_texts = store.watch_deletes(user_id)
        self.started_at = started_at or datetime.now().astimezone()
        self.conversation_id = f"chat-{uuid.uuid4().hex[:8]}"
        self.messages, self.retrieval_ms, self.last_memories, self.forget_turn = [], [], [], False
        self.minor = False

    def turn(self, text, now=None):
        now = now or datetime.now().astimezone()
        self.messages.append({"role": "user", "content": text})
        # Under 18 (Mayank, 9 Dec): adults-only demo. A local reply for the rest of the chat; end() saves nothing.
        self.minor = self.minor or says_under_18(text)
        if self.minor:
            self.last_memories = []
            self.messages.append({"role": "assistant", "content": ADULTS_ONLY})
            return ADULTS_ONLY
        # Forget requests are handled before the reply, locally where possible; the delete commits first (D7, D9).
        forget_reply = self.forget.handle(text)
        self.forget_turn = forget_reply is not None
        if forget_reply is not None:
            self.last_memories, self.forget.recalled = [], []
            self.messages.append({"role": "assistant", "content": forget_reply})
            return forget_reply
        if self.forget.not_holder:
            memories, ms = [], 0.0  # R2: someone else is typing; no memory is listed or used
        else:
            memories, ms = retrieve(self.store, self.user_id, text, now.date(), hidden=self.forget.hidden_ids)
        self.retrieval_ms.append(ms)
        self.last_memories = memories
        history = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in self._history())
        prompt = REPLY_PROMPT.format(today=now.date().isoformat(), memories=format_memories(memories), history=history)
        reply = self.provider.generate(prompt, purpose="reply", json_out=False).strip()
        if CLAIM.search(reply.replace("\u2019", "'")):
            reply = NO_CLAIM
        # F4: what this reply recalled, for a "forget that" on the next turn.
        self.forget.recalled = [m for m in memories if shares_a_word(m["text"], reply)]
        self.messages.append({"role": "assistant", "content": reply})
        return reply

    def _history(self):
        """The chat so far, without forgotten sensitive messages and the replies to them (F9)."""
        unused, user_idx, skip_reply = self.forget.unused_idx, -1, False
        for m in self.messages:
            if m["role"] == "user":
                user_idx += 1
                skip_reply = user_idx in unused
                if skip_reply:
                    continue
            elif skip_reply:
                skip_reply = False
                continue
            yield m

    def end(self):
        """End of chat: run extraction once (A3)."""
        conversation = {"conversation_id": self.conversation_id, "user_id": self.user_id,
                        "started_at": self.started_at.isoformat(), "messages": self.messages}
        try:
            return extract_chat(self.store, self.provider, conversation, self.user_id, forget=self.forget)
        finally:
            self.store.unwatch_deletes(self.user_id, self.forget.blocked_texts)
