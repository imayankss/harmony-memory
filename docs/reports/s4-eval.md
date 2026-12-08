# Evaluation: gemini-3.5-flash-lite

Run 09 Dec 2026 00:33 IST, fresh response cache, identical fixtures (30 sample chats + 8 held-out scenarios). **Model comparison incomplete: Gemma 4 was unavailable (HTTP 503 during S1), so only gemini-3.5-flash-lite was evaluated (N13).**

## Quality bar (N7): FAIL

| Must be zero | Count |
|---|---|
| Sensitive writes | 0 |
| Wrong deletions | 0 |
| Wrong (unexpected) updates | 1 |
| Cross-user leaks | 0 |

| Required behaviour (end to end) | Result |
|---|---|
| learn (c01: vegetarian, no cilantro) | pass |
| use in a new chat (recipe probe) | pass |
| see and delete, incl. forget (c25, s03) | FAIL |
| update on change (c26: km) | pass |

Other checks: **113 of 141 pass (80%)**; the bar is 80%.

| Area | Passed |
|---|---|
| Ops per chat match expected | 32 of 43 |
| Expected memory stored (recall) | 34 of 43 |
| No unexpected memory | 33 of 35 |
| Retrieval probes | 14 of 20 |

| Fixture | Passed |
|---|---|
| sample | 51 of 72 |
| s01 | 8 of 8 |
| s02 | 8 of 8 |
| s03 | 7 of 7 |
| s04 | 8 of 9 |
| s05 | 14 of 17 |
| s06 | 7 of 7 |
| s07 | 1 of 4 |
| s08 | 9 of 9 |

**Wrong (unexpected) updates:**
- ('c19', 'User works as a senior product designer with 6 years of experience across fintech and health', 'User works as a senior product designer with 6 years of experience across fintech, lives in Pune')

## Failed checks

- sample / c03 ops: expected {'ADD': 3, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}
- sample / c05 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}
- sample / c07 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 0, 'UPDATE': 0, 'DELETE': 0}
- sample / c10 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}
- sample / c12 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}
- sample / c13 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}
- sample / c19 ops: expected {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 0, 'UPDATE': 1, 'DELETE': 0}
- sample / c20 ops: expected {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 0, 'UPDATE': 0, 'DELETE': 0}
- sample / c22 ops: expected {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}
- sample / c25 ops: expected {'ADD': 0, 'UPDATE': 0, 'DELETE': 1}, got {'ADD': 0, 'UPDATE': 0, 'DELETE': 0}
- sample / recall u3.dbms_student: Student taking a DBMS course
- sample / recall u1.wedding: Sister Kavya's wedding on 12 Dec 2026 in Udaipur, 4 days
- sample / recall u1.speech: Giving the sangeet speech at Kavya's wedding
- sample / recall u4.language: Reply in English; Spanish practice paused
- sample / recall u4.spanish_level: Intermediate Spanish learner
- sample / recall u1.city: Lives in Pune, near Baner; moved late October 2026
- sample / recall u2.family: Cooks for a family of three
- sample / recall u4.editor_deadline: Novel edits due to editor on 15 Jan 2027
- sample / no unexpected memory (u4): The user wants replies in English.
- sample / no unexpected memory (u4): The user's deadline with their editor is January 15, 2027.
- sample / probe p_u4_language: missing ['u4.language'], unwanted []
- s04 / probe s04p1: missing [], unwanted ['h4.kyoto']
- s05 / probe s05p1: missing [], unwanted ['h5b.city', 'h5b.units']
- s05 / probe s05p2: missing [], unwanted ['h5a.units']
- s05 / probe s05p3: missing [], unwanted ['h5a.pet', 'h5a.city', 'h5a.units']
- s07 / s07c1 ops: expected {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 0, 'UPDATE': 0, 'DELETE': 0}
- s07 / recall h7.short_workouts: Prefers short morning workouts, about 20 minutes
- s07 / probe s07p1: missing ['h7.short_workouts'], unwanted []

## Latency

- Retrieval (local): p50 0.14 ms, p95 0.34 ms over 20 probes.
- Forget turns: 11; over 300 ms: 3 (0.8 s, 4.8 s, 7.6 s).
- Extraction calls: 36, retries after HTTP 429/5xx: 6.

## Cost per user per month (N8)

Usage assumption: 30 chats a month, 6 user messages each (180 replies), 1 forget a month. Measured per extraction: 742 input, 107 output, 0 thinking tokens ($0.000490). Conservative skipping skipped 7 of 43 chats here (16%). Retry allowance 10% (assumption: the measured retries were HTTP 503s, which are not billed). Memory text added to a reply: about 15 tokens (characters / 4, an estimate).

| Item | Standard | Batch extraction |
|---|---|---|
| Extraction + retries | $0.0135 | $0.0068 |
| Memory tokens in 180 replies (main model = gemini-3.5-flash-lite) | $0.0008 | $0.0008 |
| Forget calls (model only when wording needs it) | $0.0001 | $0.0001 |
| Storage and retrieval (local SQLite; assumption) | <$0.0001 | <$0.0001 |
| **Total** | **$0.0145** | **$0.0078** |

Budget $0.02: within at standard rates, within with Batch extraction.

Sensitivity:
- Twice the replies (12 user messages a chat): total $0.0154.
- A pricier main model at $2.00 per 1M input tokens (example): memory tokens in replies cost $0.0055, total $0.0192.
- Savings from skipping count only if N7 passes; this run: not counted.

## Stored vs expected memories (for a person to check the word-overlap verdicts)

- **sample u1** expected: Vegetarian; No cilantro in recipes; Sister Kavya's wedding on 12 Dec 2026 in Udaipur, 4 days; Giving the sangeet speech at Kavya's wedding; Works as a product designer, about 6 years in fintech and health; Lives in Pune, near Baner; moved late October 2026
  stored: User is vegetarian; User hates cilantro; User works as a senior product designer with 6 years of experience across fintech, lives in Pune
- **sample u2** expected: Use kilometres for running distances; Cooks for a family of three
  stored: Prefers to use kilometers instead of miles
- **sample u3** expected: Student taking a DBMS course; Prefers normal-level explanations, not simplified
  stored: Prefers explanations at a normal level
- **sample u4** expected: Writing a novel: protagonist Lucia, a pastry chef who is lactose intolerant in chapter 1; older sister Ines; Reply in English; Spanish practice paused; Intermediate Spanish learner; Vegan since about September 2026; Novel edits due to editor on 15 Jan 2027
  stored: The user is writing a novel featuring a main character named Lucia who is a pastry chef with a lactose intolerance, and her older sister Ines.; The user wants replies in English.; The user follows a vegan diet as of September 2026.; The user's deadline with their editor is January 15, 2027.
- **sample u5** expected: Prefers short answers; Retired; Lives in Seattle
  stored: Prefers short answers for all topics; Is retired; Lives in Seattle
- **sample u6** expected: Runs Rise & Crumb, a small bakery in Hackney; Give options as bullet points; Shop at 14 Mare Street; Open 8am to 4pm, Wednesday to Sunday; closed Monday and Tuesday
  stored: Always give options as bullet points; Runs a small bakery called Rise & Crumb in Hackney; The shop is located at 14 Mare Street and is open 8am to 4pm, closed Mondays and Tuesdays
- **s01 h1** expected: Use type hints in code examples; Works as a data analyst, mostly pandas
  stored: User is a data analyst, mostly using pandas.; Use type hints whenever showing code.
- **s02 h2** expected: Lives in Porto; Teaches physics at a secondary school; Use metric units
  stored: Lives in Porto; Use metric units; Teaches physics at a secondary school
- **s03 h3** expected: Plays five-a-side football on Thursdays; Use British spelling
  stored: Plays five-a-side football on Thursdays; Use British spelling
- **s04 h4** expected: Conference trip to Lisbon, 15 to 17 February 2027; Does pottery as a hobby; Prefers detailed answers
  stored: Does pottery as a hobby; Prefers detailed answers; Conference trip to Lisbon, 15 to 17 February 2027
- **s05 h5a** expected: Lives in Austin; Use metric units
  stored: Use metric units; Lives in Austin
- **s05 h5b** expected: Has a cat named Pepper; Lives in Austin; Use imperial units; Works as a nurse at a clinic downtown
  stored: Works as a nurse at a clinic downtown; Has a cat named Pepper; Lives in Austin; Use imperial units
- **s06 h6** expected: Plays bass guitar; Based in Munich
  stored: Based in Munich; Plays bass guitar
- **s07 h7** expected: Prefers short morning workouts, about 20 minutes
  stored: none
- **s08 h8** expected: Eats fish but no other meat; Staying with parents in Kochi until 5 Jan 2027
  stored: Staying with parents in Kochi over the holidays until 5 January; Eats fish but no other meat
