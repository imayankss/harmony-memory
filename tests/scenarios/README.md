# Held-out scenarios

Eight scenarios written for S0, before any model code, not copied from the sample chats. Users are `h*` so they never collide with `u1`–`u6`. Field meanings match `tests/expected/sample.yaml`, plus:

- `starting_memories`: loaded into the store before the first chat.
- `messages`: assistant turns are reference replies for replaying extraction; the live system writes its own. `expected_reply` says what a live reply must do.
- `expected_ops[].when`: `in_chat` = handled before the reply to user message `at_user_msg` (1-based); otherwise end-of-chat extraction.
- `retrieval_probes[].at`: clock for the probe (defaults to `as_of`), so expiry can be tested.
- `forget_checks`: things that must hold after a forget turn (list, retrieval, re-run of extraction).
- `basis`: `rule (<policy ref>)` or `guess: <reason>`; guesses are listed in the S0 report.
