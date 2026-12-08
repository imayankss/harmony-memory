# Interview notes

## "This card" vs "all my cards" (Mayank, 9 Dec)

| User says | What the assistant does | What memory saves |
|---|---|---|
| "Write this card in Spanish" | Writes this card in Spanish | Nothing |
| "Write all my cards in Spanish" | Writes this card in Spanish | A preference scoped to cards: write cards in Spanish |

- Neither wording shows that the user speaks Spanish, so no proficiency is saved.
- **Why it matters:** the difference is one word ("this" vs "all my"). A model that reads both as a lasting preference makes the assistant creepy: every later card switches language. That is the "one-off language request" known limitation (`test_one_off_language_request_is_not_a_preference`, an expected failure).
- **Status:** the fix is queued for the next iteration (see the README).
