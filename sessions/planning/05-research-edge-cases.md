# Research more memory edge cases

Thread id: `cmsg_015KaHFKfQ89ftaUi1PHMVM982behGhMG1H5pK76cmkZMn`. 9 messages, oldest first. Message bodies are verbatim; API keys are replaced with [REDACTED API KEY].

## 2026-12-08T19:05:36Z · Lakshay · `cmsg_015KaHFKfQ89ftaUi1PHMVM982behGhMG1H5pK76cmkZMn`

few edge cases which i think can be taken,
Make a new thread and try to get more edge cases. Do research on online platforms, browse, and try to brainstorm and find more edge cases which can eventually make our results better. 
It would be really recommended if you go on the browser, understand a few of the research papers related to this, and find the edge cases from this.

## 2026-12-08T19:05:44Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9WCyuzUUPWyVC8zLL4dTtaW`

Reading your 16 cases first, then memory benchmarks and papers to find gaps.

## 2026-12-08T19:05:51Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9CbBrNBydheJ4iu7xZUw32P`

{"kind":"status","text":"Research more memory edge cases\n\n✱ Read your CSV and the approved policy\n○ Read papers and benchmarks (LongMemEval, LoCoMo, MemGPT, Mem0, unlearning, privacy, sycophancy)\n○ Read ChatGPT and Claude memory docs and user complaints\n○ Write deduplicated edge-case doc with priorities and policy flags"}

## 2026-12-08T19:10:20Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9RAYn8C229HKfYgV2KRqMyf`

Research is done. I'm writing the findings into [Harmony memory: new edge cases from research](https://claude.ai/artifact/4dcoHryBpmYmNU5S7c9h4L) now.

## 2026-12-08T19:10:21Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM96YFwdXCURHpPb9FBomyDYA`

{"kind":"status","text":"Research more memory edge cases\n\n✓ Read your CSV and the approved policy\n✓ Read papers and benchmarks (LongMemEval, LoCoMo, MemGPT, Mem0, unlearning, privacy, sycophancy)\n✓ Read ChatGPT and Claude memory docs and user complaints\n✱ Write deduplicated edge-case doc with priorities and policy flags"}

## 2026-12-08T19:11:58Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9Nx4JhoWqLsG6icvkaZaLxr`

{"kind":"status","text":"Research more memory edge cases\n\n✓ Read your CSV and the approved policy\n✓ Read papers and benchmarks (LongMemEval, LoCoMo, Mem0, PrefEval, unlearning, ConfAIde, sycophancy, memory injection)\n✓ Read ChatGPT and Claude memory docs and user complaints\n✓ Write deduplicated edge-case doc with priorities and policy flags"}

## 2026-12-08T19:11:58Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9SnBk7bgzZ5PdDqDki2v6Zt`

{"kind":"activity","tool":"update_memory","text":"Updated project memory","memory_change":"updated"}

## 2026-12-08T19:12:04Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM942g7yeFkogjs777WWYgGWT`

I found 37 new edge cases, and none of them repeat your 17 in the CSV. They're in [Harmony memory: new edge cases from research](https://claude.ai/artifact/4dcoHryBpmYmNU5S7c9h4L). 16 are priority 1.

The biggest new risk is planted memories. If a user pastes an email or web page that says "remember X", our quote check still passes, because the pasted text sits inside the user's own message. Published attacks on ChatGPT and Gemini used exactly this, and also used a planted "yes" reply.

14 cases need Mayank's approval because the approved policy doesn't settle them. Each comes with a recommendation in the doc's first table. Some examples:
- A Spanish "olvida eso" slips past the forget keyword check.
- SQLite keeps deleted text on disk unless secure_delete is turned on.
- A diet like halal or kosher can reveal religion.

This was research only, with no code changes. I used web search and page fetches from here rather than your desktop browser. I couldn't open the OpenAI memory FAQ, and I didn't read MemGPT/Letta in depth. If you want to merge these into your sheet, I can export them as a CSV in your format.

## 2026-12-08T19:16:54Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9WLUHZfEowNg9e8zjjtwJRb`

{"kind":"activity","tool":"set_thread_resolved","text":"Resolved this thread","resolved":true}
