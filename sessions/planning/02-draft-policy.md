# Draft the memory policy and expected outcomes

Thread id: `cmsg_015KaHFKfQ89ftaUi1PHMVM9SQpMnVWZt9fmhtURFjvfZ4`. 25 messages, oldest first. Message bodies are verbatim; API keys are replaced with [REDACTED API KEY].

## 2026-12-08T15:59:27Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9SQpMnVWZt9fmhtURFjvfZ4`

Draft the memory policy and expected outcomes

## 2026-12-08T15:59:27Z · Lakshay · `cmsg_015KaHFKfQ89ftaUi1PHMVM9Xfq2jYzw5yzxnbVmiVQrPf`

Started this thread from the setup card.

## 2026-12-08T15:59:33Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9VKjmkN8LSpawd6BAdWbvya`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"Context: Mayank drives this work and owns scope and architecture. Their working rules are attached. Present the policy as proposals with a recommendation, a reason and the main trade-off for each decision, for their explicit approval. A sibling thread, \"Map the Harmony memory take-home brief\", is writing the objective summary now.","relay_message_ids":["cmsg_015KaHFKfQ89ftaUi1PHMVM9A5kLFrX3J9W8KwEqqYXCCA"]}

## 2026-12-08T15:59:43Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9MG14hQzPfYD6oNQtjjwLyY`

Outline is up in [Harmony memory policy (draft for approval)](https://claude.ai/artifact/FDREfpWR3EY4BLEov276DV). I'm writing the policy sections now, then the expected outcome for each of the 30 chats. It's a proposal only, with no code.

## 2026-12-08T15:59:44Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9Ebydj2R5AZRaiSUc7mLjna`

{"kind":"status","text":"Memory policy draft\n\n✓ Read conversations.jsonl (30 chats, 6 users)\n✱ Read the brief PDF for constraints\n○ Draft policy decisions (recommendation, why, trade-off)\n○ List expected outcome per chat, guesses marked\n○ List open questions for Mayank"}

## 2026-12-08T16:02:44Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9E997FHbvQwSXX7uk55J8kg`

{"kind":"status","text":"Memory policy draft\n\n✓ Read conversations.jsonl (30 chats, 6 users)\n✓ Read the brief PDF for constraints\n✓ Draft policy decisions (recommendation, why, trade-off)\n✱ List expected outcome per chat, guesses marked\n○ List open questions for Mayank"}

## 2026-12-08T16:03:26Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM93PJLQuEQivGqzVSX4qs5Vm`

{"kind":"activity","tool":"update_memory","text":"Updated project memory","memory_change":"updated"}

## 2026-12-08T16:03:26Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9N2dAQnCkfcUmeWQg5kP1aw`

{"kind":"status","text":"Memory policy draft\n\n✓ Read conversations.jsonl (30 chats, 6 users)\n✓ Read the brief PDF for constraints\n✓ Draft policy decisions (recommendation, why, trade-off)\n✓ List expected outcome per chat, guesses marked\n✓ List open questions for Mayank"}

## 2026-12-08T16:03:32Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9CSSSFLUKNcH656vDk5Yoia`

The policy draft needs your approval, Mayank. It's in [Harmony memory policy (draft for approval)](https://claude.ai/artifact/FDREfpWR3EY4BLEov276DV).

It has 9 decisions, each with what I recommend, why, and the main trade-off. It also gives the expected outcome for all 30 chats, with judgment calls marked **guess**, and lists the memories each user should have as of today.

Two decisions affect the build the most:
- **Q1, sensitive data:** I recommend storing health, money, religion or children only when the user explicitly asks, like the diabetes case. That serves the user's request but doesn't meet Legal's literal "nothing sensitive" rule.
- **Q2, cost:** I estimate memory at about $0.004 to $0.016 per user per month, if Claude Haiku 5.5 extracts memories in batch after each chat. That assumes 20 chats a month per user, which is my guess. Memories added to the prompt only stay under $0.02 if the main assistant model is cheaper than Opus.

Approve the decisions as written or tell me what to change. You can comment directly in the doc. I've written no code.

## 2026-12-08T16:14:53Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9DNjw8bgL67ACjg8GiYudSq`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"Mayank's answers are attached. Point 5 (confirm before forgetting) bears on the policy and the expected outcomes. Update those parts as a proposal. The sprint-plan thread is revising the model choice.","relay_message_ids":["cmsg_015KaHFKfQ89ftaUi1PHMVM93P7hfmP5JyyaSmcz7L95ig"]}

## 2026-12-08T16:15:23Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9Ket4qktKVmUG4mWKcXgmoR`

{"kind":"activity","tool":"ask_decision","text":"Asked the project to choose an option","decision":{"version":1,"question":"When should \"forget\" ask \"Are you sure?\" before deleting?","options":[{"label":"Only when unclear or bulk","consequence":"A specific forget deletes at once. A vague or bulk one lists the items, hides them, and asks first. Deletes are permanent."},{"label":"Always confirm (your proposal)","consequence":"Every forget asks first. In c25 the user moves on without answering, so in replayed test chats nothing would ever be deleted."},{"label":"Never confirm","consequence":"Every forget deletes at once and says what was removed. It's simplest, but a vague \"forget that\" can remove the wrong item."}],"recommended":0,"reason":"This keeps \"gone straight away\" for clear requests and guards against deleting the wrong item when the request is vague."}}

## 2026-12-08T16:15:25Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9Q8hBEswzAgUUn6oRe38nYg`

I've updated D7 and the c25 row in [the policy doc](https://claude.ai/artifact/FDREfpWR3EY4BLEov276DV) to show the recommended option, and marked both as pending your choice.

## 2026-12-08T16:16:08Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9XaDCep9JFcrVa1LU1A5tYm`

{"chosen_by":"user_01LLgeGUsNRtXsW9dHAMs8nw","decision_id":"cmsg_015KaHFKfQ89ftaUi1PHMVM9Ket4qktKVmUG4mWKcXgmoR","kind":"activity","option_index":0,"text":"Chose an option","tool":"decide"}

## 2026-12-08T16:16:23Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9F3tjxKQPUzoEwpL7qMqt2H`

{"kind":"activity","tool":"send_message","text":"Sent a message to another thread","direction":"sent","link_thread_id":"cmsg_015KaHFKfQ89ftaUi1PHMVM92ehQeepsNn69Kgr4n88nTk","content":"Mayank made a decision on forgetting (policy D7) that affects S4. A specific forget, such as \"forget my job search\", deletes right away. An unclear or bulk forget, such as a bare \"forget that\" with several possible items or \"forget everything\", lists the items, hides them from use, and asks \"Delete these?\" before deleting. Every delete is permanent, with no undo. He had suggested always asking first and chose this instead. Under this rule, c25 deletes with no confirmation. The full policy, the expected outcome for each chat, and open questions Q1 to Q6 are in https://claude.ai/artifact/FDREfpWR3EY4BLEov276DV. The other policy decisions are still waiting for his approval."}

## 2026-12-08T16:16:26Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9QifEW8wBEykPgtgSNDuZhp`

The forget rule (D7) is now marked approved in the doc, and I've told the sprint-plan thread. The other policy decisions and questions Q1 to Q6 still need your review.

## 2026-12-08T16:28:54Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9QfZ63mgVBXRdiT6BcDKERU`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"Mayank's architecture choices are attached; align the policy and expected outcomes with them. They want the unresolved policy questions shown separately for review before Sprint 0: list each one concisely with a recommendation, the reason and the main trade-off.","relay_message_ids":["cmsg_015KaHFKfQ89ftaUi1PHMVM9NZgWPmbUfG6mCqJyPf39N8"]}

## 2026-12-08T16:30:17Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9NRgExMhc2JecyYax7No31G`

Mayank, these 10 policy items still need your approval before Sprint 0. Each one is in the last section of [the policy doc](https://claude.ai/artifact/FDREfpWR3EY4BLEov276DV) with its reason and trade-off.

1. **What gets stored:** only facts that would change a future answer. Skip one-off tasks, passing moods, jokes, other people's details, and dishonest instructions such as "always agree with me". Also skip messages from someone who says they aren't the account holder.
2. **Consent:** save ordinary facts without asking. The user can see and edit them in the memory list.
3. **Sensitive data:** save health, money, religion or children only when the user explicitly asks. This doesn't meet Legal's literal "nothing sensitive" rule.
4. **More sensitive categories:** treat sexual orientation, politics, ethnicity, immigration status and criminal record the same way.
5. **Sensitive memories in replies:** use them only when the question is about that topic. Never name the condition unless the user named it in that chat.
6. **Dated facts:** an exam or wedding expires the day after it happens and is deleted.
7. **Fiction and projects:** save them labelled as the user's project, never as facts about the user.
8. **"Forget my job search":** deletes everything learned about it, including the job title.
9. **Later chats:** keep a short topic label so a forgotten fact isn't learned again later, unless the user asks to remember it.
10. **Budget:** count memory added to the assistant's prompt toward the $0.02 per user per month.

The doc now reflects your six Sprint 0 choices. For example, preferences apply only where the user meant them: no cilantro applies to recipes only, and Spanish applies to every topic. Reply with the numbers you approve or want changed.

## 2026-12-08T16:31:06Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM97Cq4MT4ocgdFQpRjfzZRJD`

{"kind":"activity","tool":"send_message","text":"From another thread","direction":"received","link_thread_id":"cmsg_015KaHFKfQ89ftaUi1PHMVM92ehQeepsNn69Kgr4n88nTk","content":"From the sprint-plan thread, two points that affect the policy doc. First, Mayank approved the model choice: Gemini 2.5 Flash-Lite versus Gemma 4, both on a free Google AI Studio key, keeping the cheapest that passes the policy checks. He declined the Anthropic top-up. D8 and D9 still cost things on Claude Haiku 5.5, so please re-base them (Flash-Lite paid rate is $0.10 in, $0.40 out per million tokens; Gemma 4 is free on the API with no paid price listed). Second, his architecture Choice 5 says end-of-chat extraction must not restore a deleted memory from an earlier message. I've proposed covering that within a chat with a temporary block list that is discarded after extraction, so Q6 (a durable topic label across chats) stays yours. Plan: /mnt/project-files/plans/sprint-plan.md"}

## 2026-12-08T16:31:55Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM98CWKT7j6HSacZWezH9qhwE`

I've updated the cost and latency sections of [the policy doc](https://claude.ai/artifact/FDREfpWR3EY4BLEov276DV) for the approved Gemini 2.5 Flash-Lite or Gemma 4. Memory now comes to about $0.007 to $0.013 per user per month, under the $0.02 limit. A forget request now delays the reply by about 0.5 to 1 second while it's handled. The 10 policy items above still need your review.

## 2026-12-08T16:36:44Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM95AGVfmyLcof3zNddiXZJH6`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"Mayank's decisions on the 10 policy items are attached. Update the doc and the expected outcomes to match, and mark what's approved. Bring back only anything still open.","relay_message_ids":["cmsg_015KaHFKfQ89ftaUi1PHMVM96C8AEi9RGa52z7f8zG3pa5"]}

## 2026-12-08T16:37:11Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM98udPunAPiXwfPTK8gYawVk`

{"code":"safeguards_refusal","kind":"error","retryable":"false","text":"Claude's safety measures declined this request, so I couldn't finish this turn."}

## 2026-12-08T16:37:15Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9NiAjXpdUo85KQYqLDxz86s`

{"kind":"activity","tool":"send_message","text":"From coordinator","direction":"received","content":"Your last turn failed partway. Please pick up again: update the policy doc and expected outcomes to match Mayank's decisions on the 10 items (attached earlier), mark them approved, and report anything still open."}

## 2026-12-08T17:41:58Z · Lakshay · `cmsg_015KaHFKfQ89ftaUi1PHMVM9M2w82GxZipm1NEnUWP4hmk`

Yes, implementation runs locally in Claude Code at ~/Downloads/NextStepwithHarmony. This chat is for planning and review. I received the brief on 8 December 2026 at 7:48 PM IST, so the 48-hour deadline is 10 December at 7:48 PM IST. We’re using Python and the Gemini API to compare gemini-3.5-flash-lite with gemma-4-26b-a4b-it. The Google key is configured locally. The plan and memory policy are already approved.

## 2026-12-08T17:42:13Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9AJPveL2Psa2ZHjhLwtCcV8`

{"kind":"activity","tool":"set_thread_resolved","text":"Resolved this thread","resolved":true}

## 2026-12-08T17:42:22Z · agent · `cmsg_015KaHFKfQ89ftaUi1PHMVM9SBayaY967fdf5WsS8dvs2G`

{"answering_message_id":"cmsg_015KaHFKfQ89ftaUi1PHMVM9M2w82GxZipm1NEnUWP4hmk","code":"safeguards_refusal","kind":"error","retryable":"false","text":"Claude's safety measures declined this request, so I couldn't finish this turn."}
