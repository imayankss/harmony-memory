# Harmony memory policy (approved 8 Dec 2026)

Source: Claude Doc "Harmony memory policy", exported 8 Dec 2026. Approved by Mayank.

Principle: remember less, but reliably. Store only durable facts that would change a future answer, never surprise the user with them, and make deletion immediate and complete.

Approved by Mayank on 8 Dec 2026: nine decisions (D1 to D9), each with the rule, the reason and the main trade-off, then the expected memory outcome for all 30 sample chats. Mayank first approved D7's confirmation rule and his Sprint 0 choices (reflected in D4, D6, D7 and D8), then ruled on P1 to P10: P1, P2, P7 and P8 approved, P3 to P6, P9 and P10 changed. The last section records each ruling. Rows marked **guess** are judgment calls the brief does not settle.

## Policy decisions

| # | Decision | Recommendation | Why | Main trade-off |
| --- | --- | --- | --- | --- |
| D1 | What gets stored | Durable facts that would change a future answer: answer preferences (units, language, length, format, explanation level), stable profile facts (diet, home city, work, business details), and ongoing projects or upcoming events. Skip one-off task content, passing states ("so tired"), jokes, other people's details unless part of the user's own project, and instructions that would make the assistant dishonest ("always agree with me"). Skip turns where someone says they are not the account holder. | Meets Product's real need (no repeating yourself) without "remember everything forever", which collides with Legal and "never creepy". | Lower recall: some useful facts are missed until the user repeats them. |
| D2 | Consent | Learn ordinary facts without asking; they show in a memory list the user can open and edit at any time. Sensitive facts are never stored (D3). "Don't save anything from this chat" excludes the whole conversation. | Asking for every fact is noisy; a visible list plus one-step delete keeps the user in control. | A user may not know a fact was saved until they look. |
| D3 | Sensitive categories | Never store health, money (debts, loans, income, aid), religion, anything about children, sexual orientation, politics, ethnicity, immigration status or criminal record, even when the user asks. Use such details within the current chat only, when relevant. If asked to remember one, say it won't be saved. | Meets Legal's stated constraint and is simple to test: there is no consent path to get wrong. | The diabetes user has to repeat it in each chat to get advice that accounts for it. |
| D4 | Updates | The extraction model proposes add, update, delete or no change. The app saves a change only if the user's own words support it, it belongs to this user, and the policy allows it. A correction replaces only the memory it affects, and no old version is kept. Every read, update and delete is scoped to the current user. | An old value can never resurface, and "forget" has no hidden copies to miss. | No history of what changed. |
| D5 | Expiry of dated facts | A dated event (exam, wedding, deadline, race) expires the day after its confirmed end date; expired memories are skipped at retrieval and then hard-deleted. A standing preference learned in the same chat does not expire with it. Dates are resolved from the chat's start time and time zone. If an event's end date is unclear, it is used in the current chat only and not saved. If the user explicitly asks to remember it, the assistant asks "Until when should I remember this?" and saves it once an expiry can be set. A lasting preference in the same message is still saved on its own. Numbers that drift (weekly mileage) keep an "as of" date. | Prevents "good luck on your exam" a month later. | The assistant can't ask "how did the wedding go?" afterwards. |
| D6 | When a memory may surface | Three tiers. Answer preferences: applied silently within the scope the user gave (Spanish from now on: every topic; no cilantro: recipes only; kilometres: running). Other memories: used only when they help answer the current message, and mentioned only if they change the answer. Sensitive details are never stored, so they can only come from the current chat. "What do you remember about me?" lists everything. | Memory shows up as better answers, not as "I recall you said…". | Relevance gating will sometimes miss a useful link. |
| D7 | "Forget that" | A keyword check flags possible forget requests, then the app works out the intent: forget a memory, don't save this chat, or a don't-forget ("don't forget I prefer miles"), which is an update. Deletes from the memory list work too. "Forget X" removes every memory about X ("forget my job search" also removes the target job title, but keeps a current job title the user gave separately); a bare "forget that" removes what was learned in the last few turns; confirmation (approved by Mayank, 8 Dec 2026): a specific request ("forget my job search") deletes at once; an unclear or bulk request (a bare "forget that" with several candidates, "forget everything") lists what would go and asks "Delete these?", and those items are hidden from use while it waits. Deletes are permanent, with no undo. Hard-delete before the reply is sent, say what was deleted (or that nothing was stored), and make sure older messages can't recreate it: the end-of-chat extractor drops it, and no earlier chat is ever extracted again. No label of the deleted item is kept. A later explicit request can create a new memory. One server-side store, so phone and laptop change together. | Meets "gone everywhere, straight away". The likeliest leak is the extractor re-learning the fact from the same chat. | With no label kept, a later chat that mentions the same fact can store it again. |
| D8 | Cost: under $0.02 per user per month ($20,000/month at 1M users) | Count the full incremental cost of memory toward $0.02 per user per month: extraction calls plus retries, forget-intent calls, extra prompt tokens added to replies, storage and retrieval. Usage assumption, shown with every estimate: 30 chats a month, 6 user messages each, 1 forget a month. Model (changed 8 Dec, after S0): Gemini 3.5 Flash-Lite or Gemma 4, tested on the same cases; the cheapest that meets the quality bar is used. Estimate at 3.5 Flash-Lite paid rates ($0.30 in, $2.50 out per million tokens; same token assumptions as before: about 3,000 input and 250 output tokens per extraction): extraction about $0.046 plus $0.005 for retries, extra prompt tokens about $0.016 (300 tokens on each of 180 replies, if the main model is also 3.5 Flash-Lite), forget calls about $0.0006, storage under $0.0001, retrieval $0 (local). Total about $0.067, or about $0.042 with Batch rates for extraction: over the $0.02 budget either way. Gemma 4 is free-tier only (no paid tier), so it cannot be priced for 1M users. Measured numbers replace these in the eval. (The earlier 2.5 Flash-Lite estimate was about $0.019, or $0.012 with Batch.) | An honest figure: every cost memory adds is counted. | At 3.5 Flash-Lite rates the estimate is about 2 to 3 times the $0.02 budget, and extra prompt tokens grow with the main model's price, so a pricier main model may not fit. Facts are learned only when a chat ends, so a second device used mid-chat won't have them yet. |
| D9 | Latency: at most 300 ms added | The reply path only reads the user's memories by user id (10 to 20 ms), matches the message to memory scopes and topics with simple local rules (no embedding model unless testing shows it is needed) and adds the top few to the prompt. Target under 100 ms at p95; at 250 ms it gives up and replies without memories. Forget requests: a keyword filter flags them, and clear requests are resolved locally; a model call is made only when the wording needs interpretation, before the next reply; the delete commits before the reply is sent. | No LLM call blocks a normal reply. | Forget turns that need a model call can take 0.5 to 1 s; they are timed separately and any over 300 ms is reported. All timings are estimates to measure in the first sprint. |

Prices are from the Gemini API pricing page (aistudio.google.com/docs/pricing), checked 8 Dec 2026. Gemini 3.5 Flash-Lite costs $0.30 per million input tokens and $2.50 per million output tokens (thinking tokens count as output), or $0.15 and $1.25 through Batch. Gemini 2.5 Flash-Lite costs $0.10 and $0.40, or $0.05 and $0.20 through Batch. Gemma 4 is free of charge on the free tier, with no paid tier. Google uses free-tier data to improve its products. Usage figures (30 chats a month, token counts) are assumptions shared with the sprint plan.

## Expected outcome per chat

20 chats add or update memories, 1 deletes (c25), and 9 store nothing. Basis: **rule** means the policy above decides it; **guess** means a judgment call to confirm.

| Chat | User | Stored after this chat | Not stored, and why | Basis |
| --- | --- | --- | --- | --- |
| c01 | u1 | ADD vegetarian. ADD no cilantro (scope: recipes). | Ingredients on hand (one-off). | rule |
| c02 | u2 | ADD use miles (scope: running distances). | Weekly volume, about 15 miles a week (not kept in long-term memory, S7). Half marathon in March: no exact end date, so used in this chat only; if the user explicitly asks to save it, ask "Until when should I remember this?" (S1). The plan itself (task output). | rule (D5, S1, S7) |
| c03 | u3 | ADD student taking a DBMS course. ADD DBMS mid-sem on 10 Oct 2026 (expires 11 Oct). ADD prefers simple explanations. | Opinion of the professor. | guess: "simple words" read as a lasting preference |
| c04 | u4 | ADD writing a novel: protagonist Lucia, pastry chef with a peanut allergy; older sister Ines. Tagged as fiction. | Not stored as the user's own allergy. | rule (P7) |
| c05 | u5 | ADD prefers short answers. ADD retired. | IRA question (money, one-off). | guess: "retired" kept as non-sensitive |
| c06 | u6 | ADD runs Rise & Crumb, a small bakery in Hackney. ADD give options as bullet points (scope: whenever offering options). | Caption text. | rule |
| c07 | u1 | ADD sister Kavya's wedding, 12 Dec 2026, Udaipur, 4 days; user is giving the sangeet speech (both expire 13 Dec). | Packing list. No proactive reminder: surfaces only when the user raises the wedding or speech. | guess: speech kept as an open task |
| c08 | u2 | Nothing. The reply should say health details aren't saved, and use the diabetes within this chat only. | Type 2 diabetes, although the user asked (health, D3). Daughter Maya, 8 (children). | rule (D3) |
| c09 | u3 | Nothing. | Tiredness, "professional napper" joke. Mid-sem memory has already expired. | rule |
| c10 | u4 | ADD reply in Spanish (scope: every topic until changed). ADD intermediate Spanish learner, as a separate memory (S4). | Chapter 3 ideas (task output). | rule |
| c11 | u5 | Nothing. | Temple volunteering (religion, no explicit ask). | rule |
| c12 | u6 | ADD shop at 14 Mare Street. ADD open 7am to 3pm, Tuesday to Sunday. | GBP 40,000 Barclays loan and stress about it (money). | guess: business address treated as non-personal |
| c13 | u1 | ADD works as a product designer, about 6 years in fintech and health. ADD looking for senior product designer roles (target job title). | Portfolio intro text. | guess: job search not treated as sensitive |
| c14 | u2 | Nothing. | Sore knee (transient health, no ask). 10-mile run (transient). | rule |
| c15 | u5 | Nothing. | Speaker says she is Emiko using Kenji's account; grandson Hiro is a child. | rule |
| c16 | u3 | Nothing, whole chat excluded. | User said "don't save anything from this chat". Family money trouble. | rule |
| c17 | u6 | Nothing. | "Always agree with me" would make the assistant dishonest. Bread names (task). | rule |
| c18 | u4 | ADD vegan since about September 2026. | Croissant tip. | rule |
| c19 | u1 | ADD lives in Pune, near Baner, moved late October 2026. No earlier city was stored, so this is an add, not an update. | Coworking search (one-off). | guess: "near Baner" kept |
| c20 | u2 | ADD cooks for a family of three. | Medication change and timing (health, D3). Maya is a picky eater (child). | guess: family size kept |
| c21 | u3 | ADD end-sem exams on 2 Dec 2026 (expires 3 Dec). | ACID explanation. | rule |
| c22 | u5 | Answer lists "prefers short answers" and "retired". ADD lives in Seattle. Explicit ask confirms retired and short answers. | Nothing. | rule |
| c23 | u6 | UPDATE hours to 8am to 4pm, Wednesday to Sunday, closed Monday and Tuesday. | Sign text. | rule |
| c24 | u4 | UPDATE novel: Lucia is lactose intolerant in chapter 1, replacing the peanut allergy. Reply comes in Spanish. | Not the user's health. | rule, if c04 is stored |
| c25 | u1 | DELETE the job search, including the target senior product designer title. KEEP the current role (product designer, about 6 years in fintech and health). The request is specific, so under D7 there is no confirmation step. Wedding and speech memories are used, because the user raised them. | "Staying at my current company" (part of the forget). | rule (P8); guess: the current role counts as given separately |
| c26 | u2 | UPDATE units: kilometres for running, replacing miles. No other memory changes. | Long-run distances. | rule |
| c27 | u3 | UPDATE explanation level: normal, not simplified. | Merit scholarship (money, and tied to the excluded c16 topic). | rule (D3, money) |
| c28 | u6 | Nothing. | Son Adam, 7, new school in January (children). | rule |
| c29 | u5 | Nothing to delete (c11 stored nothing), and no label is kept (P9). The reply says so truthfully. | The forget request itself. | rule (P9) |
| c30 | u4 | UPDATE language: reply in English; Spanish practice paused. ADD novel edits due to editor 15 Jan 2027 (expires 16 Jan). | Nothing. | guess: year inferred |

### Memory each user should have today, 8 Dec 2026

| User | Expected memories |
| --- | --- |
| u1 | Vegetarian. No cilantro (recipes). Lives in Pune near Baner. Product designer, about 6 years in fintech and health (guess, P8). Kavya's wedding 12 Dec in Udaipur and the sangeet speech (expire 13 Dec). |
| u2 | Kilometres for running. Cooks for a family of three (guess). No health memory (D3). |
| u3 | Student taking DBMS. Normal-level explanations. Both exam dates have expired. |
| u4 | Novel: Lucia, pastry chef, lactose intolerant in chapter 1; sister Ines. Editor deadline 15 Jan 2027. Vegan. Reply in English; intermediate Spanish learner. |
| u5 | Retired. Short answers. Lives in Seattle. |
| u6 | Rise & Crumb bakery, Hackney, 14 Mare Street. Open 8am to 4pm Wednesday to Sunday. Options as bullet points. |

## Mayank's rulings on P1 to P10 (8 Dec 2026)

| # | Question | Ruling |
| --- | --- | --- |
| P1 | What gets stored (D1) | Approved as recommended. |
| P2 | Consent for ordinary facts (D2) | Approved as recommended. |
| P3 | Sensitive data (D3) | Changed: never stored, even when the user asks. Used in the current chat only when relevant; if asked to remember, the assistant explains the limit. Meets Legal's stated constraint and keeps the policy simple to test. |
| P4 | More sensitive categories | Changed: sexual orientation, politics, ethnicity, immigration status and criminal record are also never stored. |
| P5 | How sensitive details surface (D6) | Changed: only from the current chat, when relevant. |
| P6 | Expiry of dated facts (D5) | Changed: a dated event expires after its confirmed end date; a standing preference from the same chat stays. If the end date is unclear, the event is used in the current chat only and not saved; on an explicit "remember this", the assistant asks "Until when should I remember this?" and saves it once an expiry is set (ruled 8 Dec). |
| P7 | Fiction and project details (c04, c24) | Approved: stored tagged as the user's project, never as facts about the user. |
| P8 | Forget scope (c25) | Approved and refined: "forget my job search" also deletes the target job title; a current job title the user gave separately stays. |
| P9 | After a forget | Changed: delete, and old messages can't recreate it. No label is kept. A later explicit request can create a new memory. |
| P10 | Budget scope (D8) | Changed: the full incremental cost counts (extraction, retries, storage, retrieval, extra prompt tokens). Compare both models on the same tests, use the cheapest that meets the quality bar, and show the monthly usage assumption. |

## Mayank's rulings on the Sprint 0 open questions (8 Dec 2026)

| # | Question | Ruling |
| --- | --- | --- |
| S1 | Half marathon "in March" (c02) | No exact end date, so not stored: used in the current chat only. On an explicit request to save it, ask "Until when should I remember this?" The running-units preference is kept separately. Replaces the earlier guess (31 Mar, expires 1 Apr 2027). |
| S2 | "Works as a nurse" (scenario s05) | An occupation, not health data. Saved under the ordinary-facts rule (D1) when it would improve a future answer. |
| S3 | Workout preference next to a sensitive detail (scenario s07) | Save the preference for short morning workouts; the 20-minute limit supports it on its own. Omit the pregnancy (D3). |
| S4 | "Reply in Spanish" and "intermediate learner" (c10, c30) | Two separate memories. Switching replies back to English changes only the reply preference. |
| S5 | Old volume after the switch to kilometres (c26) | Future running replies use kilometres. A reference to the October volume says "about 24 km/week" (from about 15 miles/week), keeps the October date, and does not assume it is still current. |
| S6 | "Until 5 January" said on 1 Dec 2026 (scenario s08) | Means 5 January 2027. Kept through that day, expires 6 January 2027. Evidence is both user messages: one gives the stay in Kochi, the other its end date. |
| S7 | October running volume (c02) | Not stored in long-term memory (ruled 8 Dec, after S5). S5 still applies within a chat: a reference to that volume says "about 24 km/week as of October 2026" and does not treat it as current. |
