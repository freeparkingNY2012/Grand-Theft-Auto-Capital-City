# Status

- Phase: 2 closed on the session branch (DCP1 is written, tested in Python, read in Godot, and the two readers agree on the runner); Phase 3 — the offline compiler — is next
- Last done step: 2.7 PHASE 2 GATE
- Next step: 3.1.1 (`config/fusion.yaml`), which needs no data. 1.2.2 (the local extract download) is still the only unticked step in the project and is still blocked by the sandbox network (issue #4); the pipeline that uses the extract runs on a runner (D-012)
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU. A step only the owner can finish is marked `pending merge` by D-014; it must not hold up the next phase. A Check that needs an engine can still be run: `ci.yml` runs it on a runner and puts the verdict in a check-run annotation (`docs/RENDER_CHECK.md`)
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main); everything in this session is on PR #14, open
- Blockers: 1.2.2 (issue #4, sandbox network); local Godot and xvfb (issues #3, #11) — worked around for 2.5.2 and 2.6.1 by running them in CI, not solved
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-12 (pilot map data)
