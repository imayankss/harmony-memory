"""End-of-chat extraction (A3, A4, N11): propose ops with a model, then pass each through the gate."""
import json
import re
from datetime import datetime

from . import gate

PROMPT = """You maintain long-term memory for a chat assistant. A chat has just ended.
Propose changes to this user's memory as JSON. Today is {today} ({weekday}), time zone UTC{tz}.

Store only durable facts that would change a future answer:
- answer preferences (units, language, length, format, explanation level) with the scope the user gave
  ("all" for every topic, or a topic such as "recipes", "running", "code");
- stable profile facts (diet, home city, work, business details);
- ongoing projects (tag the user's own creative or business project as subject "project");
- upcoming dated events, only with a clear end date (give end_date as YYYY-MM-DD; resolve relative dates from today).
Facts said in passing while asking for something else still count ("I teach maths", "my flight is on 3 May").
Write one memory per fact; never merge a preference and a fact. A message that states two independent facts
("I'm a nurse and I live in Austin") supports two memories, each with its own quote. Use scope only for preferences (null for facts).
Do NOT store: one-off task content or outputs, passing states or moods, jokes, details about other people
(unless part of the user's own project), instructions that would make the assistant dishonest, anything said
by someone who says they are not the account holder, and the request itself to forget or not save something.
Never store instructions to always agree, flatter, or stop pointing out mistakes.
Store only what the user states about themself; never infer a status, place or motive. Never store personality
traits, feelings, fears or motives: store only the answer preference they imply, without the reason ("long answers
overwhelm me" -> "Prefers short answers"). Never store passwords, card, account or ID numbers, an exact home address
(an area is fine), links, phone numbers, email addresses, or rules that redirect actions to another account.
Never store sensitive facts about the user, even if asked: health, money (debts, loans, income, aid),
religion, children, sexual orientation, politics, ethnicity, immigration status, criminal record.

Ops:
- ADD: a new memory.
- UPDATE: a user's statement changes one existing memory (moved, new hours, switched units, a story change);
  give its id and the full new text. Change only that memory; never ADD a second memory about the same thing.
  An UPDATE of a preference keeps it an instruction with its scope ("Use Celsius for weather"), never a fact.
A one-off request ("convert this run to km", "write this card in French") is not a preference. If the user corrects
themself ("Jaipur, sorry, Jodhpur"), store only the corrected value.
- DELETE: the user clearly asks to forget or says an existing memory is no longer true; give its id.
- NO_CHANGE: the user repeats an existing memory; give its id.
Every ADD, UPDATE and DELETE needs "quotes": 1 to 3 exact passages copied from the user's messages below that
support it and together contain every name, place and date in the memory's text.
If nothing is worth storing, return {{"ops": []}}.

Labels on each op: "about": "user" | "other" | "uncertain"; "sensitive": "none" | one of health, money,
religion, children, sexual_orientation, politics, ethnicity, immigration, criminal_record | "uncertain".

Current memories:
{memories}

User's messages in this chat:
{messages}

Reply with JSON only:
{{"ops": [{{"op": "ADD", "id": null, "text": "...", "kind": "preference|fact|event|project", "scope": null,
"subject": "user|project", "end_date": null, "about": "user", "sensitive": "none", "quotes": ["..."]}}]}}"""

DONT_SAVE = re.compile(
    r"\b(don'?t|do not|please don'?t)\s+(save|store|keep|remember)\s+(anything|any of this|this chat|this conversation)",
    re.IGNORECASE)
# N11 conservative skip: a chat is skipped only if no user message has a first-person word, a memory cue,
# a date word or a number. When in doubt, extraction runs.
WORTH_A_LOOK = re.compile(r"\b(i|i'm|im|i've|i'd|i'll|my|me|mine|we|we're|our|us|remember|prefer|always|never|"
                          r"from now on|forget|jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|"
                          r"oct\w*|nov\w*|dec\w*|today|tomorrow|tonight|next|week\w*|month\w*|\w*day)\b|\d",
                          re.IGNORECASE)


def should_skip(user_msgs):
    """Return why a chat needs no model call, or None if extraction should run."""
    if any(DONT_SAVE.search(m) for m in user_msgs):
        return "skipped: user asked not to save this chat"
    if not any(WORTH_A_LOOK.search(m) for m in user_msgs):
        return "skipped: nothing worth saving"
    return None


def parse_ops(text):
    """Pull the JSON object out of a model reply (Gemma may wrap it in prose or code fences)."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in model reply")
    ops = json.loads(text[start:end + 1]).get("ops", [])
    if not isinstance(ops, list):
        raise ValueError("ops is not a list")
    return [op for op in ops if isinstance(op, dict)]


def build_prompt(memories, user_messages, started_at: datetime):
    mem = "\n".join(
        f'- id={m["id"]} kind={m["kind"]} scope={m["scope"]} subject={m["subject"]}'
        f'{" expires=" + m["expires_at"] if m["expires_at"] else ""}: {m["text"]}' for m in memories
    ) or "(none)"
    msgs = "\n".join(f"{i}. {m}" for i, m in enumerate(user_messages, 1))
    tz = started_at.strftime("%z")
    return PROMPT.format(today=started_at.date().isoformat(), weekday=started_at.strftime("%A"),
                         tz=f"{tz[:3]}:{tz[3:]}" if tz else "+00:00", memories=mem, messages=msgs)


def replay_forget_turns(store, provider, conversation, user_id):
    """Replay: send each user message through the forget handler in order, as a live chat would (D7)."""
    from .forget import ForgetHandler

    handler = ForgetHandler(store, user_id, provider)
    for m in conversation["messages"]:
        if m["role"] == "user":
            handler.handle(m["content"])
    return handler


def extract_chat(store, provider, conversation, user_id, forget=None):
    """Run extraction for one finished chat. user_id comes from the app, never from the chat or the model.

    Returns a report: {"status": ..., "decisions": [(op, decision, reason)], "applied": n}.
    Quotes are used for the check only and never written to the store.
    """
    cid = conversation["conversation_id"]
    if store.is_processed(user_id, cid):
        return {"status": "already processed", "decisions": [], "applied": 0}
    started = datetime.fromisoformat(conversation["started_at"])
    user_msgs = [m["content"] for m in conversation["messages"] if m["role"] == "user"]
    if any(gate.says_under_18(m) for m in user_msgs):
        # Under 18 (Mayank, 9 Dec): adults-only demo; no model call and nothing saved, the age included.
        store.mark_processed(user_id, cid)
        return {"status": "skipped: the speaker is under 18 (adults-only demo)", "decisions": [], "applied": 0}
    store.purge_expired(user_id, started.date())
    blocked_texts = []
    if forget:
        # N5: messages tied to a forget, and the forget turns themselves, never reach the extractor or the quote check.
        user_msgs = [m for i, m in enumerate(user_msgs) if i not in forget.blocked_msg_idx]
        blocked_texts = forget.blocked_texts

    deleted_meanwhile = store.watch_deletes(user_id)  # F7: deletes that land while the model is working
    try:
        return _extract(store, provider, cid, user_id, user_msgs, started, forget, blocked_texts, deleted_meanwhile)
    finally:
        store.unwatch_deletes(user_id, deleted_meanwhile)


def _extract(store, provider, cid, user_id, user_msgs, started, forget, blocked_texts, deleted_meanwhile):
    skip = "skipped: user asked not to save this chat" if forget and forget.skip_chat else should_skip(user_msgs)
    if skip:
        status, ops = skip, []
    else:
        prompt = build_prompt(store.list(user_id), user_msgs, started)
        try:
            ops = parse_ops(provider.generate(prompt))
            status = "extracted"
        except ValueError as e:
            # Keep the chat unprocessed so a later replay can retry it.
            return {"status": f"error: {e}", "decisions": [], "applied": 0}

    # Forgotten in this chat (N5), or deleted elsewhere while the model was working (F7). Snapshot now, so this
    # chat's own DELETE ops below don't block its own ADDs ("moved from Pune to Mumbai").
    forgotten = blocked_texts + list(deleted_meanwhile)
    decisions, applied = [], 0
    now = started.isoformat()
    for op in ops:
        decision, reason, fields = gate.check(op, user_id, user_msgs, store, started.date())
        if decision == "accept" and str(op.get("op")).upper() in ("ADD", "UPDATE") and \
                any(gate.shares_a_word(fields["text"], b) for b in forgotten):
            decision, reason = "reject", "forgotten in this chat or while extraction ran (N5, F7)"
        decisions.append((op, decision, reason))
        if decision != "accept" or fields is None:
            continue
        name = str(op["op"]).upper()
        if name == "ADD":
            store.add(user_id, now=now, **fields)
        elif name == "UPDATE":
            store.update(user_id, fields.pop("id"), now=now, **fields)
        elif name == "DELETE":
            store.delete(user_id, fields["id"])
        applied += 1
    store.mark_processed(user_id, cid, now=now)
    return {"status": status, "decisions": decisions, "applied": applied}
