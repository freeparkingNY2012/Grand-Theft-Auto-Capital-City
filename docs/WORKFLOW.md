# Workflow

This is how the team works. It is deliberately boring. Boring means nobody gets lost.

## One branch: main
- All work is committed to `main`. There are no feature branches and no pull requests.
- Why: long-lived branches drift away from each other. Agents then build on stale code and collide. Committing to `main` in small pieces keeps everyone on the same code at all times.
- There are no exceptions. If you think you need a branch, the step is too big: split it.

## Reading and documenting come first
Every agent reads more than it thinks it needs: the whole of START_HERE, WORKFLOW, COMMUNICATION, RELEASES, the step, and the last 30 lines of LOG.md. Every agent documents more than it thinks it needs: what it read, what it changed, why, and what it checked. There is no such thing as too much reading or too much writing down.

## Small steps, small commits
- One step in the backlog is one commit (sometimes two: the work, then the log line and status update).
- A step is done in full: all its reading, documenting and checking included. If a step is getting big or hard to follow, stop and split it: add `a`, `b` sub-steps in `backlog/BACKLOG.md`, log the split, and commit it.
- Push after every step. Never sit on unpushed work for more than one step.

## Order of work
- Steps are ordered. Do them top to bottom.
- A **phase** is a big chunk (for example Phase 1 — Pilot data).
- A **subphase** is a group inside a phase (for example 1.3 — Extract).
- A **step** is one job with one check (for example 1.3.2 — Extract roads).
- A **gate** is the last step of a phase. The gate says "the phase works". Nothing in the next phase starts before the gate is ticked.

## Never break main
- `tools/ready.sh` runs the checks everyone relies on. It must pass before every push.
- If `main` is broken by someone else's commit, the first person to notice fixes it before doing anything else, and logs it: `tools/log.sh FIX main "<what broke and how it was fixed>"`.
- If you break `main` yourself, revert your own commit (`git revert <sha>`) rather than hiding it.

## Communication
Read `docs/COMMUNICATION.md`. The short version:
- `docs/LOG.md`: every step start, finish, block and fix. Append only.
- `docs/STATUS.md`: where we are right now. Rewritten by whoever finishes a step.
- GitHub issues: blockers and decisions that need the owner.
- Commit messages: `<step-id>: <what>`.

## Conflicts
- Run `git pull --rebase origin main` before you push.
- If `docs/LOG.md` or `docs/STATUS.md` conflicts, keep both sides' lines. These files are append-friendly on purpose.
- If code conflicts, stop. Log it. Do not overwrite someone else's work.

## Decisions
- Small decisions (names, folder layout, values inside a step) are made by the agent doing the step and written in the step's log line.
- Big decisions (scope, region, technique choice, anything that changes a phase) go to `docs/DECISIONS.md` as a new D-number, and to an issue labelled `decision` for the owner.

## Viewable output
Anything viewable is released as a preview. See `docs/RELEASES.md`. A viewable step is not finished until its preview is published or logged as "preview pending".

## Things that are not allowed
- Forecasts of any kind. Write what is done, what is next, and what is blocked.
- Editing `docs/LOG.md` except by appending.
- Deleting another agent's log lines.
- Silent scope changes. Log them and write a decision.
