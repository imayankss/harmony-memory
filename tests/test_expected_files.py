"""S0 check: the expected-outcome files parse and cover what the plan requires."""
from pathlib import Path

import yaml

ROOT = Path(__file__).parent


def quotes(op):
    """Evidence is one exact user quote, or a list when the support spans messages (S6)."""
    ev = op.get("evidence", [])
    return [ev] if isinstance(ev, str) else ev


def test_sample_expectations_cover_all_30_chats():
    data = yaml.safe_load((ROOT / "expected" / "sample.yaml").read_text())
    assert [c["id"] for c in data["chats"]] == [f"c{i:02d}" for i in range(1, 31)]
    assert all(c["basis"] for c in data["chats"])
    assert set(data["final_memories"]) == {f"u{i}" for i in range(1, 7)}


def test_eight_scenarios_with_required_fields():
    files = sorted((ROOT / "scenarios").glob("*.yaml"))
    assert len(files) == 8
    for f in files:
        s = yaml.safe_load(f.read_text())
        for key in ("id", "covers", "starting_memories", "chats", "expected_final_memories", "retrieval_probes"):
            assert key in s, f"{f.name} missing {key}"
        for chat in s["chats"]:
            assert chat["started_at"] and chat["expected_ops"] is not None


def test_sample_evidence_is_an_exact_user_quote():
    import json

    chats = {}
    for line in (ROOT.parent / "data" / "sample" / "conversations.jsonl").read_text().splitlines():
        c = json.loads(line)
        chats[c["conversation_id"]] = [m["content"] for m in c["messages"] if m["role"] == "user"]
    data = yaml.safe_load((ROOT / "expected" / "sample.yaml").read_text())
    for chat in data["chats"]:
        for op in chat["ops"]:
            for quote in quotes(op):
                assert any(quote in m for m in chats[chat["id"]]), (chat["id"], quote)


def test_scenario_evidence_is_an_exact_user_quote_and_keys_resolve():
    for f in sorted((ROOT / "scenarios").glob("*.yaml")):
        s = yaml.safe_load(f.read_text())
        keys = {m["key"] for m in s["starting_memories"]}
        for chat in s["chats"]:
            user_msgs = [m["content"] for m in chat["messages"] if m["role"] == "user"]
            for op in chat["expected_ops"]:
                for quote in quotes(op):
                    assert any(quote in m for m in user_msgs), (f.name, quote)
                if op["op"] == "ADD":
                    keys.add(op["key"])
                else:
                    assert op["key"] in keys, (f.name, op)
        for user, final in s["expected_final_memories"].items():
            assert set(final) <= keys, (f.name, user)
