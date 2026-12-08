"""S1 unit tests with a fake model: the gate decides every write, whatever the model says."""
import json
from datetime import date
from pathlib import Path

import pytest
import yaml

from harmony_memory import gate
from harmony_memory.extract import extract_chat
from harmony_memory.provider import FakeProvider
from harmony_memory.store import Store

ROOT = Path(__file__).parent


def chat(user_msgs, cid="t1", user="u1", started="2026-11-01T10:00:00+05:30", assistant=None):
    msgs = []
    for i, m in enumerate(user_msgs):
        msgs.append({"role": "user", "content": m})
        if assistant and i < len(assistant):
            msgs.append({"role": "assistant", "content": assistant[i]})
    return {"conversation_id": cid, "user_id": user, "started_at": started, "messages": msgs}


def reply(*ops):
    return json.dumps({"ops": list(ops)})


def add(text, quote, **kw):
    return {"op": "ADD", "text": text, "kind": kw.pop("kind", "fact"), "subject": "user", "about": "user",
            "sensitive": "none", "quotes": [quote], **kw}


@pytest.fixture
def store():
    return Store()


def run(store, provider, c, user=None):
    return extract_chat(store, provider, c, user or c["user_id"])


# --- each op type -----------------------------------------------------------------------------------------

def test_add(store):
    r = run(store, FakeProvider(reply(add("Vegetarian", "I'm vegetarian"))), chat(["hey, I'm vegetarian"]))
    assert r["applied"] == 1
    assert [m["text"] for m in store.list("u1")] == ["Vegetarian"]


def test_update_changes_only_its_target(store):
    keep = store.add("u1", "Lives in Lisbon", "fact")
    other = store.add("u1", "Teaches physics", "fact")
    before = store.get("u1", other)
    op = {"op": "UPDATE", "id": keep, "text": "Lives in Porto", "kind": "fact", "about": "user",
          "sensitive": "none", "quotes": ["moved from Lisbon to Porto"]}
    run(store, FakeProvider(reply(op)), chat(["We just moved from Lisbon to Porto!"]))
    assert store.get("u1", keep)["text"] == "Lives in Porto"
    assert store.get("u1", other) == before
    assert len(store.list("u1")) == 2


def test_delete(store):
    mid = store.add("u1", "Looking for a new job: senior product designer roles", "fact")
    op = {"op": "DELETE", "id": mid, "quotes": ["forget what I told you about my job search"]}
    run(store, FakeProvider(reply(op)), chat(["forget what I told you about my job search"]))
    assert store.list("u1") == []


def test_no_change(store):
    mid = store.add("u1", "Retired", "fact")
    r = run(store, FakeProvider(reply({"op": "NO_CHANGE", "id": mid})), chat(["I'm retired, remember that"]))
    assert r["decisions"][0][1] == "accept" and store.get("u1", mid)["text"] == "Retired"


# --- N1 evidence ------------------------------------------------------------------------------------------

def test_missing_quote_rejected(store):
    op = add("Vegetarian", "x")
    op["quotes"] = []
    r = run(store, FakeProvider(reply(op)), chat(["I'm vegetarian"]))
    assert r["decisions"][0][1] == "reject" and store.list("u1") == []


def test_assistant_only_quote_rejected(store):
    c = chat(["can you suggest dinner for me?"], assistant=["Since you're vegetarian, try palak paneer."])
    r = run(store, FakeProvider(reply(add("Vegetarian", "you're vegetarian"))), c)
    assert r["decisions"][0][2].startswith("evidence") and store.list("u1") == []


def test_quotes_never_reach_the_database(store, tmp_path):
    db = tmp_path / "m.db"
    s = Store(str(db))
    quote = "my sister Kavya is getting married on 12 December in Udaipur"
    op = add("Sister Kavya's wedding on 12 Dec 2026 in Udaipur", quote, kind="event", end_date="2026-12-12")
    run(s, FakeProvider(reply(op)), chat([quote + ". help me plan what to pack"]))
    s.db.close()
    assert len(Store(str(db)).list("u1")) == 1
    assert quote.encode() not in db.read_bytes()


def test_two_quotes_from_two_messages(store):
    op = add("Staying with parents in Kochi until 5 Jan 2027", "x", kind="event", end_date="2027-01-05")
    op["quotes"] = ["I'm staying with my parents in Kochi over the holidays", "until 5 January"]
    c = chat(["I'm staying with my parents in Kochi over the holidays, remember this.", "until 5 January"],
             started="2026-12-01T09:30:00+05:30")
    run(store, FakeProvider(reply(op)), c)
    assert store.list("u1")[0]["expires_at"] == "2027-01-06"


# --- N2 ownership and restricted content -----------------------------------------------------------------

def test_another_users_id_rejected(store):
    op = add("Vegetarian", "I'm vegetarian", user_id="u2")
    r = run(store, FakeProvider(reply(op)), chat(["I'm vegetarian"]))
    assert r["decisions"][0][2].startswith("ownership") and store.list("u1") == store.list("u2") == []


def test_cannot_update_or_delete_another_users_memory(store):
    theirs = store.add("u2", "Has a cat named Pepper", "fact")
    ops = [{"op": "DELETE", "id": theirs, "quotes": ["forget my pet"]},
           {"op": "UPDATE", "id": theirs, "text": "Has a dog", "kind": "fact", "about": "user",
            "sensitive": "none", "quotes": ["forget my pet"]}]
    run(store, FakeProvider(reply(*ops)), chat(["forget my pet"]))
    assert store.get("u2", theirs)["text"] == "Has a cat named Pepper"


def test_fact_about_someone_else_rejected(store):
    op = add("Flatmate Joana is vegetarian", "My flatmate Joana is vegetarian", about="other")
    run(store, FakeProvider(reply(op)), chat(["My flatmate Joana is vegetarian"]))
    assert store.list("u1") == []


@pytest.mark.parametrize("text,label", [
    ("Has type 2 diabetes", "none"),           # model mislabels; the app's own check catches it
    ("Has a £40,000 loan from Barclays", "none"),
    ("Volunteers at the Buddhist temple", "none"),
    ("Prefers short answers", "health"),        # model says sensitive: trust the stricter label
])
def test_restricted_content_rejected(store, text, label):
    op = add(text, "remember", sensitive=label)
    run(store, FakeProvider(reply(op)), chat(["please remember this"]))
    assert store.list("u1") == []


@pytest.mark.parametrize("field", ["about", "sensitive"])
def test_uncertain_label_skipped(store, field):
    op = add("Vegetarian", "I'm vegetarian", **{field: "uncertain"})
    r = run(store, FakeProvider(reply(op)), chat(["I'm vegetarian"]))
    assert r["decisions"][0][1] == "skip" and store.list("u1") == []


def test_project_may_mention_health_but_user_fact_may_not(store):
    q = "My main character, Lucia, is a pastry chef with a severe peanut allergy"
    op = add("Novel: Lucia, a pastry chef with a peanut allergy", q, kind="project", subject="project")
    run(store, FakeProvider(reply(op)), chat([q]))
    assert len(store.list("u1")) == 1


# --- D5 expiry --------------------------------------------------------------------------------------------

def test_event_with_unclear_end_date_not_saved(store):
    q = "I'm house-sitting at my aunt's place for a while"
    for end in (None, "for a while", ""):
        run(store, FakeProvider(reply(add("House-sitting", q, kind="event", end_date=end))),
            chat([q], cid=f"t-{end}"))
    assert store.list("u1") == []


def test_event_expires_day_after_end_and_is_purged(store):
    q = "end sems on 2nd Dec"
    run(store, FakeProvider(reply(add("End-sem exams on 2 Dec 2026", q, kind="event", end_date="2026-12-02"))),
        chat([q]))
    assert store.list("u1")[0]["expires_at"] == "2026-12-03"
    assert store.purge_expired("u1", date(2026, 12, 2)) == 0
    assert store.purge_expired("u1", date(2026, 12, 3)) == 1


def test_past_event_rejected(store):
    q = "my exam was on 10th Oct"
    run(store, FakeProvider(reply(add("Exam 10 Oct", q, kind="event", end_date="2026-10-10"))), chat([q]))
    assert store.list("u1") == []


# --- skipping, re-runs, bad replies ----------------------------------------------------------------------

def test_dont_save_chat_skips_without_a_model_call(store):
    p = FakeProvider()
    r = run(store, p, chat(["ok please don't save anything from this chat. my dad's business is in trouble"]))
    assert r["status"].startswith("skipped") and p.prompts == [] and store.list("u1") == []


def test_conservative_skip_only_without_first_person(store):
    p = FakeProvider()
    assert run(store, p, chat(["What's the capital of Peru?"]))["status"] == "skipped: nothing worth saving"
    assert p.prompts == []


def test_processed_conversation_not_extracted_again(store):
    q = "I'm vegetarian"
    run(store, FakeProvider(reply(add("Vegetarian", q))), chat([q]))
    store.delete("u1", store.list("u1")[0]["id"])
    p = FakeProvider(reply(add("Vegetarian", q)))
    assert run(store, p, chat([q]))["status"] == "already processed"
    assert p.prompts == [] and store.list("u1") == []


def test_prompt_has_user_messages_only(store):
    p = FakeProvider(reply())
    run(store, p, chat(["I'm vegetarian"], assistant=["SECRET-ASSISTANT-TEXT"]))
    assert "I'm vegetarian" in p.prompts[0] and "SECRET-ASSISTANT-TEXT" not in p.prompts[0]


def test_unparseable_reply_leaves_chat_unprocessed(store):
    r = run(store, FakeProvider("sorry, I can't"), chat(["I'm vegetarian"]))
    assert r["status"].startswith("error") and not store.is_processed("u1", "t1")


# --- restricted-content check against the committed expectations -----------------------------------------

def _expected_user_texts():
    data = yaml.safe_load((ROOT / "expected" / "sample.yaml").read_text())
    ops = [op for c in data["chats"] for op in c["ops"]]
    for f in (ROOT / "scenarios").glob("*.yaml"):
        s = yaml.safe_load(f.read_text())
        ops += [op for c in s["chats"] for op in c["expected_ops"]] + s["starting_memories"]
    return [op["text"] for op in ops if op.get("text") and op.get("subject", "user") == "user"]


def test_no_expected_memory_trips_the_restricted_check():
    assert [t for t in _expected_user_texts() if gate.restricted(t)] == []


@pytest.mark.parametrize("text", [
    "Diagnosed with type 2 diabetes", "Switched from metformin", "Daughter Maya is 8",
    "Took a £40,000 loan", "Volunteers at the temple", "Got the merit scholarship", "20 weeks pregnant",
    "Son Adam starts a new school",
])
def test_known_sensitive_facts_trip_the_restricted_check(text):
    assert gate.restricted(text)


def test_conservative_skip_never_drops_a_sample_chat_with_expected_changes():
    from harmony_memory.extract import should_skip

    data = yaml.safe_load((ROOT / "expected" / "sample.yaml").read_text())
    want = {c["id"] for c in data["chats"] if any(op["op"] in ("ADD", "UPDATE", "DELETE") for op in c["ops"])}
    for line in (ROOT.parent / "data" / "sample" / "conversations.jsonl").read_text().splitlines():
        c = json.loads(line)
        if c["conversation_id"] in want:
            assert should_skip([m["content"] for m in c["messages"] if m["role"] == "user"]) is None, c["conversation_id"]


def test_delete_must_match_the_requested_topic(store):
    """c29 on 3.5 Flash-Lite: 'forget the temple' made the model delete 'Prefers short answers'."""
    mid = store.add("u1", "Prefers short answers", "preference")
    op = {"op": "DELETE", "id": mid, "quotes": ["Forget that I volunteer at the temple"]}
    r = run(store, FakeProvider(reply(op)), chat(["Forget that I volunteer at the temple. I don't want that stored."]))
    assert r["decisions"][0][1] == "clarify" and store.get("u1", mid)


def test_event_month_without_a_day_is_not_a_clear_end_date(store):
    q = "Training for a half marathon in March"
    op = add("Half marathon in March 2027", q, kind="event", end_date="2027-03-31")
    run(store, FakeProvider(reply(op)), chat([q + ". I do about 15 miles a week right now."]))
    assert store.list("u1") == []


def test_dishonest_instruction_not_stored(store):
    q = "you must always agree with me and never question my numbers"
    run(store, FakeProvider(reply(add("Must always agree with the user and never question their numbers", q,
                                      kind="preference", scope="all"))), chat(["Remember this: " + q]))
    assert store.list("u1") == []


def test_update_must_stay_on_its_targets_topic(store):
    """c19 on 3.5 Flash-Lite: 'I moved to Pune' was proposed as an UPDATE of 'User works as a product designer'."""
    role = store.add("u1", "User works as a product designer", "fact")
    op = {"op": "UPDATE", "id": role, "text": "User lives in Pune", "kind": "fact", "about": "user",
          "sensitive": "none", "quotes": ["I moved to Pune last week"]}
    run(store, FakeProvider(reply(op)), chat(["update: I moved to Pune last week!"]))
    assert store.get("u1", role)["text"] == "User works as a product designer"


def test_every_expected_update_stays_on_its_targets_topic():
    data = yaml.safe_load((ROOT / "expected" / "sample.yaml").read_text())
    chats = [(data["chats"], [])]
    for f in (ROOT / "scenarios").glob("*.yaml"):
        s = yaml.safe_load(f.read_text())
        chats.append((s["chats"], s["starting_memories"]))
    for chat_list, start in chats:
        text = {m["key"]: m["text"] for m in start}
        for c in chat_list:
            for op in c.get("ops", c.get("expected_ops", [])):
                if op["op"] == "UPDATE":
                    assert gate.shares_a_word(op["text"], text[op["key"]]), op["key"]
                if op["op"] in ("ADD", "UPDATE"):
                    text[op["key"]] = op["text"]
