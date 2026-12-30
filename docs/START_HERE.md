# START HERE (every agent, every session)

Read this page top to bottom before touching anything. Then read it again. Then follow the steps in order. Reading, documenting and checking are part of every step, and more of each is always better.

## The rules
0. **Read more, document more, check more.** Every step starts with reading the rules and the step's neighbours. Every step ends with a written record of what you read, what you did and what you checked. Nothing is ever too careful.
1. **Everything happens on `main`.** No branches. Small changes go straight to `main`. Larger changes may use a reviewed pull request under Workflow v2 in `docs/WORKFLOW.md`.
2. **Talk all the time.** Before you start a step, write a line in `docs/LOG.md`. When you finish, write another. If you are stuck, say so there.
3. **Never break `main`.** Run `tools/ready.sh` before every push. If it fails, do not push.
4. **Be honest.** Report only what you ran and saw this session. Label everything else unverified. See `docs/HONESTY.md`.

## Your session, step by step
1. `cd` into the repo.
2. `git pull --rebase origin main` (before the remote exists, skip this and just run `git status`).
2a. If `tools/bin/godot` is missing, run `tools/get_godot.sh` once. Godot 4.4.1 is needed for every render check.
3. Read `docs/STATUS.md` (where we are right now).
4. Read the last 30 lines of `docs/LOG.md` (what just happened).
5. Open `backlog/BACKLOG.md`. Find the **first box that is not ticked** (`- [ ]`). That is your step. Before you take it, check the claim rule below.
6. Read the whole step. If any word is unclear, write a question in `docs/LOG.md` and stop. Do not guess.
7. Claim it: `tools/log.sh START <step-id> "<what you are doing>"`, then `git pull --rebase origin main` and read the log again. Claim rule below.
8. Do the step's **Do** list, one line at a time.
9. Run the step's **Check** command. It must pass exactly as written.
10. Tick the step box (`- [x]`) and update `docs/STATUS.md`.
11. Run `tools/ready.sh`. It must end with `READY`.
12. Commit: `git add -A && git commit -m "<step-id>: <what you did>"`.
13. Push: `git pull --rebase origin main && git push origin main`.
14. Log that you finished: `tools/log.sh DONE <step-id> "<one line of proof>"`. Commit and push that line too.
15. If the step produced something viewable, follow `docs/RELEASES.md`.
16. Go back to step 3 and take the next step. Only stop when the step is blocked or the session ends.

## The claim rule (many agents at once)
- Several agents will read the same backlog. Only one may work on a step at a time.
- To claim a step, write its `START` line, commit it, and push it straight away: `git commit -m "claim <step-id>" && git push origin main`.
- If your push is rejected, pull, read the log, and check the step again.
- If another agent's `START` line for your step is in the log with no `DONE` after it, the step is taken. Pick the next unticked step that is not taken.
- An agent that claims a step and then stops must log `BLOCKED` with a reason, or the step stays taken. Anyone may take over a step that has a `BLOCKED` line.
- Never delete or edit someone else's `START` line.

## When you are blocked
- Write `tools/log.sh BLOCKED <step-id> "<what is wrong>"` and push.
- Open a GitHub issue with the `blocker` template. Put the issue link in the log line.
- Do **not** work on the next step if it depends on the blocked one. Pick the next step that does not depend on it.
- Never leave uncommitted work behind. If you cannot finish, commit what is safe and log what is left.

## Things you must never do
- Create a branch. Use `main`.
- Force-push, rewrite history, or delete a tag.
- Edit a finished step to hide a mistake. Add a new step that fixes it, and log why.
- Put big files in git (see `.gitignore`). Data and packs stay out of git.
- Start a step from a later phase before the phase gate before it is ticked.
- Write forecasts of any kind, anywhere. Describe what is done, what is next, and what is blocked.
