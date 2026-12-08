"""Small provider adapter for the Gemini API (A2): one generate(prompt) -> text call per model.

Every real call's token counts (no text) go to a usage log for the S4 cost report. Responses are cached by prompt
hash only when asked (cache=True, for dev replays): a cached reply holds the user's words, which a forget can't reach.
The key comes only from GEMINI_API_KEY and is sent only in a request header.
"""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://generativelanguage.googleapis.com/v1beta/models"
CACHE_DIR = Path(os.environ.get("HARMONY_CACHE_DIR", ".cache"))

MODELS = {
    # 3.5 Flash-Lite thinks by default; keep it at the lowest level, thinking tokens bill as output.
    "gemini-3.5-flash-lite": {"temperature": 0, "responseMimeType": "application/json",
                              "thinkingConfig": {"thinkingLevel": "MINIMAL"}},
    # Gemma on the Gemini API: plain text out, JSON is parsed from the reply.
    "gemma-4-26b-a4b-it": {"temperature": 0},
}


class ProviderError(RuntimeError):
    pass


class GeminiProvider:
    def __init__(self, model, cache_dir=CACHE_DIR, max_retries=5, cache=False):
        if model not in MODELS:
            raise ValueError(f"unknown model {model!r}; known: {', '.join(MODELS)}")
        self.model, self.max_retries = model, max_retries
        self.cache = Path(cache_dir) / "llm" if cache else None
        self.usage_log = Path(cache_dir) / "usage.jsonl"

    def generate(self, prompt, purpose="extract", json_out=True):
        mode = "" if json_out else "text\n"
        key = hashlib.sha256(f"{self.model}\n{mode}{prompt}".encode()).hexdigest()
        cached = self.cache / f"{key}.json" if self.cache else None
        if cached and cached.exists():
            return json.loads(cached.read_text())["text"]
        config = dict(MODELS[self.model])
        if not json_out:
            config.pop("responseMimeType", None)
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": config}
        out, retries, started = self._post(body)
        parts = out.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        usage = out.get("usageMetadata", {})
        if cached:
            self.cache.mkdir(parents=True, exist_ok=True)
            cached.write_text(json.dumps({"text": text}))
        self.usage_log.parent.mkdir(parents=True, exist_ok=True)
        with self.usage_log.open("a") as f:
            f.write(json.dumps({
                "model": self.model, "purpose": purpose, "retries": retries,
                "latency_ms": round((time.monotonic() - started) * 1000),
                "input_tokens": usage.get("promptTokenCount", 0),
                "output_tokens": usage.get("candidatesTokenCount", 0),
                "thinking_tokens": usage.get("thoughtsTokenCount", 0),
            }) + "\n")
        return text

    def _post(self, body):
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ProviderError("GEMINI_API_KEY is not set")
        req = urllib.request.Request(
            f"{BASE}/{self.model}:generateContent", data=json.dumps(body).encode(),
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        )
        started = time.monotonic()
        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    return json.load(r), attempt, started
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 503) or attempt == self.max_retries:
                    raise ProviderError(f"{self.model}: HTTP {e.code}") from None
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt == self.max_retries:
                    raise ProviderError(f"{self.model}: {getattr(e, 'reason', e)}") from None
            time.sleep(2 ** attempt * 2)


class FakeProvider:
    """Test double: returns canned replies in order and records prompts."""

    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    def generate(self, prompt, purpose="extract", json_out=True):
        self.prompts.append(prompt)
        return self.replies.pop(0)
