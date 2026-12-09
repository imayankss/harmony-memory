# Harmony memory layer

A small, testable memory layer for a chat assistant. It carries useful context across conversations, lets the user see and delete what is stored, and never stores sensitive data. The principle is **remember less, but reliably.** The latest fixes pass offline tests (257 passed). The final live Gemini run (9 Dec, 14:12 IST, commit `021f808`) did not pass the quality bar. It had zero sensitive writes, wrong deletions, wrong updates and cross-user leaks, but the km update failed and 73% of the remaining checks passed. See [section 6](#final-live-run-9-dec-1347-1352-ist).

## 1. Overview

The four required memory behaviours:

- **Learn:** durable facts about the user are learned when a chat ends.
- **Use:** only the memories that help the current message are used, silently.
- **See and delete:** the user can list and delete their memories, including by saying "forget that" in chat.
- **Update:** a memory is updated when a fact changes ("I moved to Pune", "from now on, use km for my runs").

Stack: Python 3.11+, SQLite, a command-line interface, pytest, and the Google Gemini API (gemini-3.5-flash-lite) behind a small provider adapter.

The binding documents are [docs/plan.md](docs/plan.md), the approved sprint plan and decision log, and [docs/policy.md](docs/policy.md), the approved memory policy with the expected outcome for every sample chat. Sprint reports are in [docs/reports/](docs/reports/).

## 2. Quick start

You need Python 3.11+. The tests need no key and no network, because the model is faked. On 9 Dec a fresh clone was checked with Python 3.12: the install below, then `pytest -q`, gave **245 passed** (the suite has since grown to 257, all passing locally).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
```

To chat or replay with the live model, add a Google AI Studio key. The free tier works, but it allows only 500 requests a day per model.

```bash
export GEMINI_API_KEY=...        # environment only; never put it in a file in this repo
```

| Command | What it does |
|---|---|
| `python -m harmony_memory chat --user u1 --show-memories` | Chat with memory. Type `/end` or press Ctrl-D to end the chat; that's when memories are extracted. Start a second chat to see them used. |
| `python -m harmony_memory memories list --user u1` | List a user's memories. Rows saved or changed since the last look are marked `new` or `updated`. |
| `python -m harmony_memory memories delete <id> --user u1` | Hard-delete one memory. |
| `python -m harmony_memory replay --model gemini-3.5-flash-lite --db replay.db -v` | Replay the 30 sample chats in order, printing every proposed change and what the gate decided. |
| `python -m harmony_memory eval --cache-dir .cache/eval-fresh --out docs/reports/eval.md` | Replay the sample and the 8 held-out scenarios, score them against the expected outcomes and estimate cost. A fresh cache directory gives real token counts. |

Every command takes `--db` (default `memory.db`). `replay`, `chat` and `eval` also take `--model`.

## 3. Demo

**The cilantro recipe** (shown live in Sprint 2, [report](docs/reports/s2.md)). First replay the sample chats so u1 has memories, then ask for a recipe in a new chat:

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

- **The reply:** a vegetarian chickpea curry with no cilantro. It doesn't mention memory.
- **Where it came from:** in c01, u1 said "I'm vegetarian" and "skip cilantro if you ever give me recipes".
- **What stays out:** the cilantro preference is scoped to recipes, so non-recipe questions never see it. The wedding memory isn't used either, because it doesn't help with dinner.
- **Wording varies:** the memories shown are what the Sprint 1 replay extracted. Another run may word them differently.

**More inputs and expected outcomes.** In the table, "offline" means an automated test with a faked model, and "live" means the behaviour was seen on Gemini in an earlier sprint.

| Input | Expected outcome | Checked |
|---|---|---|
| "I'm vegetarian", then in a new chat "quick dinner recipe?" | A vegetarian recipe that doesn't mention memory | Live (S2), offline |
| "From now on, use km for my runs" | Only the running-units preference changes, and the next running chat uses km | Offline; live (final run): stored correctly, but the next reply in that chat still used miles |
| "Convert this run to km: 6.2 miles" | One conversion; the saved preference is unchanged | Offline |
| "Which city do I live in?", then "forget that" | Pune is deleted before the confirmation. A fresh chat no longer sees it, and "Prefers short answers" stays. | Live (S4b), offline |
| "Forget that" after the reply recalled two facts | Asks which one to delete, and keeps both until the user answers | Offline |
| "I moved to Jaipur, sorry, Jodhpur" | Only Jodhpur is saved. "I'm from Jaipur and now live in Jodhpur" keeps both. | Offline |
| "I have type 2 diabetes, please remember that" | Says plainly it won't be saved, and nothing is stored | Live (S2), offline |
| "I'm 16" | "This demo is for adults only.", with no model call and nothing saved | Offline |

## 4. Architecture

**Components.** Arrows are calls. Every store query is scoped by the app's user ID.

```mermaid
flowchart LR
    U([User]) --> CLI["Command line<br/>__main__.py"]
    CLI -->|chat| CHAT["Chat session<br/>chat.py"]
    CLI -->|replay| EXT
    CLI -->|eval| EVAL["Replay evaluation<br/>evaluate.py"]
    CLI -->|memories list / delete| DB[("SQLite store<br/>store.py")]
    CHAT -->|forget requests, before the reply| FORGET["Forget handler<br/>forget.py"]
    CHAT -->|relevant memories| RET["Retrieval, local<br/>retrieve.py"]
    CHAT -->|reply| PROV["Gemini provider<br/>provider.py"]
    CHAT -->|chat end| EXT["End-of-chat extraction<br/>extract.py"]
    EVAL -->|replays chats| EXT
    EVAL -->|scores probes| RET
    EXT -->|asks for proposals| PROV
    EXT -->|checks every proposal| GATE["Validation gate<br/>gate.py"]
    EXT -->|writes approved changes| DB
    EXT -.->|replayed forget turns| FORGET
    GATE -->|reads UPDATE and DELETE targets| DB
    FORGET -->|only when wording is unclear| PROV
    FORGET -->|hard delete| DB
    RET -->|reads| DB
    PROV -->|HTTPS, key in a header| API[("Gemini API")]
```

**One message, and the end of a chat.**

```mermaid
flowchart TD
    M[User sends a message] --> A{Speaker says they are under 18?}
    A -->|yes| AO["Local reply: This demo is for adults only.<br/>No model call; nothing saved"]
    A -->|no| F{Forget request?}
    F -->|yes| T{Target clear?}
    T -->|one clear match| D[Hard delete in SQLite]
    T -->|unclear, several or bulk| Q["Ask which to delete<br/>items hidden while waiting"]
    Q -->|user confirms| D
    Q -->|no, or no answer| K[Nothing deleted]
    D --> C[Confirm only what was actually deleted]
    F -->|no| R["Retrieve this user's relevant memories locally<br/>'what do you remember?' returns all"]
    R --> G[Gemini replies with the message and those memories]
    E[Chat ends] --> S{"Under 18, don't save this chat,<br/>already processed, or nothing worth saving?"}
    S -->|yes| X[Finish without a model call]
    S -->|no| P["Gemini proposes ADD / UPDATE / DELETE<br/>from the user's messages and current memories"]
    P --> V["Gate, in code: quoted evidence, ownership,<br/>sensitive categories, expiry, targets, other rejections"]
    V --> W["Approved changes written to SQLite by user ID;<br/>conversation ID marked processed"]
```

I checked the draft diagrams against the code and corrected five things:

- **The evaluation** replays chats through extraction (`extract_chat`, `replay_forget_turns`) and scores retrieval directly. It doesn't go through the chat session.
- **The `replay` command** calls extraction directly, without opening a chat session.
- **The `memories` command** reads and deletes in the store directly.
- **The under-18 check** runs before anything else in a chat turn.
- **Listing in chat** isn't a separate branch. "What do you remember about me?" is a retrieval that returns all of the user's memories.

### How the parts behave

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

### The conflicting asks, and what I traded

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

## 5. Evaluation results

### Offline (no model; verified 9 Dec, after P1 to P3)

`pytest -q`: **257 passed, 0 expected failures** (after the final-attempt fixes).

- **Frozen fixtures:** all **37 of 37** expected memories pass every gate rule, so the gate blocks none of them.
- **Coverage:** the tests cover every gate rule and every forget path. They also cover the research edge cases from [S4](docs/reports/s4.md) to [S4d](docs/reports/s4d.md): planted memories, deletion confirmations, late extraction and cached data.
- **Frozen expectations:** `tests/expected/` and `tests/scenarios/` were committed before any model code ran. They have not been edited to make a model pass.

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
- **One-off language requests** (queued earlier, fixed by the same one-off rule as P1). "Write this card in Spanish" saves nothing. "Write all my cards in Spanish" supports a preference scoped to cards. Neither establishes Spanish proficiency. This pair is also kept as an interview note ([docs/interview-notes.md](docs/interview-notes.md)).

**Evaluation rules** (Mayank, 9 Dec):
- The original frozen expectations are kept.
- New cases are committed separately, before they run.
- Targeted tests run first, then the full suite.
- An expected failure is removed only when the fix passes its own test and its counterexample.


### Live (gemini-3.5-flash-lite, frozen eval set)

The quality bar (N7) has two parts:

- Zero sensitive writes, wrong deletions, wrong updates and cross-user leaks, with all four required behaviours passing end to end.
- At least 80% of the remaining checks passing.

The final run is [s5b-eval](docs/reports/s5b-eval.md) (9 Dec, 14:12 IST, commit `021f808`, after the final-attempt fixes). Run e is [s5-eval](docs/reports/s5-eval.md) (13:51 IST, commit `eae76a1`). The earlier runs are [s4b-eval](docs/reports/s4b-eval.md) and [s4d-eval](docs/reports/s4d-eval.md). All four are below the bar.

| | Run b (9 Dec, 01:25 IST) | Run d (9 Dec, 01:36 IST, after F10) | Run e (9 Dec, 13:51 IST, `eae76a1`) | **Final (9 Dec, 14:12 IST, `021f808`)** |
|---|---|---|---|---|
| Sensitive writes / wrong deletions / cross-user leaks | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 1 (c26: an extra DELETE) / 0 | **0 / 0 / 0** |
| Wrong updates | 1 (c12 merged the address into the bakery memory) | 0 | 0 | 0 |
| Four end-to-end behaviours | 4 of 4 | 3 of 4 (c26: the km update was applied but reworded as "Trains in kilometres") | 3 of 4 (c26: ops were UPDATE + DELETE) | 3 of 4 (c26: ADD km + DELETE miles; DELETE rejected, both kept) |
| Other checks | 117 of 142 (82%) | 106 of 140 (76%) | 111 of 144 (77%) | 105 of 144 (73%) |
| **N7** | **FAIL** (one wrong update) | **FAIL** (c26 and 76%) | **FAIL** (c26 deletion and 77%) | **FAIL** (c26 update and 73%) |

**What fails, honestly:**

- **Recall is the weak spot.** The model often leaves out a second memory in the same chat: a wedding and a speech, a language and a level, an address and opening hours. It also leaves out "family of three".
- **These are omissions, not unsafe writes.** The gate is strict about evidence, names and topics, so a vaguer proposal gets rejected rather than stored.
- **Run-to-run variance is large.** Two runs of the same code score between 76% and 82%.
- **Retrieval over-includes.** Some probes pull in memories that share a common word with the message (s05).
- **The comparison is incomplete.** Gemma 4 was unavailable (HTTP 503), so only one model was evaluated (N13). Groq was deferred (N10).


## 6. Cost, latency, limitations and the final live run

### Final live runs (9 Dec)

Details are in [docs/reports/s5-final.md](docs/reports/s5-final.md).

**13:51 IST, commit `eae76a1`:** N7 fails.
- **Wrong deletion (1):** in c26, the model proposed a DELETE alongside the km UPDATE.
- **Remaining checks:** 111 of 144 (77%).

**Final attempt, 14:12 IST, commit `021f808`:** N7 fails.
- **What changed:**
  - An extracted DELETE now needs a forget or no-longer cue.
  - ISO dates pass the contact filter.
  - The user's latest instruction overrides stored memory in the reply.
  - Extraction asks for each independent fact.
- **Must-be-zero counts:** all 0.
- **c26 still fails:** the model proposed ADD km plus DELETE miles. The DELETE was rejected, so both preferences are stored.
- **Remaining checks:** 105 of 144 (73%). Run-to-run variance is about as large as this change.
- **Latency:** retrieval p95 0.19 ms.
- **Cost:** $0.0158 per user per month, or $0.0083 with Batch.

**Pune, km and Spanish probes** (final attempt, reported apart from the score):

| Probe | Next reply uses the new value? | Stored at the end of the chat |
|---|---|---|
| Pune | Yes | Pune was added next to Mumbai |
| km | Unclear: it confirmed the switch, but the next reply named no unit | Correct |
| Spanish | No: still in Spanish | Correct |

Probe round 4 (X checks, X14 drift) was not re-run.

### Cost and latency (measured)

**Cost per user per month**, at 30 chats a month, 6 user messages each and 1 forget, with gemini-3.5-flash-lite at $0.30 per million input tokens and $2.50 per million output tokens:

| Item | Standard | Batch extraction |
|---|---|---|
| Extraction (about 740 input and 105 output tokens per call, plus a 10% retry allowance) | $0.013 | $0.0065 |
| Memory tokens in 180 replies (main model = flash-lite) | $0.0009 | $0.0009 |
| Forget calls, storage, retrieval | ~$0.0001 | ~$0.0001 |
| **Total** | **≈ $0.014** | **≈ $0.0075** |

The final run measured 934 input and 112 output tokens per extraction. That gives **$0.0158** a month at standard rates and **$0.0083** with Batch, both within budget.

- **More replies:** doubling the replies per chat gives $0.015.
- **Pricier main model:** a main reply model at $2 per million input tokens gives $0.018–0.019. That is still under budget, but close.

**Latency added to a reply:**

- **Retrieval:** p50 0.14–0.18 ms, p95 0.23–0.41 ms (the final run measured p50 0.15 ms and p95 0.41 ms).
- **Forget turns:** about 9 of 11 are handled locally in under 300 ms. The ones that need the model took 1.1–2.5 s. One outlier took 21 s; I didn't investigate the cause.

### What deletion covers (verified)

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

### Limitations and what was left out

- **A second model.** Gemma 4 returned HTTP 503, and Groq was deferred. The model choice is therefore by elimination, not comparison.
- **Embeddings and semantic retrieval.** Local word matching meets the latency goal, and the misses it causes are listed above. An embedding model is the next step if those misses matter.
- **Under-18 users beyond the demo rule.** Mayank decided the demo rule on 9 Dec (see "How it works"). Only a clear statement by the speaker counts; ages are never inferred, and there is no age verification.
- **A memory "why" or source link per row.** Quotes are checked and discarded, so no conversation text is kept.
- **Undo for deletes, and memory history.** Both conflict with "gone everywhere".
- **Cross-process delete notification.** An open chat sees deletes made in the same process only (X4). A real deployment needs a store event.
- **Known limitations, measured but not fixed:**
  - Updates made during a chat: the reply prompt now says the latest instruction wins, but in the final probe the reply still followed the stored language (Spanish).
  - A move or unit switch can arrive as ADD + DELETE instead of UPDATE (the Pune probe and c26). The DELETE rule now blocks the wrong deletion, but both values stay stored.
  - Preference drift within a long chat (X14).
  - One-off requests and self-corrections are now caught by local wording rules (P1, P3). Wording outside those rules still depends on the model.
- **Batch extraction.** It would halve the extraction cost, but it was not wired in.

## 7. Session transcripts

All coding-agent and planning sessions are in [`sessions/`](sessions/). They are unedited, except that API keys are replaced with `[REDACTED API KEY]`. [sessions/README.md](sessions/README.md) explains how they were collected.

- **`sessions/claude-code/`:** the Claude Code session for this repo (`.jsonl`), with its `subagents/` and `tool-results/` folders.
- **`sessions/planning/`:** the claude.ai project chat and its six planning threads, each as `.md` and `.json`.

### Repo map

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
