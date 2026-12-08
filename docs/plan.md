# Harmony memory layer: sprint plan (approved)

Status (8 Dec 2026, 16:50 UTC): **plan approved; S0 ready to start on Mayank's machine. No code written.**
Deadline: brief received 7:48 PM IST on 8 Dec 2026, hand-in due 7:48 PM IST on 10 Dec 2026. Planning time counts toward the 6-hour cap, and the planning threads go into `sessions/`.
Coding runs in Claude Code on Mayank's machine. LLM access: one Google AI Studio key, set only as a local environment variable (never in files or chats).
Policy: the approved [policy doc](https://claude.ai/artifact/FDREfpWR3EY4BLEov276DV) (a copy goes into the repo as `docs/policy.md`).

## Objective
Build a small, testable memory layer for a chat assistant that extracts memories when a chat ends, updates or deletes them when facts change, retrieves only what helps the current message, and lets users list and delete memories, including "forget that" in chat. It must behave sensibly on unseen chats, and the README must explain how the conflicting asks were traded off.

## Decision log (all approved by Mayank, 8 Dec 2026)
| # | Decision |
|---|---|
| A1 | Python. |
| A2 | Provider adapter; test Gemini 3.5 Flash-Lite and Gemma 4 (`gemma-4-26b-a4b-it`) (both free on one Google key); keep the cheapest that passes N7. (Changed 8 Dec: 3.5 Flash-Lite replaces 2.5 Flash-Lite, see N9.) |
| A3 | Extraction runs once when each chat ends. "Don't save this chat" skips the whole chat. Explicit forget requests are handled before the next reply. |
| A4 | The model proposes ADD / UPDATE / DELETE / NO CHANGE. Before saving, the app checks the user's words support it, it is about the right user, and policy allows it. A correction changes only the affected memory. |
| A5 | One SQLite table, one row per memory, stable ID and owner. Every read, update and delete is scoped to the current user. (N5 adds a small processed-conversations table.) |
| A6 | Preferences apply within the scope the user gave. Other memories are used only when they help answer the current message. |
| A7 | Keyword check flags possible forget requests; the app works out the meaning; unclear target → ask; a deleted memory can't be restored by extraction from an earlier message. |
| A8 | Replay the 30 sample chats in order; compare both models on ~8 new scenarios with expected outcomes written first; identical inputs and starting memories; report wrong deletions and cross-user disclosures separately. |
| Policy | D1-D9 and P1-P10 as in the policy doc, including: sensitive categories never stored; dated events expire after their confirmed end date; an event with an unclear end date is not saved (on an explicit "remember this", ask "Until when should I remember this?" and save once an expiry is set); forget keeps no label; full incremental cost counts toward $0.02. |
| N1 | **Evidence.** Every ADD or UPDATE must carry an exact quote from a user message (never the assistant) that supports it; the app checks the quote is present. The quote is used only for validation and is never stored. A DELETE is checked against the user's request and the target ID, without keeping the erased text. |
| N2 | **Ownership and restricted content.** Ownership comes from the application's user ID, never from the model. Model labels are treated as fallible: uncertain cases are skipped, and the app checks for obvious restricted content before writing. Facts clearly attributed to a user's project are kept with the project. |
| N3 | **Scoped preferences.** Start with explicit preference scopes and simple local matching (no embedding model). If the topic of the message is unclear, the scoped preference is left out. A local embedding model is added only if testing shows it fixes meaningful misses. Latency is measured, not assumed. |
| N4 | **Forget handling.** Clear forget requests are handled locally, without a model call. A model is called only when the wording needs interpretation. If the target is still ambiguous, ask before deleting. Forget turns are timed separately and any over 300 ms is reported. |
| N5 | **No re-learning.** A temporary block list lives through that chat's extraction. Processed conversation IDs are tracked so a retry or re-run can't restore a deleted memory. No permanent label names a forgotten topic. |
| N6 | **Tests.** Expected outcomes are committed before either model runs. Identical cases for both models. Wrong deletions and cross-user leaks are reported separately. |
| N7 | **Quality bar.** Zero observed sensitive writes, wrong deletions and cross-user leaks. Each of the four required behaviours (learn, use in a new chat, see and delete incl. "forget that", update on change) passes an end-to-end test. At least 80% of the remaining checks pass; counts are reported. |
| N8 | **Cost.** Assume 30 chats and 1 forget per user per month. Count extraction input and output tokens, memory tokens added to each reply, and incremental local compute and storage. Use measured retries when available, otherwise a 10% retry allowance labelled as an assumption. Show how more replies per chat or a pricier assistant model change the cost. Pick the cheapest model that passes N7. |
| N9 | **Gemini model** (8 Dec, after S0): `gemini-3.5-flash-lite` replaces Gemini 2.5 Flash-Lite in both the smoke test and the A2 comparison. Its paid price is 3 to 6 times higher, so the D8 estimate is over $0.02 (see policy D8); the measured cost in S4 decides. |
| N10 | **Groq deferred** (8 Dec): not in the comparison; named in the README as a possible next step. |
| N11 | **Cost levers** (approved 8 Dec, for S1): (a) input trimming: the extractor gets only the chat's user messages and this user's current memories, not assistant turns; (b) conservative skipping: extraction is skipped only for a chat that clearly holds nothing worth saving, and when in doubt it runs. The S4 cost measurement stays. 3.5 Flash-Lite stays in the comparison (Mayank reported the 2.5 endpoint returned 404). |
| N12 | **S1 gate additions** (approved 8 Dec, after S1): (a) a DELETE must share a topic word with the memory it removes; otherwise nothing is deleted and the user is asked to confirm (S3 asks in chat; end-of-chat extraction applies nothing); (b) an event needs an end date stated with a day; (c) instructions that would make the assistant dishonest are never stored. A sensitive label from the model stays conservative: it wins even when the local check finds nothing. |
| N13 | **Gemma 4 deferred** (8 Dec): HTTP 503s from the API during S1; not retried until Mayank decides. |
| N14 | **S3 safeguards kept** (8 Dec, after S3): an UPDATE whose new text shares no word with its target is rejected; a forget whose wording shares no word with the memory asks first even when the model finds one target (scenario s05 updated to ask, then delete on "yes"). |
| Schedule | Drop the persistent source-conversation column; keep the write-time evidence check. Policy checks run in S1, before the first persistent memory write. Keep expiry and all 8 held-out scenarios. If time runs short, trim sprint ceremony and optional retrieval tuning first. Ask Mayank before reducing test coverage. |

## Time budget
| Sprint | Outcome | Time |
|---|---|---|
| S0 | Repo, session logging, expected outcomes for the sample chats and the 8 held-out scenarios committed | 30 min |
| S1 | Store, provider adapter, extraction, validation gate (N1, N2, policy, expiry) before any persistent write | 95 min |
| S2 | Retrieval with scoped preferences (N3) + demo chat | 45 min |
| S3 | Forget, list, "don't save this chat" (N4, N5, D7) | 55 min |
| S4 | Eval: sample replay + model comparison (N6, N7) + cost report (N8) | 55 min |
| S5 | README and hand-in | 20 min |
| | **Total** | **5h00**, plus ~55 min planning ≈ **5h55** |

---

## Sprints

### S0 Setup and expected outcomes (30 min)
Tasks
- Private repo, Python skeleton, pytest, `.env.example`, `.gitignore` (`.env` ignored), `CLAUDE.md`, `docs/plan.md`, `docs/policy.md`.
- Confirm the Claude Code session `.jsonl` appears under `~/.claude/projects/`.
- `data/sample/conversations.jsonl`; `tests/expected/sample.yaml` with the policy doc's per-chat outcomes and final memories.
- `tests/scenarios/` with 8 held-out scenarios: starting memories, chat(s), expected ops, final memories, retrieval probes (use / must not use), forget checks.
- Commit all of it before any model code exists. Last step: a one-line smoke test that the Google key works.

Verify
- `pytest` runs; a session `.jsonl` exists; the expected-outcomes commit precedes any model code in `git log`.

### S1 Store, extraction, validation gate (95 min)
Tasks
- SQLite `memories(id, user_id, text, kind, scope, subject, created_at, updated_at, expires_at)`; `processed_conversations(conversation_id, user_id, processed_at)`. Every query takes `user_id` from the app.
- Provider adapter for Gemini 3.5 Flash-Lite and Gemma 4 (`gemma-4-26b-a4b-it`); response cache keyed by prompt hash; token counts logged.
- End-of-chat extractor (N11): the chat's user messages + the user's current memories in, assistant turns left out; a chat that clearly holds nothing worth saving is skipped, and when in doubt extraction runs; ops out (ADD / UPDATE / DELETE / NO CHANGE) with quote and labels.
- Validation gate before any write: N1 quote check (quote discarded after), N2 ownership from app ID + uncertain-label skip + restricted-content check, policy categories, expiry (clear end date → `expires_at`; unclear → not saved).
- `replay` command; skip already-processed conversation IDs.

Verify
- Unit tests with a fake model: each op type; missing or assistant-only quote → rejected; another user's ID → rejected; restricted content → rejected; uncertain label → skipped; UPDATE changes only its target row; unclear-date event → not saved; quotes never reach the database.
- Skipping never drops a chat that has an expected ADD/UPDATE in `tests/expected/sample.yaml`; skipped chats are counted.
- Replay matches `tests/expected/sample.yaml` for c08, c15, c16, c17, c20 (nothing sensitive) and the single-row updates in c19, c23, c26, c27, c30.

### S2 Retrieval and demo chat (45 min)
Tasks
- Scope matching with simple local rules; scoped preference left out when the topic is unclear; other memories by simple local relevance.
- Reply prompt: apply memories without mentioning them unless asked or needed; sensitive requests to remember get the limit explained; an unclear-date event the user asks to remember gets "Until when should I remember this?".
- `chat --user <id>` CLI: a new chat with memory; ending it runs extraction.
- Time retrieval.

Verify
- Probes from the expected files (u1 recipe → vegetarian, no cilantro, no wedding; u1 non-recipe → no cilantro; u2 running → km; u4 → English; unrelated → nothing contextual).
- Retrieval latency measured and reported.

### S3 Forget and list (55 min)
Tasks
- Keyword flag on every user message; clear requests resolved locally; model call only when interpretation is needed; ambiguous target → ask (D7: unclear or bulk lists, hides and asks).
- "Don't save this chat" marks the chat skipped. N5 block list through extraction.
- `memories list --user` and `memories delete <id>`.
- Forget-turn timing logged separately.

Verify
- c25 deletes the job search and target title, keeps the current role, no confirmation. c29: nothing to delete, said truthfully. "Don't forget I prefer miles" deletes nothing. A fact forgotten mid-chat isn't re-added at extraction or on a replay. After a delete, list and retrieval no longer return it.

### S4 Eval, model choice, cost (55 min)
Tasks
- Runner: sample replay + 8 scenarios for both models from identical fixtures.
- Report: pass counts per area, sensitive writes, wrong deletions, cross-user leaks, the four end-to-end behaviours, forget turns over 300 ms.
- Cost per N8 with the usage assumption and the two sensitivity lines.
- Choose the cheapest model that passes N7.
- Report measured cost next to missed memories and wrong updates; count a cost saving (N11) only if that run still passes N7 (Mayank, 8 Dec).
- Evaluate Gemini 3.5 Flash-Lite against the quality (N7) and cost (N8) targets, and state clearly that the model comparison is incomplete because Gemma 4 was unavailable (N13).

Verify
- One command prints the report for both models; failures stay visible.

### S5 README and hand-in (20 min)
Tasks
- README: how to run; each conflicting ask and its trade-off; cost and latency; what was left out; eval results with failures.
- Copy session `.jsonl` files and the planning-thread exports to `sessions/`; redact keys only.

Verify
- Fresh clone runs from the README; no keys in the repo; history not squashed.

## Still open (not a decision)
- How to export these planning threads for `sessions/`: settle before S5.
