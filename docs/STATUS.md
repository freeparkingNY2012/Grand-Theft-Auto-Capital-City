- Phase: 4 complete — PHASE 4 GATE (4.6) passed this session. Phases 1 (1.5), 2 (2.7), 3 (3.6) and 4 (4.6) are all ticked. Phase 5 (terrain and water) is not broken down in backlog/BACKLOG.md yet; writing that breakdown is the next work, per the backlog's own note that a phase is written when the phase before it passes its gate.
- Last done steps: 4.6.1 (streamed city published) and 4.6 (PHASE 4 GATE). Earlier this session: 3.5.2 (pack picture), 3.6 (PHASE 3 GATE), 2.1.1-2.7 (adopted onto the main line, then superseded by PR #9's identical copies, D-030/D-031).
- Next step: write the Phase 5 breakdown in `backlog/BACKLOG.md` (terrain and water, subphases, steps, checks) — the backlog has no Phase 5 step to take yet.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main). PR #43 (`arena/b5a81c9e`) carries the 3.5.2 runner pipeline (D-037 after merge with main; earlier D-035/D-036) onto main.

# Status

- Phase: 4 — Streaming and the first real city. Phase 0, 1, 2 and 3 gates are ticked (0.5, 1.5, 2.7, 3.6).
- Last done step: 4.3.1 (runner PASS after the fix below), 4.2.1 and 4.1.1 (runner PASS), 4.4.1 (runner PASS on `main`'s `ci` step), 3.6 (phase 3 gate), 1.5 (phase 1 gate), 1.2.2 (D-021).
- In progress: 4.4.2 — the geometry is on `main`; this branch adds the `buildings.png` capture and a way to look at it (`tools/data/post_png.py`).
- Next step: 4.5.1 (frame time), then 4.6.1 and the phase 4 gate.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)

## Blockers (exact, this session)

1. **Local render impossible.** `tools/get_godot.sh` fails on the asset host, so there is no `tools/bin/godot`, no display and no GPU here; `tools/ready.sh` skips its render sub-check. Every Godot check runs on a runner and is read through check-run annotations (D-012, D-017).
2. **CI logs, artifacts and release assets are unreadable from here.** Results come back through `api.github.com`: check-run annotations, release bodies, PR comments. `tools/data/post_png.py` uses that last channel to bring a rendered PNG back as base64 text, which is how renders are now judged from a session.
3. **The data host is unreachable.** `download.geofabrik.de` returns 000; step 1.2.2 is closed on the runner's measurement (D-021).

## Pending, needs the platform

Nothing that the owner must do on GitHub: sessions own merges. Two platform asks are recorded so they are not lost: allow-list `download.geofabrik.de`, `release-assets.githubusercontent.com` and the Actions artifact host; and a GPU or a display on the machine that runs `tools/ready.sh` so Forward+ look decisions (D-010) can be judged rather than smoke-tested.
>>>>>>> origin/main
