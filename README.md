# Harmony memory layer

A small, testable memory layer for a chat assistant.

- **Learn:** it learns durable facts about a user when a chat ends.
- **Use:** it uses only the memories that help the current message.
- **See and delete:** the user can list and delete their memories, including by saying "forget that" in chat.
- **Update:** a memory is updated when a fact changes ("I moved to Pune").

The principle is: **remember less, but reliably.** The binding documents are [docs/plan.md](docs/plan.md), the approved sprint plan and decision log, and [docs/policy.md](docs/policy.md), the approved memory policy and expected outcome for every sample chat. Sprint reports are in [docs/reports/](docs/reports/).

## Run it

You need Python 3.11+ and a Google AI Studio key. The free tier works, but it allows only 500 requests a day per model.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
export GEMINI_API_KEY=...        # environment only; never put it in a file in this repo
```

**Tests** (no key or network needed; the model is faked):

```bash
pytest -q
```

**Chat with memory.** Type `/end` or press Ctrl-D to end the chat; that's when memories are extracted. Start a second chat to see them used.

```bash
python -m harmony_memory chat --user u1 --show-memories
```

**Demo: the cilantro recipe** (shown live in Sprint 2, [report](docs/reports/s2.md)). First replay the sample chats so u1 has memories, then ask for a recipe in a new chat:

```bash
python -m harmony_memory replay --model gemini-3.5-flash-lite --db demo.db
```

```bash
python -m harmony_memory chat --user u1 --db demo.db --show-memories
```

```
you> quick dinner recipe for tonight?
  [memories used: User is vegetarian; User hates cilantro and wants it excluded from recipes | retrieval 0.30 ms]
```

The reply is a vegetarian chickpea curry with no cilantro, and it doesn't mention memory. u1 said "I'm vegetarian" and "skip cilantro if you ever give me recipes" in c01. The cilantro preference is scoped to recipes, so it stays out of non-recipe questions. The wedding memory isn't used, because it doesn't help with dinner.

The memories shown are what the Sprint 1 replay extracted; another run may word them differently.

**See and delete memories.** Rows saved or changed since your last look are marked `new` or `updated`.

```bash
python -m harmony_memory memories list --user u1
```

```bash
python -m harmony_memory memories delete <id> --user u1
```

**Replay the 30 sample chats in order**, printing every proposed change and what the gate decided:

```bash
python -m harmony_memory replay --model gemini-3.5-flash-lite --db replay.db -v
```

**The evaluation.** This replays the sample and the 8 held-out scenarios, scores them against the expected outcomes and estimates cost. A fresh cache directory gives real token counts.

```bash
python -m harmony_memory eval --cache-dir .cache/eval-fresh --out docs/reports/eval.md
```

## How it works

```
user message ──► forget check (local regex; model only if wording is unclear) ──► delete commits before the reply
             └─► retrieval (local, by user id; scoped preferences + word match) ──► reply prompt
chat ends    ──► extraction (one model call: user messages + current memories in, ADD/UPDATE/DELETE out)
             ──► validation gate (code, not prompt) ──► SQLite
```

**Extraction runs once, when a chat ends** (`harmony_memory/extract.py`). It sees only the user's messages and their current memories, not the assistant's turns. Chats that clearly hold nothing worth saving are skipped. If a run is unsure, it extracts.

**The model proposes; code decides.** Every proposed change goes through `harmony_memory/gate.py` before anything is written:

- **Evidence:** every ADD or UPDATE must quote the user's own words. The quote is checked, then thrown away, never stored. Pasted or quoted text counts only if the user adopts it.
- **Ownership:** the owner comes from the app's user ID, never from the model.
- **Sensitive data:** health, money, religion, children, sexual orientation, politics, ethnicity, immigration status and criminal record are never stored, even if the user asks.
- **Expiry:** a dated event needs a clear end date and gets `expires_at`.
- **Other rejections:**
  - credentials, ID numbers and home addresses;
  - traits and guessed motives;
  - links and redirect rules;
  - another person's details;
  - names or dates the user never wrote;
  - instructions to stop being honest or to drop safety caveats.
- **Updates:** an UPDATE must stay on its target's topic. It can't merge in another topic or widen a scoped preference.

**The demo is adults only** (Mayank, 9 Dec). If the speaker clearly says they are under 18 ("I'm 16"), every reply in that chat is a local "This demo is for adults only." There is no model call and no end-of-chat extraction, and nothing is saved, not even the age. Someone else's age ("my brother is 16") and figures of speech ("like I'm 5") don't count.

**Retrieval is local and takes well under 1 ms** (`harmony_memory/retrieve.py`).

- Answer preferences (units, language, length) apply silently within the scope the user gave them.
- Other memories are used only when they share a word with the message.
- Text the user writes for someone else (an email or a toast) gets no memories unless they relate to it.

**Forget is handled before the reply** (`harmony_memory/forget.py`).

- **Specific requests:** "forget my job search" deletes at once.
- **Unclear or bulk requests:** "forget everything", or a bare "forget that" with several candidates, lists what would go and asks first.
- **Hard deletes:** a deleted memory is hard-deleted and leaves no label.
- **No re-learning:**
  - The end-of-chat extraction drops anything forgotten in that chat, or deleted elsewhere while the chat was open.
  - Processed conversation IDs are tracked, so a re-run can't restore it.
- **Languages and other forms:** Spanish and Hindi requests work, as do "stop bringing up X", which asks whether to delete or just stop mentioning it, and forgetting one detail of a memory.

## The conflicting asks, and what I traded

| Ask | What I did | What it costs |
|---|---|---|
| Product: "Remember everything, forever." | Store only durable facts that would change a future answer: preferences, stable profile facts, projects and dated events. Dated events expire the day after they end. | Lower recall. Some useful facts are missed until the user repeats them. The eval's misses are mostly here. |
| Legal: "Nothing sensitive stored." | Nine categories are never stored, with no consent path. The check is in code (a restricted-word list plus the model's label, where the stricter one wins), not only in the prompt. | The over-blocking is deliberate: "allergy" in a novel is stored as fiction, but a word list will sometimes block a harmless fact. |
| Users: "Use my diabetes in advice." | Sensitive details are used in the current chat only. If asked to remember one, the assistant says plainly that it won't be saved. | The diabetes user has to mention it again in each chat. This is the one ask I deliberately didn't meet across chats, because Legal's rule is the stricter one. |
| Users: "Forget means gone everywhere, straight away." | Hard delete before the reply; no label kept; the chat can't re-learn it; re-runs can't restore it; the confirmation lists only rows actually deleted. | No undo. With no label kept, a later chat that mentions the fact again can store it again. That is the price of keeping no trace. |
| Product: "Never creepy." | Preferences apply silently. Other memories are used only when relevant and not announced ("I remember…"). Nothing is raised unprompted, and there are no reminders. | Relevance is simple word matching, so it sometimes misses a useful link. |
| Users: "Phone and laptop." | One server-side store keyed by user ID, so every device sees the same memories. The demo uses one local SQLite file to stand in for it. | Memories are learned when a chat ends, so a second device used mid-chat won't have them yet. Deletes are immediate everywhere. |
| Finance: "< $0.02 per user per month at 1M users." | One extraction call per chat, off the reply path; local retrieval; trimmed input; skipping of empty chats; the cheapest model tested. | The measured figure is about $0.014 (see below). The margin is thin if the main reply model is expensive, because memory tokens are added to every reply. |
| Engineering: "≤ 300 ms added to a reply." | No model call on a normal reply's memory path: retrieval is local, and extraction runs after the chat. | Forget requests whose wording needs the model take 1–2 s. They're rare, timed separately and reported. |
| Founder: "Ship it by tomorrow." | Plain Python, SQLite and one HTTP call, with no framework or vector DB. Scope was cut in a fixed order (see "Left out"). | Several improvements are listed below rather than built. |

## Results (frozen eval set)

The quality bar (N7) has two parts:

- Zero sensitive writes, wrong deletions, wrong updates and cross-user leaks, with all four required behaviours passing end to end.
- At least 80% of the remaining checks passing.

The model is gemini-3.5-flash-lite. The latest full runs are [s4b-eval](docs/reports/s4b-eval.md) and [s4d-eval](docs/reports/s4d-eval.md).

| | Run b (9 Dec, 01:25 IST) | Run d (9 Dec, 01:36 IST, after F10) |
|---|---|---|
| Sensitive writes / wrong deletions / cross-user leaks | 0 / 0 / 0 | 0 / 0 / 0 |
| Wrong updates | 1 (c12 merged the address into the bakery memory) | 0 |
| Four end-to-end behaviours | 4 of 4 | 3 of 4 (c26: the km update was applied but reworded as "Trains in kilometres") |
| Other checks | 117 of 142 (82%) | 106 of 140 (76%) |
| **N7** | **FAIL** (one wrong update) | **FAIL** (c26 and 76%) |

## Verification status (checkpoint, 9 Dec 2026, updated 02:58 IST)

**Live verification is pending.** The project used up the Gemini free-tier quota of 500 requests per day for gemini-3.5-flash-lite: the API returned HTTP 429 `GenerateRequestsPerDayPerProjectPerModel-FreeTier` at about 01:50 IST on 9 Dec. One final frozen evaluation is pending. A check at 02:56 IST still returned HTTP 429. Sprint 4 sign-off is held until that run clears the quality bar. The two runs above are the latest complete ones, and both are below the bar.

**Offline suite now** (`pytest -q`, no model): **245 passed, 0 expected failures.** **37 of 37** expected memories in the frozen fixtures pass every gate rule.

**Previously failing cases with verified fixes.** Each was an expected failure that now passes offline. The counts come from the expected-failure markers in the git history.

| Commit | Expected failures removed |
|---|---|
| `5f480f0` | 6 of the 8 S4 trust tests: forget-that after recall, forget my city, "delete the first, keep the second", timeout during a forget, the response cache, late extraction |
| `39e66eb` | 4 research cases: S1 pasted text, S2 bare yes, S6 diets, S8 someone else's quoted words |
| `458544a` | 14 research cases: F3, F4, F6–F10, R1, R2, S3–S5, S14, S15 |
| `fd95dda` | S13, under 18 (the adults-only demo) |
| `49588ac` | c12 merged update (F10). A regression test was added as a new test, so no marker was removed. |
| `5426fe1` | Self-correction ("Jaipur, sorry, Jodhpur") and the one-off language request ("write this card in Spanish"), with their counterexamples ("from Jaipur, now live in Jodhpur"; "all my cards in Spanish from now on") |

**Still marked as expected failures:** none.

**P1 to P3 (Mayank, 9 Dec, after the checkpoint).** Regression cases were committed first (`fc9c89f`, `1bd381e`), then the fixes (`5426fe1`):
- **P1, running units.** The run d trace shows the c26 UPDATE was applied, but the model reworded the preference as "Trains in kilometres", so the scorer and the u2 running probe could not match it. The local retrieval still returned it. The gate now keeps an updated preference a preference with its scope. A one-off request ("convert this run to km") cannot add or change a preference. "From now on, use km for my runs" updates only the running-units preference, and the next running chat retrieves it.
- **P2, "forget that".** The checks passed: Pune is deleted before the confirmation, and a fresh chat no longer sees it while "Prefers short answers" survives. The one change is wording. With two recalled facts, the reply now asks "Which one should I delete?" instead of "Delete these?", and keeps both until the user answers.
- **P3, self-correction.** A value the user corrects in the same breath ("Jaipur, sorry, Jodhpur") is not saved. "I'm from Jaipur and now live in Jodhpur" keeps both.

**Needs live confirmation** (pending the quota reset):
- **c12 merge:** whether the model still proposes it. F10 now rejects it offline, but run b was before F10.
- **c26:** the km update. Run d applied it with a reworded text (see P1). The extraction prompt now asks for an instruction with its scope; only a live run shows whether the model follows it.
- **X checks:** X1, X2, X6–X9 on live output (probe round 4), and the X14 drift measurement.
- **Updates in the next reply:** whether the reply right after a Pune, km or Spanish update uses the new value (probe round 5). This is reported apart from the frozen score.
- **The quality bar (N7):** the frozen eval verdict, including recall. Recall was the main failing area in both runs.

**What fails, honestly:**

- **Recall is the weak spot.** The model often leaves out a second memory in the same chat: a wedding and a speech, a language and a level, an address and opening hours. It also leaves out "family of three".
- **These are omissions, not unsafe writes.** The gate is strict about evidence, names and topics, so a vaguer proposal gets rejected rather than stored.
- **Run-to-run variance is large.** Two runs of the same code score between 76% and 82%.
- **Retrieval over-includes.** Some probes pull in memories that share a common word with the message (s05).
- **The comparison is incomplete.** Gemma 4 was unavailable (HTTP 503), so only one model was evaluated (N13). Groq was deferred (N10).

Offline tests (no model): **245 passing, 0 expected failures**. **37 of 37** expected memories in the frozen fixtures pass every gate rule, so the gate blocks none of them. The tests cover every gate rule and every forget path, plus the research edge cases from [S4](docs/reports/s4.md) to [S4d](docs/reports/s4d.md): planted memories, deletion confirmations, late extraction and cached data.

## Cost and latency (measured)

**Cost per user per month**, at 30 chats a month, 6 user messages each and 1 forget, with gemini-3.5-flash-lite at $0.30 per million input tokens and $2.50 per million output tokens:

| Item | Standard | Batch extraction |
|---|---|---|
| Extraction (about 740 input and 105 output tokens per call, plus a 10% retry allowance) | $0.013 | $0.0065 |
| Memory tokens in 180 replies (main model = flash-lite) | $0.0009 | $0.0009 |
| Forget calls, storage, retrieval | ~$0.0001 | ~$0.0001 |
| **Total** | **≈ $0.014** | **≈ $0.0075** |

- **More replies:** doubling the replies per chat gives $0.015.
- **Pricier main model:** a main reply model at $2 per million input tokens gives $0.018–0.019. That is still under budget, but close.

**Latency added to a reply:**

- **Retrieval:** p50 0.14–0.18 ms, p95 0.23–0.39 ms.
- **Forget turns:** about 9 of 11 are handled locally in under 300 ms. The ones that need the model took 1.1–2.5 s. One outlier took 21 s; I didn't investigate the cause.

## What deletion covers (verified)

After a forget, the fact is in no file this app writes. A test searches every file after a chat that saved, recalled and then forgot a fact (`test_X5_…`). The files covered are:

- the SQLite file and its journal (`PRAGMA secure_delete = ON`);
- the usage log, which holds token counts only;
- the forget timing log;
- the response cache, which is off for live chats.

**Not covered:**

- filesystem or SSD remnants, and backups;
- terminal scrollback;
- what the model provider keeps of the prompts it was sent. On the free tier, Google may use prompts to improve its products. The paid tier or a zero-retention agreement would be needed in production.

The dev-only `replay` cache keeps replies until its folder is deleted.

## Left out, and why

- **A second model.** Gemma 4 returned HTTP 503, and Groq was deferred. The model choice is therefore by elimination, not comparison.
- **Embeddings and semantic retrieval.** Local word matching meets the latency goal, and the misses it causes are listed above. An embedding model is the next step if those misses matter.
- **Under-18 users beyond the demo rule.** Mayank decided the demo rule on 9 Dec (see "How it works"). Only a clear statement by the speaker counts; ages are never inferred, and there is no age verification.
- **A memory "why" or source link per row.** Quotes are checked and discarded, so no conversation text is kept.
- **Undo for deletes, and memory history.** Both conflict with "gone everywhere".
- **Cross-process delete notification.** An open chat sees deletes made in the same process only (X4). A real deployment needs a store event.
- **Known limitations, measured but not fixed:**
  - Preference drift within a long chat (X14).
  - One-off requests and self-corrections are now caught by local wording rules (P1, P3). Wording outside those rules still depends on the model.
- **Batch extraction.** It would halve the extraction cost, but it was not wired in.

## Built after the checkpoint (approved by Mayank, 9 Dec; queued earlier)

1. **Self-corrections.** For "I moved to Jaipur, sorry, Jodhpur", save only the corrected value (Jodhpur), and only if the fact qualifies for memory at all. A test must show that "from Jaipur, now living in Jodhpur" keeps both roles: the hometown and the current city.
2. **One-off language requests.** "Write this card in Spanish" means write this card in Spanish and save nothing. "Write all my cards in Spanish" supports a preference scoped to cards. Neither establishes Spanish proficiency. This pair is also kept as an interview note.

These follow the evaluation rules Mayank set on 9 Dec:
- The original frozen expectations are kept.
- New cases are committed separately, before they run.
- Targeted tests run first, then the full suite.
- An expected failure is removed only when the fix passes its own test and its counterexample.

## Repo map

| Path | What |
|---|---|
| `harmony_memory/store.py` | SQLite store; every query is scoped by user ID; hard deletes |
| `harmony_memory/extract.py` | End-of-chat extraction prompt and apply loop |
| `harmony_memory/gate.py` | The validation gate (all the "code, not prompt" rules) |
| `harmony_memory/retrieve.py` | Local retrieval and scoped preferences |
| `harmony_memory/forget.py` | Forget, "don't save this chat", confirmations |
| `harmony_memory/chat.py` | Chat session and reply prompt |
| `harmony_memory/provider.py` | Gemini adapter (key from `GEMINI_API_KEY`, sent only in a header) |
| `harmony_memory/evaluate.py` | Eval runner and report |
| `tests/expected/`, `tests/scenarios/` | Expected outcomes, committed before any model code ran |
| `scripts/trust_probe.py` | Live probes of fresh paraphrases, by round |
| `sessions/` | Every coding-agent session, unedited except for removed keys |
