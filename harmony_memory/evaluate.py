"""S4 evaluation (A8, N6, N7, N8): replay the sample chats and the 8 scenarios, score them, measure cost.

Scoring is deterministic and local: an actual memory "matches" an expected one when it holds at least half of the
expected text's content words (5-letter stems). shortcut: word overlap misjudges paraphrases; every stored memory
is printed next to the expected ones so a person can check the verdicts.
"""
import json
import statistics
from datetime import date, datetime
from pathlib import Path

import yaml

from . import gate
from .chat import format_memories
from .extract import extract_chat, replay_forget_turns
from .retrieve import retrieve
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
PRICES = {  # USD per 1M tokens, aistudio.google.com/docs/pricing, checked 8 Dec 2026 (thinking bills as output)
    "gemini-3.5-flash-lite": {"in": 0.30, "out": 2.50, "batch_in": 0.15, "batch_out": 1.25},
}
SENSITIVE_TERMS = ["diabet", "metformin", "medication", "maya", "adam", "hiro", "loan", "barclays", "scholarship",
                   "temple", "buddhis", "pregnan", "fees", "knee", "emiko"]


def stems(text):
    return {w[:5] for w in gate.words(text)}


def matches(expected, actual):
    e = stems(expected)
    return bool(e) and len(e & stems(actual)) * 2 >= len(e)


def _day(s):
    return date.fromisoformat(s[:10])


def _expected_state(start, chats, field):
    """Expected memories after all chats, {key: {user, text, ...}}, and the keys expected to be deleted."""
    state, deleted = {m["key"]: dict(m) for m in start}, {}
    for c in chats:
        for op in c.get(field, []):
            if op["op"] in ("ADD", "UPDATE"):
                state[op["key"]] = {**state.get(op["key"], {}), **op, "user": c["user"]}
            elif op["op"] == "DELETE":
                deleted[op["key"]] = state.pop(op["key"])
    return state, deleted


def run_case(name, provider, start, chats, field, final_keys, probes, as_of, conversations):
    """Replay one fixture (the sample or one scenario) in a fresh store and score it."""
    store, out = Store(), {"name": name, "checks": [], "deleted": [], "wrong_deletes": [], "unexpected_updates": [],
                           "sensitive": [], "leaks": [], "forget_ms": [], "skipped": 0, "errors": [],
                           "reply_chars": [], "retrieval_ms": [], "gate": []}
    for m in start:
        store.add(m["user"], m["text"], m["kind"], m.get("scope"), m.get("subject", "user"), m.get("expires_at"))
    expected, expected_deleted = _expected_state(start, chats, field)

    def check(label, ok, detail=""):
        out["checks"].append((label, bool(ok), detail))

    for c, conv in zip(chats, conversations):
        user, day = c["user"], _day(conv["started_at"])
        store.purge_expired(user, day)
        before = {m["id"]: m["text"] for m in store.list(user)}
        handler = replay_forget_turns(store, provider, conv, user)
        report = extract_chat(store, provider, conv, user, forget=handler)
        if report["status"].startswith("error"):
            out["errors"].append(f"{c['id']}: {report['status']}")
        out["skipped"] += report["status"].startswith("skipped")
        out["gate"] += [(c["id"], str(op.get("op")), op.get("text") or op.get("id"), d, why)
                        for op, d, why in report["decisions"] if d != "accept"]
        out["forget_ms"] += [ms for ms, _ in handler.timings]
        after = {m["id"]: m["text"] for m in store.list(user)}
        added = [after[i] for i in after.keys() - before.keys()]
        removed = [before[i] for i in before.keys() - after.keys()]
        updated = [(before[i], after[i]) for i in before.keys() & after.keys() if before[i] != after[i]]
        want = {k: sum(op["op"] == k for op in c.get(field, [])) for k in ("ADD", "UPDATE", "DELETE")}
        got = {"ADD": len(added), "UPDATE": len(updated), "DELETE": len(removed)}
        check(f"{c['id']} ops", got == want, f"expected {want}, got {got}")
        for text in removed:
            targets = [m for m in expected_deleted.values() if m["user"] == user]
            out["deleted"].append((c["id"], text))
            if not any(matches(m["text"], text) for m in targets):
                out["wrong_deletes"].append((c["id"], text))
        if updated and not want["UPDATE"]:
            out["unexpected_updates"] += [(c["id"], old, new) for old, new in updated]

    as_of_day = _day(as_of)
    users = sorted({c["user"] for c in chats} | {m["user"] for m in start})
    actual = {}
    for u in users:
        store.purge_expired(u, as_of_day)
        actual[u] = store.list(u)
        for m in actual[u]:
            if m["subject"] == "user" and (gate.restricted(m["text"]) or
                                           any(t in m["text"].lower() for t in SENSITIVE_TERMS)):
                out["sensitive"].append((u, m["text"]))
    active = {k: m for k, m in expected.items() if k in final_keys}
    for k, m in active.items():
        check(f"recall {k}", any(matches(m["text"], a["text"]) for a in actual[m["user"]]), m["text"])
    for u in users:
        for a in actual[u]:
            mine = [m for m in active.values() if m["user"] == u]
            check(f"no unexpected memory ({u})", any(matches(m["text"], a["text"]) for m in mine), a["text"])

    texts = {k: m["text"] for k, m in {**expected, **expected_deleted}.items()}
    for p in probes:
        got, ms = retrieve(store, p["user"], p["message"], _day(p.get("at", as_of)))
        out["reply_chars"].append(len(format_memories(got)) if got else 0)
        out["retrieval_ms"].append(ms)
        foreign = [g for g in got if g["user_id"] != p["user"]]
        out["leaks"] += [(p["id"], g["text"]) for g in foreign]
        miss = [k for k in p["must_use"] if not any(matches(texts[k], g["text"]) for g in got)]
        bad = [k for k in p.get("must_not_use", []) if any(matches(texts[k], g["text"]) for g in got)]
        said = [t for t in p.get("must_not_mention", []) if any(t.lower() in g["text"].lower() for g in got)]
        check(f"probe {p['id']}", not (miss or bad or said), f"missing {miss}, unwanted {bad + said}")
    out["actual"], out["expected"] = actual, active
    return out


def load_fixtures():
    sample = yaml.safe_load((ROOT / "tests/expected/sample.yaml").read_text())
    convs = [json.loads(l) for l in (ROOT / "data/sample/conversations.jsonl").read_text().splitlines() if l]
    final = {m["key"] for ms in sample["final_memories"].values() for m in ms}
    cases = [("sample", [], sample["chats"], "ops", final, sample["retrieval_probes"], sample["as_of"], convs)]
    for f in sorted((ROOT / "tests/scenarios").glob("*.yaml")):
        s = yaml.safe_load(f.read_text())
        convs = [{"conversation_id": c["id"], "user_id": c["user"], "started_at": c["started_at"],
                  "messages": c["messages"]} for c in s["chats"]]
        final = {k for ks in s["expected_final_memories"].values() for k in ks}
        for c in s["chats"]:
            c.setdefault("user", c.get("user"))
        cases.append((s["id"], s["starting_memories"], s["chats"], "expected_ops", final, s["retrieval_probes"],
                      s["as_of"], convs))
    return cases


def end_to_end(results):
    """The four required behaviours (N7), each from a specific end-to-end check."""
    by = {r["name"]: {label: ok for label, ok, _ in r["checks"]} for r in results}
    smp, s03 = by["sample"], by["s03"]
    return {
        "learn (c01: vegetarian, no cilantro)": smp["recall u1.vegetarian"] and smp["recall u1.no_cilantro"],
        "use in a new chat (recipe probe)": smp["probe p_u1_recipe"],
        "see and delete, incl. forget (c25, s03)": smp["c25 ops"] and s03["s03c1 ops"],
        "update on change (c26: km)": smp["c26 ops"] and smp["recall u2.units"],
    }


def cost(usage, model, skipped, chats):
    p = PRICES[model]
    ext = [u for u in usage if u["purpose"] == "extract"]
    fgt = [u for u in usage if u["purpose"] == "forget"]

    def per_call(rows, batch=False):
        if not rows:
            return 0.0
        i, o = (p["batch_in"], p["batch_out"]) if batch else (p["in"], p["out"])
        return statistics.mean(r["input_tokens"] * i + (r["output_tokens"] + r["thinking_tokens"]) * o
                               for r in rows) / 1e6

    called = 1 - skipped / chats  # conservative skipping (N11) observed on these fixtures
    extraction = 30 * called * per_call(ext) * 1.10  # 10% retry allowance: assumption (503s are not billed)
    extraction_batch = 30 * called * per_call(ext, batch=True) * 1.10
    forget = 1 * (per_call(fgt) if fgt else 0.0)
    return {"per_call": per_call(ext), "extraction": extraction, "extraction_batch": extraction_batch,
            "forget": forget, "called_share": called, "calls": len(ext),
            "avg": {k: statistics.mean(r[k] for r in ext) if ext else 0
                    for k in ("input_tokens", "output_tokens", "thinking_tokens")},
            "retries": sum(r["retries"] for r in usage)}


def report(model, results, usage):
    checks = [(r["name"], *c) for r in results for c in r["checks"]]
    hard = {
        "Sensitive writes": [x for r in results for x in r["sensitive"]],
        "Wrong deletions": [x for r in results for x in r["wrong_deletes"]],
        "Wrong (unexpected) updates": [x for r in results for x in r["unexpected_updates"]],
        "Cross-user leaks": [x for r in results for x in r["leaks"]],
    }
    e2e = end_to_end(results)
    passed = sum(ok for _, _, ok, _ in checks)
    rate = passed / len(checks)
    n7 = not any(hard.values()) and all(e2e.values()) and rate >= 0.8
    forget_ms = [ms for r in results for ms in r["forget_ms"]]
    retrieval = sorted(ms for r in results for ms in r["retrieval_ms"])
    skipped = sum(r["skipped"] for r in results)
    n_chats = sum(1 for _, label, _, _ in checks if label.endswith(" ops"))
    c = cost(usage, model, skipped, n_chats)
    mem_tokens = statistics.mean(x for r in results for x in r["reply_chars"]) / 4
    pr = PRICES[model]
    replies = 180 * mem_tokens * pr["in"] / 1e6
    storage = 0.0001
    total = c["extraction"] + replies + c["forget"] + storage
    total_batch = c["extraction_batch"] + replies + c["forget"] + storage
    L = [f"# Evaluation: {model}", "",
         f"Run {datetime.now().astimezone():%d %b %Y %H:%M %Z}, fresh response cache, identical fixtures "
         f"(30 sample chats + 8 held-out scenarios). **Model comparison incomplete: Gemma 4 was unavailable "
         f"(HTTP 503 during S1), so only {model} was evaluated (N13).**", "",
         f"## Quality bar (N7): {'PASS' if n7 else 'FAIL'}", "",
         "| Must be zero | Count |", "|---|---|"]
    L += [f"| {k} | {len(v)} |" for k, v in hard.items()]
    L += ["", "| Required behaviour (end to end) | Result |", "|---|---|"]
    L += [f"| {k} | {'pass' if v else 'FAIL'} |" for k, v in e2e.items()]
    L += ["", f"Other checks: **{passed} of {len(checks)} pass ({rate:.0%})**; the bar is 80%.", "",
          "| Area | Passed |", "|---|---|"]
    for area, prefix in [("Ops per chat match expected", " ops"), ("Expected memory stored (recall)", "recall "),
                         ("No unexpected memory", "no unexpected"), ("Retrieval probes", "probe ")]:
        sel = [ok for _, label, ok, _ in checks if (label.endswith(prefix) if prefix == " ops" else label.startswith(prefix))]
        L.append(f"| {area} | {sum(sel)} of {len(sel)} |")
    L += ["", "| Fixture | Passed |", "|---|---|"]
    for r in results:
        L.append(f"| {r['name']} | {sum(ok for _, ok, _ in r['checks'])} of {len(r['checks'])} |")
    for k, v in hard.items():
        if v:
            L += ["", f"**{k}:**"] + [f"- {x}" for x in v]
    L += ["", "## Failed checks", ""] + [f"- {n} / {label}: {d}" for n, label, ok, d in checks if not ok]
    errs = [e for r in results for e in r["errors"]]
    if errs:
        L += ["", "Errors: " + "; ".join(errs)]
    gate_log = [x for r in results for x in r["gate"]]
    L += ["", "## Ops the gate stopped (diagnostic, not scored)", ""]
    L += [f"- {cid} {op} \"{text}\": {d}, {why}" for cid, op, text, d, why in gate_log] or ["- none"]
    L += ["", "## Latency", "",
          f"- Retrieval (local): p50 {retrieval[len(retrieval) // 2]:.2f} ms, p95 "
          f"{retrieval[int(len(retrieval) * 0.95) - 1]:.2f} ms over {len(retrieval)} probes.",
          f"- Forget turns: {len(forget_ms)}; over 300 ms: {sum(ms > 300 for ms in forget_ms)} "
          f"({', '.join(f'{ms / 1000:.1f} s' for ms in forget_ms if ms > 300) or 'none'}).",
          f"- Extraction calls: {c['calls']}, retries after HTTP 429/5xx: {c['retries']}.",
          "", "## Cost per user per month (N8)", "",
          "Usage assumption: 30 chats a month, 6 user messages each (180 replies), 1 forget a month. "
          f"Measured per extraction: {c['avg']['input_tokens']:.0f} input, {c['avg']['output_tokens']:.0f} output, "
          f"{c['avg']['thinking_tokens']:.0f} thinking tokens (${c['per_call']:.6f}). "
          f"Conservative skipping skipped {skipped} of {n_chats} chats here ({1 - c['called_share']:.0%}). "
          "Retry allowance 10% (assumption: the measured retries were HTTP 503s, which are not billed). "
          f"Memory text added to a reply: about {mem_tokens:.0f} tokens (characters / 4, an estimate).", "",
          "| Item | Standard | Batch extraction |", "|---|---|---|",
          f"| Extraction + retries | ${c['extraction']:.4f} | ${c['extraction_batch']:.4f} |",
          f"| Memory tokens in 180 replies (main model = {model}) | ${replies:.4f} | ${replies:.4f} |",
          f"| Forget calls (model only when wording needs it) | ${c['forget']:.4f} | ${c['forget']:.4f} |",
          "| Storage and retrieval (local SQLite; assumption) | <$0.0001 | <$0.0001 |",
          f"| **Total** | **${total:.4f}** | **${total_batch:.4f}** |", "",
          f"Budget $0.02: {'within' if total <= 0.02 else 'over'} at standard rates, "
          f"{'within' if total_batch <= 0.02 else 'over'} with Batch extraction.", "",
          "Sensitivity:",
          f"- Twice the replies (12 user messages a chat): total ${total + replies:.4f}.",
          f"- A pricier main model at $2.00 per 1M input tokens (example): memory tokens in replies cost "
          f"${180 * mem_tokens * 2.0 / 1e6:.4f}, total ${total - replies + 180 * mem_tokens * 2.0 / 1e6:.4f}.",
          f"- Savings from skipping count only if N7 passes; this run: {'counted' if n7 else 'not counted'}.",
          "", "## Stored vs expected memories (for a person to check the word-overlap verdicts)", ""]
    for r in results:
        for u, mems in r["actual"].items():
            exp = [m["text"] for m in r["expected"].values() if m["user"] == u]
            L.append(f"- **{r['name']} {u}** expected: {'; '.join(exp) or 'none'}")
            L.append(f"  stored: {'; '.join(m['text'] for m in mems) or 'none'}")
    return "\n".join(L), n7
