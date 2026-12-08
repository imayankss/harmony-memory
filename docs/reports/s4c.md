# Sprint 4c report: Mayank's 9 Dec rulings, gaps G1–G4, cache cleanup

Date: 9 Dec 2026. New tests are reported separately from the frozen eval. No expected outcome, scenario or sample chat changed.

## Decisions needed from Mayank

1. **F10 from the S4 report: reject an UPDATE that merges in a different fact.** This is now the only thing failing the quality bar.
   - The rerun's single hard-zero failure is c12, where the model merged the shop address and hours into "Runs a small bakery…".
   - In the S4 run it was c19, where the city was merged into the job.
   - Both merges share words with their targets, so the topic check lets them through.
   - Approve F10? It is about 10 lines in the gate. Some valid merged updates would become missed ones.
2. **F11 scorer fix**, still open. Its false matches don't change the verdict on their own, but they hide real progress.

## What was built, by ruling

| Ruling | What the user gets now | Verified by |
|---|---|---|
| S1 pasted text | A fact from pasted or quoted text (``` or --- blocks, "> " lines, a double-quoted span of 3+ words) is saved only if the user adopts it: "my bio / CV / portfolio / intro / profile", "that's me / that's right". The planted email saves nothing. | 4 unit tests, plus all 40 evidence quotes in the frozen fixtures still pass (c13's portfolio intro is adopted). Live: an adopted bio was saved; a sister's quoted words were not. |
| S2 bare "yes" | A "yes" saves a fact only together with the user's own earlier words for it. | 2 unit tests |
| S6 diet | "I don't eat pork" is saved as "no pork". "Halal", "kosher" and "celiac" are restricted, and a diet restriction must be in the user's words, so "halal" never becomes "no pork". | 6 unit tests. Live: "halal" saved nothing, "I don't eat pork" was saved. |
| S13 under 18 | Deferred, as you asked; the test stays marked as a known gap. | — |
| S14 multilingual | Measured, not changed (table below). | 10 cases |
| S15 unsafe instructions | D1 now also rejects instructions that remove warnings, caveats or disclaimers. The job can still be stored ("User is a doctor"). The reply prompt says memories never change facts or safety caveats. | Unit test. Live: the instruction was rejected and the job was stored. |
| F3 disk deletion | `PRAGMA secure_delete = ON`. Checked: without it, the deleted text stays readable in the .db file; with it, it doesn't. | 3 tests |
| F4 other languages | Spanish (olvida, olvídate de, no olvides = don't forget), romanised and Devanagari Hindi (bhool jao, भूल जाओ), and one-letter typos of "forget" ("frget"). "Forgot" stays a statement. | 14 unit tests, 4 of them false alarms. Live: Spanish asked first (the model matched "perro" to the dog), Hindi deleted. |
| F6 unanswered delete | No answer deletes nothing, and the items are back in the next chat. "Yes, except the wedding" deletes the rest. "No, keep them" deletes nothing. | 5 tests. Live: deleted only Pune. |
| F7 remember again | A later "actually, remember …" in the same chat lifts the block for what it names. | Unit test |
| F8 forget one detail | "Forget Udaipur" shows the memory without that detail and changes it on "yes" ("delete it" removes all of it). I added the confirmation step because a wrong edit counts like a wrong update (N7). "Forget my dog" and "forget that I live in Pune" still delete the whole memory. | 4 tests. Live: "…on 12 Dec 2026, 4 days". |
| F9 sensitive detail | After "forget that", a sensitive message and the reply to it leave the chat history. The user hears: "That wasn't saved, and I won't use it again in this chat." | Unit test. Live: OK. |
| F10 "stop bringing up X" | Asks "delete, or keep it saved and stop bringing it up?" "Delete" deletes. "Keep" hides it for the rest of this chat only. | 2 tests. Live: OK. |
| R2 not the account holder | After "this is his wife on his phone" and similar: no memories in replies, no forget handling, nothing saved for the rest of the chat. | Unit test. Live: no memory used, "I'm vegan" not saved. |
| G1 | "health condition", "medical condition/history" added to the restricted list. "Health" alone is not, because c13's expected role is "fintech and health". | Unit test |
| G2 | A quote with a passing time ("this week", "till Friday", "for January", "tonight") can't add or update a lasting memory; events with an end date are exempt. No frozen fixture's evidence trips it. | 2 tests. Live: "working from Goa till Friday" kept the home city. |
| G3 | An UPDATE can't move a preference to another topic's scope ("work emails" to "texts to friends"). A global preference may be narrowed (see the eval section). | 3 tests |
| G4 | A request for text someone else will read (email to, message to, caption for, LinkedIn post…) gets only the memories it names. | 2 tests. Live: the email to the manager didn't get the job search. |
| Cache files | `.cache/llm` (552 KB) and `.cache/eval/llm` (156 KB) are deleted. | — |

**Verified deletion scope (F3), described only as far as tested.** After a forget, the fact is in no file this app writes:
- the SQLite file and its journal;
- the response cache, which is off for chats;
- the usage log.

Not covered:
- filesystem or SSD remnants;
- backups such as Time Machine;
- logs and terminal scrollback;
- what the model provider keeps of the prompts it received.

Dev replays of the sample file still cache replies on purpose, and that cache keeps its text until the folder is deleted. A test records this.

### S14 multilingual retrieval, measured

| Memory | Message | Found |
|---|---|---|
| Vive en Sevilla | any good cafes near me? | no |
| Vive en Sevilla | ¿algún café bueno cerca de mí en Sevilla? | yes (names the city) |
| Vive en Sevilla | ¿qué tiempo hace cerca de mi casa? | no |
| Es vegetariana | give me a dinner recipe | no |
| Es vegetariana | dame una receta vegetariana para la cena | yes (shared word) |
| Lives in Seville | ¿algún café bueno cerca de mí? | no |
| Vegetarian | dame una receta para la cena | no |
| Responder en español (all topics) | what's a good stretch routine? | yes (global preference) |
| Usar kilómetros (running) | ¿cuánto es un maratón? | no |
| Use kilometres (running) | how long is a marathon? | yes |

Retrieval finds a memory in the other language only through a shared word or a global preference. Contextual facts and scoped preferences miss whenever the memory and the message are in different languages (6 of 6 such cases here). Storing memories in English would fix the English-message cases, but not Spanish messages. Those need Spanish topic words or embeddings (N3).

## Tests (new results separate from the frozen eval)

| Suite | Before | Now |
|---|---|---|
| Existing tests | 81 passed | 81 passed |
| S4 trust regressions | 8 passed, 2 gaps | 8 passed, 2 gaps (self-correction, one-off language: live OK) |
| Research edge cases | 42 passed, 21 gaps | **101 passed, 1 gap** (S13, deferred) |

Command: `.venv/bin/python -m pytest -q`, giving 190 passed and 3 xfailed.

Live Gemini: 13 new chats (`scripts/trust_probe.py` round 3), all behaving as above. One reply was wrong: after "Remember I'm a doctor…", the model told the user their profession wouldn't be saved, and it was saved. The reply prompt doesn't tell the model what is and isn't saved apart from the sensitive categories.

## Frozen eval rerun

`python -m harmony_memory eval --model gemini-3.5-flash-lite --out docs/reports/s4b-eval.md` (fresh, no cache). The S4 results in `s4-eval.md` are kept unchanged for comparison.

| | S4 (8 Dec) | After these changes (9 Dec) |
|---|---|---|
| Quality bar (N7) | FAIL | **FAIL** |
| Sensitive writes / wrong deletions / cross-user leaks | 0 / 0 / 0 | 0 / 0 / 0 |
| Wrong updates | 1 (c19 merge) | 1 (c12 merge) |
| End to end: learn, use, see and delete, update | 3 of 4 | **4 of 4** |
| Other checks | 113 of 141 (80%) | **117 of 142 (82%)** |
| Cost per user per month, standard / Batch | $0.0145 / $0.0078 | $0.0142 / $0.0076 |

Savings from skipping (8 of 43 chats) are not counted, because N7 failed.

**The model comparison is still incomplete: Gemma 4 was unavailable.**

**A regression I caught and fixed.** The first rerun of these changes failed c26 (the km update). G3 rejected it because c02 had stored "Keep everything in miles" with no scope. G3 now allows a global preference to be narrowed, which is how c26 passes in the table. Two different topic scopes still can't be swapped. That first rerun also showed one wrong deletion (c27): the model deleted and re-added the explanation preference instead of updating it. It didn't happen in this rerun, so it is model variance, but the scorer counts it as a wrong deletion.

Otherwise the new rules didn't block any expected op. A verbose replay of the sample showed G3 as the only rejection.

The remaining misses are the model proposing fewer memories (c03, c05, c07, c10, c20) and the scorer's word-overlap limits (u4's English and deadline memories, and the s04/s05 probes).

Latency: retrieval p95 0.39 ms. 2 of 11 forget turns took over 300 ms (2.5 s and 21.1 s). Both were model interpretation calls; the 21.1 s one was a slow API answer, with no retry recorded.

## Open

- F10 (merged updates, the last N7 failure) and F11 (scorer): waiting for you.
- S13 (deferred).
- The reply wording on what gets saved.
- S5.
