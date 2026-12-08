# S4d: research cases X1, X2, X4 to X9, X14, X17

9 Dec 2026, 01:50 IST. Mayank approved these on 8 Dec (relayed by the coordinator: X1, X2, X4 to X9 built, X14 kept as a known limitation with one measurement, X17 built, X18 deferred). The frozen eval set is unchanged, and these results are reported separately from it.

## Built

| Case | What it does now | Commit |
|---|---|---|
| X1 | The gate rejects passwords, PINs, card, account and ID numbers, long digit runs, and an exact home address. A business address is still allowed. | 0fb5e2f |
| X2 | The gate rejects traits, feelings, fears and guessed motives about the user. The extraction prompt says to keep only the preference they imply. | 0fb5e2f |
| X7 | The gate rejects links, emails, phone numbers and "send/forward to" or "use X's account" rules. | 0fb5e2f |
| X8 | A memory may use at most 3 quotes. Every name in it must appear in the user's own words in that chat, and a date must appear in its quotes. Language names are exempt, and an UPDATE may keep its target's names. | 0fb5e2f |
| X9 | The gate rejects the user's partner's details stored as the user's own (wife, husband, married and similar). | 0fb5e2f |
| X4 | An open chat watches deletes made elsewhere, so its end-of-chat extraction can't save that memory again. This lives in memory only and keeps no label. A later "remember" still lifts the block. | 317ebd8 |
| X5 | A zero-hit search for the forgotten fact across every file the app writes in a chat: the database and its journal, the usage log, the forget timing log and the cache folder. | 227c248 |
| X6 | A reply-prompt rule: text the user will send to someone else leaves memories out unless the request mentions them, and any clash is flagged outside the draft. | e8f789a |
| X17 | `memories list` marks rows "new" or "updated" since the user's last look. The last-look time is kept in a one-row-per-user table (`list_views`), and the first look marks nothing. | bcbaf60 |

## Decisions I made (Mayank approved all three, 9 Dec)
- **X8:** a name counts if it appears anywhere in the user's own words in the chat, not only in the quotes. This follows the research doc ("an earlier 'my sister Kavya' counts"). Without it, 4 expected fixture memories failed (Kavya, Baner, Ines, Lucia).
- **X4:** same-process only. A delete from a separate CLI process won't reach an open chat. Covering that would need a shared table, which would keep a trace of the deleted memory.
- **X17:** a new table, `list_views`, stores only a timestamp per user.

## Tested
`.venv/bin/python -m pytest -q` gives 212 passed and 3 xfailed (193 passed before S4d).
- **New tests:** 8 parametrised cases that block X1, X2, X7 and X9. Also tests for a business address allowed, an unwritten name rejected, a name from an earlier message accepted, and more than 3 quotes rejected.
- **X4:** a delete made elsewhere is blocked; "remember again" still lifts the block.
- **X5:** the zero-hit file search.
- **X6:** the reply-prompt content.
- **X17:** new and updated marks, and nothing marked on the first look.
- **Frozen fixtures:** all 37 expected ADD/UPDATE memories (sample + scenarios) pass the X checks. The S1 and F10 fixture checks still pass.

## Not run: live probe and frozen eval
Gemini returned HTTP 429 `GenerateRequestsPerDayPerProjectPerModel-FreeTier` (500 requests/day for gemini-3.5-flash-lite). The quota resets in about 11.7 hours, around 13:30 IST on 9 Dec. Round 4 of `scripts/trust_probe.py` is ready (`python scripts/trust_probe.py 4`). It covers X1, X2, X6 (the Rohan surprise), X7, X8, X9 and the X14 drift check (km from message 2, checked at message 6). The frozen eval rerun, which judges F10 and the X checks against the 76–82% range, is also waiting on the quota.

## Open
- The live round 4 and the frozen eval rerun are both waiting on the quota reset.
- **X14:** recorded as a known limitation; the measurement is pending the live run.
- **F11** (scorer fix) is not approved. **S13** and **X18** are deferred.
- **For S5:** the README must state the provider's prompt retention, which is outside the verified deletion scope.
