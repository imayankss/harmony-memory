"""S2: retrieval probes from tests/expected/sample.yaml and tests/scenarios/, run on the expected final memories."""
from datetime import date, datetime
from pathlib import Path

import pytest
import yaml

from harmony_memory.retrieve import retrieve
from harmony_memory.store import Store

ROOT = Path(__file__).parent


def build(memories_by_key):
    """Load {key: memory dict} into a fresh store; return (store, id -> key)."""
    store, ids = Store(), {}
    for key, m in memories_by_key.items():
        mid = store.add(m["user"], m["text"], m["kind"], m.get("scope"), m.get("subject", "user"), m.get("expires_at"))
        ids[mid] = key
    return store, ids


def play(start, chats, ops_field):
    """Apply expected ops in order to get the expected final state {key: memory}."""
    state = {m["key"]: dict(m) for m in start}
    for c in chats:
        for op in c[ops_field]:
            if op["op"] in ("ADD", "UPDATE"):
                state[op["key"]] = {**state.get(op["key"], {}), **op, "user": c["user"]}
            elif op["op"] == "DELETE":
                state.pop(op["key"])
    return state


def sample_cases():
    data = yaml.safe_load((ROOT / "expected" / "sample.yaml").read_text())
    state = play([], data["chats"], "ops")
    expected = {m["key"] for ms in data["final_memories"].values() for m in ms}
    assert set(state) == expected | set(data["expired_by_as_of"])  # fixture consistency
    for p in data["retrieval_probes"]:
        yield pytest.param(state, p, data["as_of"], id=p["id"])


def scenario_cases():
    for f in sorted((ROOT / "scenarios").glob("*.yaml")):
        s = yaml.safe_load(f.read_text())
        state = play(s["starting_memories"], s["chats"], "expected_ops")
        for key, text in s.get("expected_final_texts", {}).items():
            state[key]["text"] = text
        expected = {k for ks in s["expected_final_memories"].values() for k in ks}
        assert set(state) == expected, f.name  # fixture consistency
        for p in s["retrieval_probes"]:
            yield pytest.param(state, p, s["as_of"], id=p["id"])


@pytest.mark.parametrize("state,probe,as_of", [*sample_cases(), *scenario_cases()])
def test_probe(state, probe, as_of):
    store, ids = build(state)
    when = probe.get("at", as_of)
    today = date.fromisoformat(when[:10]) if len(when) == 10 else datetime.fromisoformat(when).date()
    got, ms = retrieve(store, probe["user"], probe["message"], today)
    keys = {ids[m["id"]] for m in got}
    assert set(probe["must_use"]) <= keys, f"missing {set(probe['must_use']) - keys}"
    assert not set(probe.get("must_not_use", [])) & keys, f"leaked {set(probe['must_not_use']) & keys}"
    texts = " ".join(m["text"] for m in got).lower()
    assert not [p for p in probe.get("must_not_mention", []) if p.lower() in texts]
    assert all(m["user_id"] == probe["user"] for m in got)
    assert ms < 100  # D9 target: well under 100 ms at p95


def test_chat_session_uses_scoped_memory_and_extracts_at_end():
    import json

    from harmony_memory.chat import ChatSession
    from harmony_memory.provider import FakeProvider

    store = Store()
    store.add("u1", "No cilantro in recipes", "preference", "recipes")
    store.add("u1", "Kavya's wedding 12 Dec 2026 in Udaipur", "event", expires_at="2026-12-13")
    q = "I'm vegetarian"
    p = FakeProvider("Here's a dinner idea.", json.dumps({"ops": [
        {"op": "ADD", "text": "Vegetarian", "kind": "fact", "about": "user", "sensitive": "none", "quotes": [q]}]}))
    s = ChatSession(store, p, "u1", started_at=datetime.fromisoformat("2026-12-01T19:00:00+05:30"))
    s.turn(q + ", give me a dinner recipe", now=datetime.fromisoformat("2026-12-01T19:00:00+05:30"))
    assert "No cilantro" in p.prompts[0] and "wedding" not in p.prompts[0]
    report = s.end()
    assert report["applied"] == 1 and "Here's a dinner idea." not in p.prompts[1]
