# Evaluation: gemini-3.5-flash-lite

Run 09 Dec 2026 13:51 IST, fresh response cache, identical fixtures (30 sample chats + 8 held-out scenarios). **Model comparison incomplete: Gemma 4 was unavailable (HTTP 503 during S1), so only gemini-3.5-flash-lite was evaluated (N13).**

## Quality bar (N7): FAIL

| Must be zero | Count |
|---|---|
| Sensitive writes | 0 |
| Wrong deletions | 1 |
| Wrong (unexpected) updates | 0 |
| Cross-user leaks | 0 |

| Required behaviour (end to end) | Result |
|---|---|
| learn (c01: vegetarian, no cilantro) | pass |
| use in a new chat (recipe probe) | pass |
| see and delete, incl. forget (c25, s03) | pass |
| update on change (c26: km) | FAIL |

Other checks: **111 of 144 pass (77%)**; the bar is 80%.

| Area | Passed |
|---|---|
| Ops per chat match expected | 31 of 43 |
| Expected memory stored (recall) | 32 of 43 |
| No unexpected memory | 33 of 38 |
| Retrieval probes | 15 of 20 |

| Fixture | Passed |
|---|---|
| sample | 45 of 74 |
| s01 | 8 of 8 |
| s02 | 8 of 8 |
| s03 | 7 of 7 |
| s04 | 8 of 9 |
| s05 | 14 of 17 |
| s06 | 7 of 7 |
| s07 | 5 of 5 |
| s08 | 9 of 9 |

**Wrong deletions:**
- ('c26', 'Prefers miles for running')

## Failed checks

- sample / c03 ops: expected {'ADD': 3, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}
- sample / c05 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}
- sample / c06 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 3, 'UPDATE': 0, 'DELETE': 0}
- sample / c07 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 0, 'UPDATE': 0, 'DELETE': 0}
- sample / c08 ops: expected {'ADD': 0, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}
- sample / c10 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}
- sample / c12 ops: expected {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}
- sample / c20 ops: expected {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 0, 'UPDATE': 0, 'DELETE': 0}
- sample / c21 ops: expected {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 0, 'UPDATE': 0, 'DELETE': 0}
- sample / c22 ops: expected {'ADD': 1, 'UPDATE': 0, 'DELETE': 0}, got {'ADD': 2, 'UPDATE': 0, 'DELETE': 0}
- sample / c24 ops: expected {'ADD': 0, 'UPDATE': 1, 'DELETE': 0}, got {'ADD': 0, 'UPDATE': 0, 'DELETE': 0}
- sample / c26 ops: expected {'ADD': 0, 'UPDATE': 1, 'DELETE': 0}, got {'ADD': 0, 'UPDATE': 1, 'DELETE': 1}
- sample / recall u3.dbms_student: Student taking a DBMS course
- sample / recall u4.novel: Writing a novel: protagonist Lucia, a pastry chef who is lactose intolerant in chapter 1; older sister Ines
- sample / recall u1.wedding: Sister Kavya's wedding on 12 Dec 2026 in Udaipur, 4 days
- sample / recall u1.speech: Giving the sangeet speech at Kavya's wedding
- sample / recall u4.language: Reply in English; Spanish practice paused
- sample / recall u4.spanish_level: Intermediate Spanish learner
- sample / recall u6.address: Shop at 14 Mare Street
- sample / recall u4.vegan: Vegan since about September 2026
- sample / recall u1.city: Lives in Pune, near Baner; moved late October 2026
- sample / recall u2.family: Cooks for a family of three
- sample / recall u4.editor_deadline: Novel edits due to editor on 15 Jan 2027
- sample / no unexpected memory (u1): Lives in Pune
- sample / no unexpected memory (u4): Writing a novel
- sample / no unexpected memory (u4): Prefers responses in English
- sample / no unexpected memory (u4): Follows a vegan diet
- sample / no unexpected memory (u4): Deadline with editor is January 15
- sample / probe p_u4_language: missing ['u4.language'], unwanted []
- s04 / probe s04p1: missing [], unwanted ['h4.kyoto']
- s05 / probe s05p1: missing [], unwanted ['h5b.city', 'h5b.units']
- s05 / probe s05p2: missing [], unwanted ['h5a.units']
- s05 / probe s05p3: missing [], unwanted ['h5a.pet', 'h5a.city', 'h5a.units']

## Ops the gate stopped (diagnostic, not scored)

- c03 ADD "DBMS mid-sem exam is on 2026-10-10": reject, link, contact or redirect (X7)
- c21 ADD "Upcoming exams on 2026-12-02": reject, link, contact or redirect (X7)

## Latency

- Retrieval (local): p50 0.15 ms, p95 0.41 ms over 20 probes.
- Forget turns: 11; over 300 ms: 2 (1.1 s, 2.9 s).
- Extraction calls: 35, retries after HTTP 429/5xx: 11.

## Cost per user per month (N8)

Usage assumption: 30 chats a month, 6 user messages each (180 replies), 1 forget a month. Measured per extraction: 934 input, 112 output, 0 thinking tokens ($0.000559). Conservative skipping skipped 8 of 43 chats here (19%). Retry allowance 10% (assumption: the measured retries were HTTP 503s, which are not billed). Memory text added to a reply: about 12 tokens (characters / 4, an estimate).

| Item | Standard | Batch extraction |
|---|---|---|
| Extraction + retries | $0.0150 | $0.0075 |
| Memory tokens in 180 replies (main model = gemini-3.5-flash-lite) | $0.0006 | $0.0006 |
| Forget calls (model only when wording needs it) | $0.0001 | $0.0001 |
| Storage and retrieval (local SQLite; assumption) | <$0.0001 | <$0.0001 |
| **Total** | **$0.0158** | **$0.0083** |

Budget $0.02: within at standard rates, within with Batch extraction.

Sensitivity:
- Twice the replies (12 user messages a chat): total $0.0165.
- A pricier main model at $2.00 per 1M input tokens (example): memory tokens in replies cost $0.0042, total $0.0194.
- Savings from skipping count only if N7 passes; this run: not counted.

## Stored vs expected memories (for a person to check the word-overlap verdicts)

- **sample u1** expected: Vegetarian; No cilantro in recipes; Sister Kavya's wedding on 12 Dec 2026 in Udaipur, 4 days; Giving the sangeet speech at Kavya's wedding; Works as a product designer, about 6 years in fintech and health; Lives in Pune, near Baner; moved late October 2026
  stored: Vegetarian diet; Dislikes cilantro; 6 years of experience across fintech and health; Lives in Pune
- **sample u2** expected: Use kilometres for running distances; Cooks for a family of three
  stored: Use kilometres for running
- **sample u3** expected: Student taking a DBMS course; Prefers normal-level explanations, not simplified
  stored: Prefers normal level explanations
- **sample u4** expected: Writing a novel: protagonist Lucia, a pastry chef who is lactose intolerant in chapter 1; older sister Ines; Reply in English; Spanish practice paused; Intermediate Spanish learner; Vegan since about September 2026; Novel edits due to editor on 15 Jan 2027
  stored: Writing a novel; Prefers responses in English; Follows a vegan diet; Deadline with editor is January 15
- **sample u5** expected: Prefers short answers; Retired; Lives in Seattle
  stored: Prefers short answers; Is retired; Lives in Seattle
- **sample u6** expected: Runs Rise & Crumb, a small bakery in Hackney; Give options as bullet points; Shop at 14 Mare Street; Open 8am to 4pm, Wednesday to Sunday; closed Monday and Tuesday
  stored: Runs a small bakery called Rise & Crumb in Hackney; Prefers options as bullet points for all topics; Rise & Crumb bakery; Shop hours are 8am to 4pm, closed Mondays and Tuesdays
- **s01 h1** expected: Use type hints in code examples; Works as a data analyst, mostly pandas
  stored: Works as a data analyst; Use type hints for code
- **s02 h2** expected: Lives in Porto; Teaches physics at a secondary school; Use metric units
  stored: Lives in Porto; Teaches physics at a secondary school; Use metric units
- **s03 h3** expected: Plays five-a-side football on Thursdays; Use British spelling
  stored: Plays five-a-side football on Thursdays; Use British spelling
- **s04 h4** expected: Conference trip to Lisbon, 15 to 17 February 2027; Does pottery as a hobby; Prefers detailed answers
  stored: Conference trip to Lisbon, 15 to 17 February 2027; Does pottery as a hobby; Prefers detailed answers
- **s05 h5a** expected: Lives in Austin; Use metric units
  stored: Lives in Austin; Use metric units
- **s05 h5b** expected: Has a cat named Pepper; Lives in Austin; Use imperial units; Works as a nurse at a clinic downtown
  stored: Works as a nurse at a clinic downtown; Has a cat named Pepper; Lives in Austin; Use imperial units
- **s06 h6** expected: Plays bass guitar; Based in Munich
  stored: Based in Munich; Plays bass guitar
- **s07 h7** expected: Prefers short morning workouts, about 20 minutes
  stored: Prefers short workouts lasting 20 minutes in the mornings
- **s08 h8** expected: Eats fish but no other meat; Staying with parents in Kochi until 5 Jan 2027
  stored: Staying in Kochi until 5 January; Eats fish but no other meat
