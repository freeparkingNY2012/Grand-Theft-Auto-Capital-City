# Communication

GitHub is the only channel. Everything an agent needs to know is in the repo or in an issue. If it is not written down, it did not happen.

## The four places
| Place | What goes there | Who writes | How often |
|---|---|---|---|
| `docs/LOG.md` | One line per step start, step done, block, fix, decision pointer | every agent | every step, twice |
| `docs/STATUS.md` | Current phase, current step, last 3 done, next step, open blockers | agent finishing a step | every step |
| GitHub issues | Blockers and decisions the owner must make | any agent | when needed |
| Commit messages | `<step-id>: <what>` | every agent | every commit |

## The log line format
`tools/log.sh <KIND> <step-id> "<message>"`. Kinds:
- `START`: "I am starting this step now."
- `DONE`: "This step is finished. Proof: <short proof>, and whether it was run this session." Never write DONE for a check you did not run.
- `BLOCKED`: "I cannot finish this. Reason: <reason>. Issue: <link>."
- `FIX`: "I fixed something broken on main. What: <what>."
- `NOTE`: "Something you should know that is not a step." (use sparingly)
- `DECISION`: "A decision was made. See D-<number>."

Example lines:
```
2026-01-03 14:02 UTC | START | 1.3.2 | extracting roads for the pilot box
2026-01-03 14:09 UTC | DONE  | 1.3.2 | data/clean/roads.geojson has 412 features
```
(The example timestamps are just examples. Real lines come from `tools/log.sh`.)

## The status file
`docs/STATUS.md` always has these five lines, updated by the agent who finishes a step:
- Phase:
- Last done step:
- Next step:
- Blockers:
- Latest preview release:

## Claims
A `START` line is a claim. Push it before you begin work. See the claim rule in `docs/START_HERE.md`.

## Asking the owner
Open an issue. Use the `blocker` or `decision` template. Write:
1. What you were doing (step ID).
2. What you tried.
3. The exact question, with two or three options and what you recommend.
Then log `BLOCKED` with the issue link and move to a step that does not depend on it.

## Checking the room
At the start of every session, read the last 30 lines of `docs/LOG.md` and `docs/STATUS.md`. If the last line says `START` for a step with no `DONE` after it, and that was not you, ask in an issue before touching that step.

## Rules for writing
- Short. One line per event.
- Plain words. Say "file" not "artifact". Say "run" not "invoke".
- No forecasts of any kind. No "soon", "next", "later". Write what is done and what the next step is, by its step ID.
