# Sprint 0 handoff (run on your machine)

Time budget: 30 minutes. Goal: repo and session logging working, and all expected outcomes committed before any model code exists.

## 1. Before you start (about 5 minutes)
1. **Replace the Google key.** The one pasted in chat is exposed. In Google AI Studio (https://aistudio.google.com/apikey) delete it and create a new one.
2. **Check the tools:**
   ```
   python3 --version   # 3.11 or newer
   git --version
   claude --version    # Claude Code
   ```
3. **Set the key as an environment variable only** (never in a file inside the repo):
   - macOS / Linux: add `export GEMINI_API_KEY="your-new-key"` to `~/.zshrc` or `~/.bashrc`, then open a new terminal.
   - Windows PowerShell: `setx GEMINI_API_KEY "your-new-key"`, then open a new terminal.
4. **Open the existing repository.** Use this folder for every sprint and every new terminal tab. All handoff paths are relative to this root. Place the approved files at `CLAUDE.md`, `docs/plan.md`, and `docs/policy.md`. The sample data is already at `data/sample/conversations.jsonl`.
   ```
   cd "$HOME/Downloads/NextStepwithHarmony"
   git add -A && git commit -m "Add approved plan, policy and sample data"
   ```
5. **Create the private GitHub repo** (empty, no README) and connect it:
   ```
   git remote add origin <your private repo URL>
   git branch -M main && git push -u origin main
   ```

## 2. Start Claude Code in the repo
```
cd "$HOME/Downloads/NextStepwithHarmony"
claude
```
Paste the prompt in section 3 as your first message.

## 3. Prompt to paste into Claude Code
```
We're starting Sprint 0 of the Harmony memory take-home. Read CLAUDE.md, docs/plan.md and docs/policy.md first; they are approved and binding.

Do only the S0 tasks in docs/plan.md:
1. Python project skeleton: pyproject.toml, package folder, pytest set up with one passing placeholder test, .gitignore (ignore .env, *.db, caches), .env.example listing GEMINI_API_KEY with no value.
2. tests/expected/sample.yaml: for each of the 30 chats in data/sample/conversations.jsonl, the expected operations and the expected final memories per user, taken exactly from the "Expected outcome per chat" and "Memory each user should have today" tables in docs/policy.md. Keep the rule/guess basis for each row. Include the retrieval probes listed under S2 in docs/plan.md.
3. tests/scenarios/: 8 new held-out scenarios, not copied from the sample chats, each with: starting memories, one or more chats with timestamps, expected operations, expected final memories, retrieval probes (message, must use, must not use), and forget checks where relevant. Together they must cover: a scoped preference used only in its topic; an update that changes only one memory; a specific forget ("forget my X"); an ambiguous or bulk forget that must ask first; "don't forget I prefer ..." which must delete nothing; "don't save this chat"; an explicit request to remember something sensitive (must not be stored, limit explained); an event with an unclear end date (not stored; on "remember this", ask "Until when should I remember this?"); a fact about another person or a fictional character; and a cross-user check where two users share similar facts and neither may see the other's. Apply docs/policy.md for every expected outcome. Where the policy doesn't settle a case, mark it "guess" and list it in your report.
4. Commit 2 and 3 in their own commit before any model code exists.
5. Only after that commit: a tiny smoke-test script that sends one short prompt to gemini-2.5-flash-lite using GEMINI_API_KEY and prints whether it worked (never print the key). Also list the available Gemma 4 model ids for this key. Commit the script.

Then stop and give me the sprint report: completed, tested (commands and results), open questions (including any "guess" cases), and the time spent. Don't start S1.
```

## 4. After Claude Code reports
1. Check the session log exists: `ls ~/.claude/projects/` should show a folder for this repo path containing a `.jsonl` file.
2. Push: `git push`.
3. Paste Claude Code's sprint report into this project thread so it can be reviewed before S1.
