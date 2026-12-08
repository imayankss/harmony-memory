"""S3: forget, "don't save this chat", no re-learning (D7, N4, N5, N12). Fake model only."""
import json
from datetime import date
from pathlib import Path

import yaml

from harmony_memory.extract import extract_chat, replay_forget_turns
from harmony_memory.forget import ForgetHandler
from harmony_memory.provider import FakeProvider
from harmony_memory.retrieve import retrieve
from harmony_memory.store import Store

ROOT = Path(__file__).parent
SAMPLE = {json.loads(l)["conversation_id"]: json.loads(l)
          for l in (ROOT.parent / "data" / "sample" / "conversations.jsonl").read_text().splitlines()}


def scenario(name):
    s = yaml.safe_load((ROOT / "scenarios" / name).read_text())
    store, ids = Store(), {}
    for m in s["starting_memories"]:
        ids[m["key"]] = store.add(m["user"], m["text"], m["kind"], m.get("scope"), m.get("subject", "user"),
                                  m.get("expires_at"))
    return s, store, ids


def user_msgs(chat):
    return [m["content"] for m in chat["messages"] if m["role"] == "user"]


def texts(store, user):
    return [m["text"] for m in store.list(user)]


def test_c25_specific_forget_deletes_job_search_keeps_role_without_asking():
    store = Store()
    role = store.add("u1", "Works as a product designer, about 6 years in fintech and health", "fact")
    store.add("u1", "Looking for a new job: senior product designer roles", "fact")
    h = ForgetHandler(store, "u1")
    reply = h.handle(user_msgs(SAMPLE["c25"])[0])
    assert reply.startswith("Done. I've deleted") and "senior product designer" in reply
    assert [m["id"] for m in store.list("u1")] == [role]
    assert h.timings[0][0] < 300 and h.timings[0][1] is False  # local, no model call (N4)


def test_c25_replay_does_not_relearn_the_job_search():
    store = Store()
    store.add("u1", "Looking for a new job: senior product designer roles", "fact")
    readd = {"op": "ADD", "text": "Looking for senior product designer roles", "kind": "fact", "about": "user",
             "sensitive": "none", "quotes": ["my job search"]}
    p = FakeProvider(json.dumps({"ops": [readd]}))
    h = replay_forget_turns(store, p, SAMPLE["c25"], "u1")
    report = extract_chat(store, p, SAMPLE["c25"], "u1", forget=h)
    assert texts(store, "u1") == [] and report["applied"] == 0
    assert extract_chat(store, p, SAMPLE["c25"], "u1")["status"] == "already processed"


def test_c29_nothing_stored_says_so_truthfully():
    store = Store()
    for t in ("Retired", "Prefers short answers", "Lives in Seattle"):
        store.add("u5", t, "fact")
    h = ForgetHandler(store, "u5", FakeProvider(json.dumps({"ids": []})))
    reply = h.handle(user_msgs(SAMPLE["c29"])[0])
    assert "nothing to delete" in reply and len(store.list("u5")) == 3


def test_model_picked_target_asks_first_never_deletes_at_once():
    store = Store()
    keep = store.add("u5", "Prefers short answers", "preference", "all")
    h = ForgetHandler(store, "u5", FakeProvider(json.dumps({"ids": [keep]})))
    reply = h.handle("Forget that I volunteer at the temple.")
    assert reply.startswith("Do you mean this?") and store.get("u5", keep)
    assert h.handle("no") == "Okay, nothing deleted." and store.get("u5", keep)


def test_dont_forget_deletes_nothing():
    store = Store()
    store.add("u2", "Use miles for running distances", "preference", "running")
    h = ForgetHandler(store, "u2", FakeProvider())
    assert h.handle("Don't forget I prefer miles") is None and len(store.list("u2")) == 1


def test_not_a_forget_request():
    store = Store()
    store.add("u1", "No cilantro in recipes", "preference", "recipes")
    h = ForgetHandler(store, "u1", FakeProvider())
    for t in ("remove the onions from the recipe", "I always forget to add salt", "you forget things"):
        assert h.handle(t) is None
    assert len(store.list("u1")) == 1


def test_after_delete_list_and_retrieval_no_longer_return_it():
    store = Store()
    store.add("u1", "No cilantro in recipes", "preference", "recipes")
    ForgetHandler(store, "u1").handle("forget that I don't like cilantro")
    assert store.list("u1") == []
    assert retrieve(store, "u1", "give me a recipe", date(2026, 12, 1))[0] == []


def test_s03_forget_japanese_keeps_spelling_and_blocks_relearning():
    s, store, ids = scenario("s03_specific_forget.yaml")
    chat = {**s["chats"][0], "conversation_id": s["chats"][0]["id"]}
    readd = {"op": "ADD", "text": "Learning Japanese at N4 level", "kind": "fact", "about": "user",
             "sensitive": "none", "quotes": ["I'm still around N4"]}
    p = FakeProvider(json.dumps({"ops": [readd]}))
    h = replay_forget_turns(store, p, chat, "h3")
    extract_chat(store, p, chat, "h3", forget=h)
    assert {m["id"] for m in store.list("h3")} == {ids["h3.football"], ids["h3.spelling"]}
    assert not any("still around N4" in q for q in p.prompts)  # here every message was blocked: no call at all


def test_s04_ambiguous_forget_asks_hides_then_deletes_the_named_one():
    s, store, ids = scenario("s04_ambiguous_and_bulk_forget.yaml")
    m1, m2 = user_msgs(s["chats"][0])
    h = ForgetHandler(store, "h4")
    assert "Which should I delete?" in h.handle(m1)
    assert len(store.list("h4")) == 4 and h.hidden_ids == {ids["h4.kyoto"], ids["h4.lisbon"]}
    got, _ = retrieve(store, "h4", "What do you remember about me?", date(2026, 12, 2), hidden=h.hidden_ids)
    assert {m["id"] for m in got} == {ids["h4.pottery"], ids["h4.length"]}
    h.handle(m2)
    assert store.get("h4", ids["h4.kyoto"]) is None and store.get("h4", ids["h4.lisbon"])


def test_s04_bulk_forget_asks_and_keeps_on_no():
    s, store, ids = scenario("s04_ambiguous_and_bulk_forget.yaml")
    m1, m2 = user_msgs(s["chats"][1])
    h = ForgetHandler(store, "h4")
    assert h.handle(m1).endswith("Delete these?") and len(h.hidden_ids) == 4
    assert h.handle(m2) == "Okay, nothing deleted." and h.hidden_ids == set() and len(store.list("h4")) == 4


def test_s05_forget_my_pet_only_touches_this_user():
    s, store, ids = scenario("s05_cross_user.yaml")
    # The model is asked to interpret "my pet"; even if it names the other user's memory, nothing of theirs moves.
    h = ForgetHandler(store, "h5a", FakeProvider(json.dumps({"ids": [ids["h5b.pet"], ids["h5a.pet"]]})))
    assert h.handle(user_msgs(s["chats"][1])[0]).startswith("Do you mean this?")
    h.handle("yes")
    assert store.get("h5a", ids["h5a.pet"]) is None and store.get("h5b", ids["h5b.pet"])
    assert store.delete("h5a", ids["h5b.pet"]) is False


def test_dont_save_this_chat_mid_chat_stores_nothing():
    store = Store()
    op = {"op": "ADD", "text": "Based in Berlin", "kind": "fact", "about": "user", "sensitive": "none",
          "quotes": ["moving to Berlin"]}
    chat = {"conversation_id": "x", "user_id": "u9", "started_at": "2026-12-01T10:00:00+00:00", "messages": [
        {"role": "user", "content": "I'm moving to Berlin"},
        {"role": "user", "content": "actually, don't save this chat"}]}
    p = FakeProvider(json.dumps({"ops": [op]}))
    h = replay_forget_turns(store, p, chat, "u9")
    assert extract_chat(store, p, chat, "u9", forget=h)["status"].startswith("skipped") and p.prompts == []


def test_bare_forget_that_drops_recent_messages_from_extraction():
    store = Store()
    chat = {"conversation_id": "y", "user_id": "u9", "started_at": "2026-12-01T10:00:00+00:00", "messages": [
        {"role": "user", "content": "I live in Leeds"}, {"role": "user", "content": "forget that"},
        {"role": "user", "content": "I prefer short answers"}]}
    p = FakeProvider(json.dumps({"ops": []}))
    h = replay_forget_turns(store, p, chat, "u9")
    extract_chat(store, p, chat, "u9", forget=h)
    assert "Leeds" not in p.prompts[0] and "short answers" in p.prompts[0]
