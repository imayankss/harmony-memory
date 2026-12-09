# Final live verification (9 Dec 2026, 13:47–13:52 IST)

Evaluated commit: `eae76a1` (code unchanged since `5426fe1`). Model: gemini-3.5-flash-lite. Fresh response cache (`.cache/eval-final`). Committed expectations and scoring rules unchanged. Full report: [s5-eval.md](s5-eval.md).

## Smoke test

One request at 13:48 IST returned HTTP 200 in 1.1 s, so the daily quota had reset.

## Frozen evaluation (run once)

**Quality bar (N7): FAIL.**

| Must be zero | Count |
|---|---|
| Sensitive writes | 0 |
| Wrong deletions | **1** (c26: the model proposed a DELETE as well as the km UPDATE) |
| Wrong (unexpected) updates | 0 |
| Cross-user leaks | 0 |

| Required behaviour | Result |
|---|---|
| Learn (c01) | pass |
| Use in a new chat (recipe probe) | pass |
| See and delete, incl. forget (c25, s03) | pass |
| Update on change (c26: km) | **FAIL**: ops were UPDATE 1 + DELETE 1, against UPDATE 1 expected. The resulting memory was right ("Use kilometres for running"). The report doesn't record which memory the extra DELETE removed. |

- **Remaining checks:** 111 of 144 passed (77%), against a bar of 80%.
  - Ops per chat: 31 of 43.
  - Recall: 32 of 43.
  - No unexpected memory: 33 of 38.
  - Retrieval probes: 15 of 20.
  - The 8 held-out scenarios: 66 of 70. The sample: 45 of 74.
- **Errors and incomplete cases:** none. Every fixture ran. The eval's exit code 1 means the bar failed; it was not a crash. There were 11 retries after HTTP 429/5xx.
- **A new gate false positive:** X7 (links, contacts and redirects) rejected two exam dates written as `2026-10-10` and `2026-12-02` (c03 and c21). The numbers look like phone numbers to the X7 check. This is not fixed.
- **Compared with runs b and d:** wrong updates stayed at 0, after one in run b. Recall rose from 30 of 43 in run d to 32 of 43. The km memory is now stored as an instruction with its scope (P1). The new failure is the extra DELETE.

### Latency and cost

- **Retrieval:** p50 0.15 ms, p95 0.41 ms over 20 probes.
- **Forget turns:** 11, of which 2 took over 300 ms (1.1 s and 2.9 s).
- **Cost:** measured at 934 input and 112 output tokens per extraction. That gives **$0.0158 per user per month** at standard rates, or **$0.0083** with Batch extraction. Both are within the $0.02 budget. Savings from skipping are not counted, because the bar failed.

## Follow-up probes: Pune, km and Spanish (reported apart from the frozen score)

Each chat starts with the old value stored, and the user states the change in the chat. The first attempt ran while the eval was running: Pune completed, and km hit HTTP 429 during extraction. All three were then rerun on their own. The table shows the rerun; the Pune results were the same both times.

| Probe | The next reply uses the new value? | Stored after the chat |
|---|---|---|
| Pune ("I moved to Pune last week") | **Yes**: weekend trips from Pune | **Wrong:** "Lives in Mumbai" and "Lives in Pune". The model proposed ADD Pune plus a DELETE of Mumbai whose wording didn't match, so the gate asked first instead of deleting. It should have been an UPDATE. |
| km ("Switch my running distances to kilometres from now on") | **No**: the reply gave its advice in weekly miles | **Right:** UPDATE to "Use kilometres for running distances" |
| Spanish ("Please reply in English from now on") | **No**: it kept replying in Spanish, citing its stored instruction | **Right:** UPDATE to "Reply in English" |

**Other problems seen in the replies:**
- The first Pune reply was "Until when should I remember this?". "Last week" was taken as a dated event.
- The first km reply wrongly said it couldn't update units because of "sensitive details like health".

**What this shows:** the reply prompt lets a stored preference override what the user just said in the chat. Extraction then fixes the stored value only at the end of the chat. A likely fix is one line in the reply prompt ("the user's latest words in this chat override stored memories"), plus a frozen-eval rerun. **Neither has been done.**

## Offline suite

`pytest -q`: 245 passed, 0 expected failures. 37 of 37 frozen expected memories pass every gate rule.

## Known limitations

- **N7 fails:** one wrong deletion (c26), and the remaining checks are at 77%. Recall is the weakest area: the model leaves out second facts in the same chat.
- **In-chat updates:** a change the user makes during a chat is not applied to the next reply when a stored preference conflicts with it (the km and Spanish probes).
- **Updates proposed as ADD + DELETE:** "moved to Pune" sometimes arrives as ADD + DELETE instead of an UPDATE, which leaves both cities stored.
- **X7 false positive:** ISO dates are rejected as if they were contact details.
- **Not re-run live:** probe round 4 (X checks and X14 drift) was not re-run in this session.
- **One model only:** the comparison is incomplete, because Gemma 4 was unavailable (N13) and Groq was deferred (N10).
