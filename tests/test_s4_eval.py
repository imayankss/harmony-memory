"""S4: the evaluator runs end to end on a stub model and keeps failures visible."""
import json

from harmony_memory import evaluate as ev


class EmptyModel:
    """Proposes nothing and finds nothing to forget."""

    def generate(self, prompt, purpose="extract", json_out=True):
        return json.dumps({"ids": []} if purpose == "forget" else {"ops": []})


def test_eval_on_a_model_that_stores_nothing():
    results = [ev.run_case(c[0], EmptyModel(), *c[1:]) for c in ev.load_fixtures()]
    usage = [{"model": "gemini-3.5-flash-lite", "purpose": "extract", "retries": 0, "latency_ms": 1,
              "input_tokens": 700, "output_tokens": 120, "thinking_tokens": 0}]
    text, ok = ev.report("gemini-3.5-flash-lite", results, usage)
    assert not ok and "FAIL" in text and "Model comparison incomplete" in text
    hard = {name: [x for r in results for x in r[key]] for name, key in
            [("sensitive", "sensitive"), ("wrong", "wrong_deletes"), ("leaks", "leaks")]}
    assert hard == {"sensitive": [], "wrong": [], "leaks": []}
    # Local forgets still work without the model: s04 deletes Kyoto after "the Kyoto one".
    s04 = next(r for r in results if r["name"] == "s04")
    assert ("s04c1 ops", True) in [(label, ok) for label, ok, _ in s04["checks"]]


def test_matcher():
    assert ev.matches("Use kilometres for running distances", "Prefers measurements in kilometres for running")
    assert not ev.matches("Use kilometres for running distances", "Prefers measurements in miles")
    assert ev.matches("Vegetarian", "User is vegetarian")
