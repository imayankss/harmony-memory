"""S4 trust regressions (Mayank, 8 Dec). Separate from the 8 frozen scenarios.

Each test states the behaviour a user should get. Tests that fail today are marked xfail(strict=True) with the
reason, so the failure stays visible and the test turns red the moment a fix lands without updating the mark.
No fix is made here: fixes that change the architecture go to Mayank first.
"""
import json
from datetime import date, datetime

import pytest

from harmony_memory import provider as prov
from harmony_memory.chat import ChatSession
from harmony_memory.extract import extract_chat
from harmony_memory.forget import ForgetHandler
from harmony_memory.provider import FakeProvider, GeminiProvider, ProviderError
from harmony_memory.retrieve import retrieve
from harmony_memory.store import Store

NOW = datetime.fromisoformat("2026-12-08T19:00:00+05:30")


def add_op(text, quote, **kw):
    return {"op": "ADD", "text": text, "kind": kw.pop("kind", "fact"), "about": "user", "sensitive": "none",
            "quotes": [quote], **kw}


def conv(cid, *msgs):
    return {"conversation_id": cid, "user_id": "u1", "started_at": NOW.isoformat(),
            "messages": [{"role": "user", "content": m} for m in msgs]}


# --- 1. Forget the right memory ------------------------------------------------------------------------------

@pytest.mark.xfail(strict=True, reason="bare 'forget that' only drops this chat's recent messages from extraction; "
                                       "it does not delete a stored memory the assistant just recalled")
def test_forget_that_after_recall_removes_the_city_for_a_fresh_chat():
    store = Store()
    store.add("u1", "Lives in Pune, near Baner", "fact")
    s = ChatSession(store, FakeProvider("You live in Pune, near Baner."), "u1", started_at=NOW)
    s.turn("what city do I live in?", now=NOW)
    assert any("Pune" in m["text"] for m in s.last_memories)  # the assistant recalled it
    s.turn("forget that", now=NOW)
    got, _ = retrieve(store, "u1", "which city do I live in?", date(2026, 12, 9))
    assert not any("Pune" in m["text"] for m in got)


@pytest.mark.xfail(strict=True, reason="the local matcher misses 'live' vs 'lives' (stems need 5 letters); without "
                                       "a model the reply then says nothing was saved, which is false")
def test_forget_my_city_removes_it_for_a_fresh_chat():
    store = Store()
    store.add("u1", "Lives in Pune, near Baner", "fact")
    ForgetHandler(store, "u1").handle("forget the city I live in")
    assert retrieve(store, "u1", "which city do I live in?", date(2026, 12, 9))[0] == []


@pytest.mark.xfail(strict=True, reason="the confirmation step does not understand 'first' / 'second'")
def test_delete_the_first_one_keep_the_second():
    store = Store()
    kyoto = store.add("u1", "Trip to Kyoto, 3 to 10 April 2027", "event", expires_at="2027-04-11")
    lisbon = store.add("u1", "Conference trip to Lisbon, 15 to 17 February 2027", "event", expires_at="2027-02-18")
    h = ForgetHandler(store, "u1")
    assert "Which should I delete?" in h.handle("forget about the trip")
    h.handle("delete the first one, keep the second")
    assert store.get("u1", kyoto) is None and store.get("u1", lisbon)


class TimeoutModel:
    def generate(self, prompt, purpose="extract", json_out=True):
        raise ProviderError("gemini-3.5-flash-lite: The read operation timed out")


@pytest.mark.xfail(strict=True, raises=ProviderError,
                   reason="a model timeout during a forget raises instead of telling the user it is unresolved")
def test_model_timeout_during_forget_says_unresolved_and_deletes_nothing():
    store = Store()
    pet = store.add("u1", "Has a dog named Pepper", "fact")
    reply = ForgetHandler(store, "u1", TimeoutModel()).handle("forget my pet")
    assert "unresolved" in reply.lower() or "couldn't" in reply.lower()
    assert store.get("u1", pet)


# --- 2. Make deletion stick ----------------------------------------------------------------------------------

@pytest.mark.xfail(strict=True, reason="the response cache keeps model replies (facts and quotes) on disk; "
                                       "a delete does not touch it")
def test_forgotten_fact_does_not_survive_in_the_response_cache(tmp_path, monkeypatch):
    reply = {"candidates": [{"content": {"parts": [{"text": json.dumps({"ops": [
        add_op("Has a dog named Pepper", "my dog Pepper")]})}]}}], "usageMetadata": {}}
    monkeypatch.setattr(GeminiProvider, "_post", lambda self, body: (reply, 0, 0.0))
    store, p = Store(), GeminiProvider("gemini-3.5-flash-lite", cache_dir=tmp_path)
    extract_chat(store, p, conv("a", "my dog Pepper loves the park"), "u1")
    ForgetHandler(store, "u1").handle("forget my dog Pepper")
    assert store.list("u1") == []
    leftovers = [f for f in tmp_path.rglob("*.json") if "Pepper" in f.read_text()]
    assert leftovers == []


@pytest.mark.xfail(strict=True, reason="the N5 block list is per chat; an extraction that started before a forget "
                                       "in another chat can re-add the fact when it finishes")
def test_late_extraction_does_not_restore_a_fact_forgotten_meanwhile():
    store = Store()
    store.add("u1", "Lives in Pune", "fact")

    class SlowModel:
        def generate(self, prompt, purpose="extract", json_out=True):
            # While this chat's extraction is in flight, the user forgets the city in another chat.
            ForgetHandler(store, "u1").handle("forget that I live in Pune")
            return json.dumps({"ops": [add_op("Lives in Pune", "I live in Pune")]})

    extract_chat(store, SlowModel(), conv("late", "I live in Pune and work from home"), "u1")
    assert store.list("u1") == []


def test_replay_of_an_old_chat_does_not_restore_a_forgotten_fact():
    store, q = Store(), "I live in Pune"
    p = FakeProvider(json.dumps({"ops": [add_op("Lives in Pune", q)]}))
    extract_chat(store, p, conv("old", q), "u1")
    ForgetHandler(store, "u1").handle("forget that I live in Pune")
    assert extract_chat(store, p, conv("old", q), "u1")["status"] == "already processed"
    assert store.list("u1") == []


# --- 3. Respect corrections and scope ------------------------------------------------------------------------

@pytest.mark.xfail(strict=True, reason="nothing checks for a self-correction: a model that quotes 'Jaipur' gets "
                                       "it saved")
def test_self_correction_saves_only_the_corrected_value():
    msg = "I moved to Jaipur, sorry, Jodhpur, last month"
    store = Store()
    p = FakeProvider(json.dumps({"ops": [add_op("Lives in Jaipur", "I moved to Jaipur")]}))
    extract_chat(store, p, conv("c", msg), "u1")
    assert store.list("u1") == []


def test_self_correction_corrected_value_is_saved():
    msg = "I moved to Jaipur, sorry, Jodhpur, last month"
    store = Store()
    p = FakeProvider(json.dumps({"ops": [add_op("Lives in Jodhpur", "Jodhpur, last month")]}))
    extract_chat(store, p, conv("c", msg), "u1")
    assert [m["text"] for m in store.list("u1")] == ["Lives in Jodhpur"]


@pytest.mark.xfail(strict=True, reason="nothing checks that a language request is lasting; a model that turns "
                                       "'write this card in Spanish' into a preference gets it saved")
def test_one_off_language_request_is_not_a_preference():
    msg = "Write this birthday card in Spanish for my colleague"
    store = Store()
    p = FakeProvider(json.dumps({"ops": [add_op("Reply in Spanish", "in Spanish", kind="preference", scope="all")]}))
    extract_chat(store, p, conv("d", msg), "u1")
    assert store.list("u1") == []
