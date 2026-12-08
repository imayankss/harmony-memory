# Mine research papers for memory edge cases

Thread id: `cmsg_015KaHFKfQ89ftaUi1PHMVM9FAGrHjgBL6VvryHrfoY4SM`. 18 messages, oldest first. Message bodies are verbatim; API keys are replaced with [REDACTED API KEY].

## 2026-12-08T19:32:20Z · Lakshay · `cmsg_015KaHFKfQ89ftaUi1PHMVM9FAGrHjgBL6VvryHrfoY4SM`

These are a few of the research papers which I found. Can you please go through them and find more edge cases or get a better understanding of those research papers.?

1. LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory
2. Evaluating Very Long-Term Conversational Memory of LLM Agents (LoCoMo)
3. LoCoMo-Plus: Beyond-Factual Cognitive Memory Evaluation Framework for LLM Agents
4. ConfAIde: Can Large Language Models Reason about Privacy in Context?
5. PrefEval
6. MINJA: Memory Injection Attacks
7. Synchronized Backflow Unlearning
8. The Algorithmic Self-Portrait
9. Interaction Context Increases Sycophanc

use another thread for this.

## 2026-12-08T19:32:27Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9P6uABi3iR6TdvM2t8SgavA`

Reading the earlier edge-case doc first, then going through the nine papers one by one.

## 2026-12-08T19:32:44Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM91Gd7Be4iehLZVruQgqvCCD`

{"kind":"status","text":"Research memory edge cases from 9 papers\n\n✱ Read the prior 37 edge cases and project policy\n○ Read and summarize the 9 papers\n○ Draft new edge cases with priority and approval flags\n○ Write the doc and report back"}

## 2026-12-08T19:32:48Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM99nY3yZLv6TdRAUBxm7XS3W`

Outline is up in [Memory edge cases from 9 research papers](https://claude.ai/artifact/5UeBTah76yV8x9bKSyDmxo). I'm reading the earlier 37 cases now so I don't repeat them, then the papers.

## 2026-12-08T19:36:55Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9SmtzRiykDUrHUAfcQNvsin`

{"kind":"status","text":"Research memory edge cases from 9 papers\n\n✓ Read the prior 37 edge cases and project policy\n✓ Read and summarize the 9 papers\n✱ Draft new edge cases with priority and approval flags\n○ Write the doc and report back"}

## 2026-12-08T19:38:47Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9TNhEFheaj2YuUkVBfuPcov`

{"kind":"status","text":"Research memory edge cases from 9 papers\n\n✓ Read the prior 37 edge cases and project policy\n✓ Read and summarize the 9 papers\n✓ Draft new edge cases with priority and approval flags\n✓ Write the doc and report back"}

## 2026-12-08T19:38:54Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9CeVDT62X7rcs83QTnTfhTT`

I found 16 more edge cases in the 9 papers, none repeating the earlier 37. 7 are priority 1. They're in [Memory edge cases from 9 research papers](https://claude.ai/artifact/5UeBTah76yV8x9bKSyDmxo), along with a short summary of each paper and what it means for the build.

Three findings matter most:
- **"Forget" can leak through copies of the data.** A deleted memory can still sit in the response cache, the logs, or a chat left open on another device, which can save it again when that chat ends (X4, X5).
- **Relevant isn't always appropriate.** A stored surprise party can end up in a message drafted to the person it's for (X6).
- **Memory makes the model agree more.** Adding memory profiles raised agreement with users who were in the wrong by up to 45% (X15). That supports only adding memory when it changes the answer.

8 cases need Mayank's approval because they change the policy or the architecture: X1, X2, X4 to X9. Each has a recommendation, the reason and the trade-off. X14 also needs approval if he wants it fixed, but I recommend recording it as a known limitation. X17 is an optional improvement for him to review. This was research only, so no code changed.

One limit: arXiv blocked some of my requests to read pages, so I read LoCoMo through a mirror. Its tables were partly garbled, so I used only the figures I could read clearly.

## 2026-12-08T19:52:09Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9TWP1v79ZuFXeqcQkzdqmeE`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"Mayank's follow-up is attached. Critically review X1 to X17 and rewrite any weak expected behaviors in the doc. Mark which ones changed and why. Changed behaviors that touch policy or architecture still need their approval.","relay_message_ids":["cmsg_015KaHFKfQ89ftaUi1PHMVM9BEYZcweGkCrbQEqbWHG7qA"]}

## 2026-12-08T19:53:07Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM955vRTtewuFPZe3AyQKAjHV`

{"kind":"status","text":"Critically review X1 to X17\n\n✱ Check each expected behavior for gaps, over-blocking and testability\n○ Rewrite weak ones in the doc and mark what changed and why\n○ Update the approval list and report back"}

## 2026-12-08T19:53:43Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM92GNms5o2x2VSURBbmqCzms`

{"kind":"status","text":"Critically review X1 to X17\n\n✓ Check each expected behavior for gaps, over-blocking and testability\n✱ Rewrite weak ones in the doc and mark what changed and why\n○ Update the approval list and report back"}

## 2026-12-08T19:54:41Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM911d8GLBL9hJXnrv8mz26X5`

{"kind":"status","text":"Critically review X1 to X17\n\n✓ Check each expected behavior for gaps, over-blocking and testability\n✓ Rewrite weak ones in the doc and mark what changed and why\n✓ Update the approval list and report back"}

## 2026-12-08T19:54:45Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9Mh8kDorGfBdXhkVj2cWsM1`

I rewrote 15 of the 17 and added one new case, X18. Only X10 and X16 stayed as they were. A new Review column in [Memory edge cases from 9 research papers](https://claude.ai/artifact/5UeBTah76yV8x9bKSyDmxo) says what changed in each and why.

The weak spots fell into four groups:
- **Blocked useful facts.** X1 dropped the shop address and the area, X3's slang list would have blocked the bakery's "sugar-free range", and X7 blocked normal brand preferences. All three are narrower now.
- **Couldn't be tested.** X5 is now a check that searches every file the app writes and must find no trace of the deleted text. That check also showed that saved chat transcripts would have kept forgotten text. X13 and X15 now have clear pass/fail rules.
- **Rejected correct memories.** X8's single-quote check would have refused resolved dates and names from earlier turns. It now allows up to three quotes.
- **Wrong outcome.** X4 let a passing mention re-save something just deleted. X6 now keeps the surprise from Rohan but still uses it to help the user. X17 is now a "new" badge in the memory list instead of a line in chat.

The new case, X18, is about goals with no end date. They never expire today, so a job search that ended months ago would still be used. I recommend deleting them after 90 days if the user hasn't brought them up again.

9 cases now need Mayank's approval: X1, X2, X4 to X9, and X18. X14 needs it only if he wants it fixed.

## 2026-12-08T20:01:39Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9HbwBfmT6gJGwNHQRBxLHf5`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"Mayank deferred X18 (attached). Mark it deferred in the doc. The other approval items (X1, X2, X4 to X9) are still undecided.","relay_message_ids":["cmsg_015KaHFKfQ89ftaUi1PHMVM9ThL7ePw5h4rHB4K5XX7sfP"]}

## 2026-12-08T20:01:53Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9PTb8Wfs2hYwmLiAbtqEigj`

X18 is now marked as deferred by Mayank in [Memory edge cases from 9 research papers](https://claude.ai/artifact/5UeBTah76yV8x9bKSyDmxo). The 90-day proposal is still in the doc for later. X1, X2 and X4 to X9 still need his decision. X14 needs one only if he wants it fixed.

## 2026-12-08T20:12:02Z · Lakshay · `cmsg_015KaHFKfQ89ftaUi1PHMVM9CN18kyMgYRqd38eQkvZHLN`

Approved all.

## 2026-12-08T20:12:10Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9BrMG25tUttxJAzJj6Zc6ff`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"I've passed Mayank's approval to the build thread, which will implement and test these cases."}

## 2026-12-08T20:12:18Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9FP8sqdMzvwq9GCj2sPci9p`

I've recorded the approval in [Memory edge cases from 9 research papers](https://claude.ai/artifact/5UeBTah76yV8x9bKSyDmxo). I read "all" as every open recommendation, so it covers:
- X1, X2 and X4 to X9 as written
- X14, kept as a known limitation with one test to measure it rather than fixed
- X17, a "new" badge in the memory list

X18 stays deferred. The build thread already has the approval and will implement and test these cases. That finishes the research here, so I'm closing this thread.

## 2026-12-08T20:12:19Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM91bRC9QVvDnnyfJLf3zNGtS`

{"kind":"activity","tool":"set_thread_resolved","text":"Resolved this thread","resolved":true}
