"""S0 smoke test: does GEMINI_API_KEY work, and which Gemma 4 models can it use?

Run: python scripts/smoke_gemini.py
The key is read from the environment and sent only in a request header; it is never printed.
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = "https://generativelanguage.googleapis.com/v1beta"


def call(path, body=None):
    req = urllib.request.Request(
        f"{BASE}/{path}",
        data=json.dumps(body).encode() if body else None,
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit("GEMINI_API_KEY is not set")
    try:
        out = call("models/gemini-3.5-flash-lite:generateContent",
                   {"contents": [{"parts": [{"text": "Reply with the single word: ok"}]}]})
        text = out["candidates"][0]["content"]["parts"][0]["text"].strip()
        print(f"gemini-3.5-flash-lite: OK (replied {text!r}, tokens {out.get('usageMetadata', {}).get('totalTokenCount')})")
    except urllib.error.HTTPError as e:
        print(f"gemini-3.5-flash-lite: FAILED (HTTP {e.code})")

    names, token = [], ""
    while True:
        page = call(f"models?pageSize=1000{'&pageToken=' + token if token else ''}")
        names += [m["name"].removeprefix("models/") for m in page.get("models", [])]
        token = page.get("nextPageToken")
        if not token:
            break
    gemma4 = sorted(n for n in names if n.startswith("gemma-4"))
    print("Gemma 4 models:", ", ".join(gemma4) or "none found")


if __name__ == "__main__":
    main()
