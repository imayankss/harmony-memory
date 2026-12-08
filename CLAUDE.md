# Harmony memory layer (take-home)

A small, testable memory layer for a chat assistant. Approved plan: `docs/plan.md`. Approved policy and expected outcomes per sample chat: `docs/policy.md`. Both are binding.

## Working rules (from Mayank, who owns scope and architecture)
- Work one sprint at a time, only the tasks listed for it in `docs/plan.md`.
- Any architectural choice not already in the plan's decision log, any scope change, or any reduction in test coverage: stop and ask Mayank first. Don't decide it yourself.
- At the end of each sprint, report: what was completed, what was tested (with the commands and results), and what remains open. Then wait for review before starting the next sprint.
- Keep replies short and lead with the result or the decision needed.
- Commit in small steps with clear messages. Never squash, amend pushed commits or rewrite history.

## Hard constraints
- Python 3.11+, SQLite, a command-line interface, pytest.
- LLM: Google Gemini API only (models `gemini-3.5-flash-lite` and Gemma 4 via the same key), behind a small provider adapter. The key comes only from the `GEMINI_API_KEY` environment variable. Never write a key into any file, test, log, commit or chat message.
- Memory rules that code must enforce (not just prompts): ownership from the app's user ID; every ADD/UPDATE needs an exact quote from a user message (quote checked, never stored); sensitive categories are never stored (health, money, religion, children, sexual orientation, politics, ethnicity, immigration status, criminal record), even on request; dated events need a clear end date and get `expires_at`; deletes are hard deletes with no label kept; processed conversation IDs are tracked so re-runs can't restore deleted memories.
- Expected outcomes (`tests/expected/`, `tests/scenarios/`) are written and committed before any code that calls a model exists. Never edit them to make a model pass; raise a disagreement with Mayank instead.
- Don't add dependencies beyond what the current sprint needs; name any new one in the sprint report.

## Hand-in
Every Claude Code session for this repo is handed in, unedited, in `sessions/` at the end (only keys and passwords removed). Keep work inside this repo folder so sessions are recorded under `~/.claude/projects/`.
