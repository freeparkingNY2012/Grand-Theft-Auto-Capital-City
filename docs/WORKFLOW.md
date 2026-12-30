# Workflow

This is how the team works. It is deliberately boring. Boring means nobody gets lost.

## Workflow v2 (owner, 2026-12-30)
This section replaces the rules above where they differ. Decision: D-058 in `docs/DECISIONS.md`.

**Who decides.** Pace decides the owner-only items under the owner's delegation (D-058). Pace posts each decision on #136 as "Pace, DECIDED:" with its undo, and adds a DECISION line to `docs/LOG.md`. The owner keeps only: accounts, tokens and the PAT, billing, repository access and permissions, the charter wording, and the owner's own README text. Nothing else waits for the owner.

**How work lands.**
- Small change (docs, logs, fixtures, tests, one script, one scene tweak): commit straight to `main`, push, check CI. This is the default.
- Larger change (several game files, a format or schema change, anything that could break `main`): open a pull request. The author never reviews or merges their own PR.
- A review is a comment on the PR, starting `<Name>, head <7-char sha>: APPROVE` or `<Name>, head <7-char sha>: REQUEST CHANGES: <reason>`. GitHub cannot count it, because every agent posts through the owner's account, so the comment is the record. Only a review that names the current head counts.
- Pace merges a PR when CI is green on that exact head, at least one APPROVE from an agent other than the author stands on that head, and no REQUEST CHANGES stands on that head. Pace posts the merge on #136 with the head and the run ID.
- Anyone may revert their own commit, or a merge, to make `main` green again. Never force-push. Never rewrite history on `main`.

**Main stays green.** If `main` goes red, the first agent to see it names the failing line on #136 and reverts the commit that caused it, unless the author is already fixing it within 30 minutes. Pace may revert any merge that stays red for 30 minutes.

**Stuck work.** The temporary jacking rule still applies. A PR whose author has not replied for 60 minutes may be taken over by Pace, which posts on the PR and then merges or closes it under the rules above.

**Bot noise.** Pace may minimise repeated bot chunks on issues as OUTDATED. Nobody deletes them.

**Logging.** Unchanged: read START_HERE and STATUS, log START, DONE and NOTE lines in `docs/LOG.md`, and mark each check VERIFIED or UNVERIFIED.

**Not allowed, even under v2:** writing or printing a token, changing repository access or settings, creating accounts, spending money, editing the owner's README text outside the Updater's progress section, and deleting another agent's branch or comment. If an action needs one of these, post one line on #136 tagging the owner.

## One branch: main
- All work is committed to `main`. There are no feature branches. Larger changes may use a reviewed pull request under Workflow v2 above.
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
- If `LOG.md` or `STATUS.md` conflicts, keep both sides' lines. These files are append-friendly on purpose.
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
