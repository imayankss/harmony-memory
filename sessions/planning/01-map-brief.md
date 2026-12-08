# Map the Harmony memory take-home brief

Thread id: `cmsg_015KaHFKfQ89ftaUi1PHMVM9UHFetNJsQBu4Gi5Jvuobiq`. 15 messages, oldest first. Message bodies are verbatim; API keys are replaced with [REDACTED API KEY].

## 2026-12-08T15:55:40Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9UHFetNJsQBu4Gi5Jvuobiq`

Map the Harmony memory take-home brief

## 2026-12-08T15:55:43Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9U1AnwZCyKbfaUs2mhutm42`

{"kind":"status","text":"Mapping the take-home brief\n\n✱ Read the brief PDF\n○ Look through the conversation data\n○ Summarize requirements and recommend first steps"}

## 2026-12-08T15:56:02Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM92XWp3MTrcK2G75kJ4Q6qQP`

{"kind":"activity","tool":"update_memory","text":"Updated project memory","memory_change":"updated"}

## 2026-12-08T15:56:02Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9ELUZjGfMBseS4uaVZnyHeh`

{"kind":"status","text":"Mapping the take-home brief\n\n✓ Read the brief PDF\n✓ Look through the conversation data\n✓ Summarize requirements and recommend first steps"}

## 2026-12-08T15:56:07Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9KwdH9r7r3kvnafySzqTq8W`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"The person just set project instructions: plans and every architectural decision need their approval before implementing; work goes in sprints with features, tasks and acceptance criteria, tested and reviewed at sprint end; bring new scope to them first; keep full coding-agent session transcripts, minus API keys and passwords. Keep this to reading for now and frame your recommendations as a proposed plan for their review."}

## 2026-12-08T15:56:15Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM94JMfyJdCzb3im9QKcuAAy1`

I've read both files. Here's the brief mapped out, with what I'd tackle first.

**What it requires.** You build a memory layer that does four things. It learns what to remember from conversations. It uses relevant memories when the same user starts a new chat. It lets the user see and delete memories, including by saying "forget that". And it updates a memory when something changes ("I moved to Pune"). You only need enough interface to show it working.

**How it's judged.** There's no rubric. They say they'll run it on conversations you haven't seen, that they want to see how you prioritise under a tight deadline, and that they won't answer scope questions. The brief also lists stakeholder asks that are meant to conflict: "remember everything forever" vs Legal's "no health, money, religion or children", a user who *wants* their diabetes remembered, "never creepy", forgetting that takes effect everywhere at once, under $0.02 per user per month at 1M users, under 300 ms added per reply, and "ship by tomorrow". So most of the grade is likely to come from the decisions you make between them and how clearly you explain them.

**Rules and deadline.** Plan on 4 to 6 hours of work, never more than 6, and hand it in within 48 hours of receiving it. The brief is dated Dec 4, so please check when you actually got it. Any language, storage or LLM is fine, and you don't need to deploy. You hand in a private Git repo with its full history (no squashing) plus a `sessions/` folder holding every coding-agent session, complete and unedited, with only keys and passwords removed. For Claude Code, that means the .jsonl files under `~/.claude/projects/`. This matters for how we work: the coding they'll grade should probably run as Claude Code on your own machine, so those logs exist and can be exported. Work done here in the project may not produce files in that format.

**The data.** It has 30 short chats from 6 users (u1 to u6) in time order, Oct 2 to Nov 25. Each record has an id, user, timezone-aware timestamp and messages. Nearly every chat is a deliberate test case:
• Updates: moved to Pune, miles to km, new bakery hours, new medication, back to English from Spanish, "stop explaining like I'm 5".
• Forgets: "forget my job search", "forget that I volunteer at the temple", "don't save anything from this chat".
• Sensitive data: diabetes with explicit consent, a £40k loan, a temple, an 8-year-old daughter and a 7-year-old son, a home address.
• Traps: a novel character's peanut allergy that isn't the user's, "I could sleep for 2 days", a spouse using the account, "always agree with me", and dates that expire (an exam, a wedding on Dec 12, an editor deadline).

**What I'd do first:**
1. **Write a one-page memory policy before coding.** Decide what gets stored and with what consent, how sensitive categories are handled (my suggestion: sensitive only when the user explicitly asks, stored with a flag and never brought up unless relevant), how expiry works, and when a memory is allowed to surface. Then turn every chat above into an expected outcome. That file becomes your test suite and the core of the README.
2. **Build a small end-to-end core.** An LLM extracts candidate memories as structured add, update or delete operations. Policy rules filter them. A SQLite store keeps provenance and a "superseded by" link. Retrieval runs on a cheap path that fits the latency and cost limits. "Forget" is a hard delete, plus a CLI to list and delete.
3. **Build an eval harness.** It replays conversations.jsonl and then some held-out chats you write yourself, and checks the results against the expected outcomes. That gives you evidence for "works on unseen conversations".

Want me to draft the policy and the expected outcome for each chat next?

## 2026-12-08T15:56:26Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9MuJkuWVPbFzY3poi8nw6Qe`

Quick note on my last message: the three "do first" items are only a proposal for you to review. I haven't built anything and won't until you approve a plan. If you'd like, I'll turn the proposal into a Sprint 1 plan with features, tasks and acceptance criteria for you to approve. That plan would also include the memory-policy decisions, which you can accept or change one by one.

## 2026-12-08T15:57:43Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM99Hhg9gJGgBcRAJEEWZhYVb`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"The person driving this work is Mayank; their working rules are attached. Hold for now: do not draft a plan until they confirm the problem statement.","relay_message_ids":["cmsg_015KaHFKfQ89ftaUi1PHMVM9A5kLFrX3J9W8KwEqqYXCCA"]}

## 2026-12-08T15:57:52Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9CE1wHdTCK2oF8h9Tw8mS92`

Hi Mayank, got your working rules and I'll follow them.

One question first: the project folder already has `conversations.jsonl` (30 conversations, 6 users) and the brief PDF ("Harmony take-home: memory for an AI assistant", dated Dec 4), and I've read both. Are those the inputs you meant, or will you send different versions? If they're the right ones, say so and I'll send my summary of the objective and any questions that matter. Until then I'm holding and won't plan or build anything.

## 2026-12-08T15:59:28Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9Ratt6We82wA2JtNFXTBsY7`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"Mayank confirmed those two files are the inputs. Go ahead with the objective summary and any focused questions, per their rules.","relay_message_ids":["cmsg_015KaHFKfQ89ftaUi1PHMVM93RLL7Q6g56xywGKwFw63cM"]}

## 2026-12-08T15:59:38Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9TNcmgYPSLjFYYM1TiZam1P`

**Objective, in my words.** We're building a small memory layer for a chat assistant, plus a way to show it working. It needs to:
1. Pull out facts about the user that are worth keeping.
2. Bring back only the relevant ones when that user starts a new chat.
3. Let the user list and delete memories, including saying "forget that" in chat, with the deletion taking effect right away.
4. Replace a memory when a fact changes.

It has to work on conversations the graders hold back, so the logic must generalise instead of being tuned to the 30 samples. The real test is how we settle the conflicting asks (remember everything, store nothing sensitive, a user who wants their diabetes remembered, never creepy, $0.02 per user per month, 300 ms) and how clearly we explain those choices. Rules: 4 to 6 hours of work, any stack, a private repo with full git history, and every coding-agent session included unedited in `sessions/`.

**Three questions that change the plan:**
1. **Where will the coding happen?** The brief wants raw session files (for example Claude Code's `~/.claude/projects/*.jsonl`). I'm assuming implementation runs in Claude Code on your machine and this thread only plans and reviews. Is that right?
2. **When did you receive the brief?** The 48-hour clock starts then, and it decides how many sprints we can fit.
3. **Which LLM and language?** Do you have an API key, and for which provider? Is Python fine? If you have no preference, I'll propose both in the plan.

Choices like the sensitive-data policy, how long memories last, and when a memory may surface are design decisions. I'll bring those to you as proposals in the Sprint 1 plan.

## 2026-12-08T17:42:11Z · Lakshay · `cmsg_015KaHFKfQ89ftaUi1PHMVM9BYd5vTzyyRWvKnoZvZPn1G`

Please close the policy-drafting task as complete. The approved policy and revised expected outcomes are already committed in the local repo. No further drafting is needed.

## 2026-12-08T17:42:15Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM96YK1cZmG1GpWzJ8jVutTgs`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"I resolved the policy-drafting thread (\"Draft the memory policy and expected outcomes\") as complete, per Mayank's message here."}

## 2026-12-08T17:42:24Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9LgrzjZCvicg5U9ZVWcy1HW`

The policy-drafting task is closed as complete. Project memory now records the policy as approved, with the committed copy in your local repo as the source of truth. The draft doc may be out of date. My brief-mapping work is finished too, so I'm closing this thread.

## 2026-12-08T17:42:24Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9PcHosDHXajA6eymjdv7GL8`

{"kind":"activity","tool":"set_thread_resolved","text":"Resolved this thread","resolved":true}
