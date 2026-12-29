# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:21 UTC | FIX     | main     | tools/*.sh were committed without the exec bit, so every documented command failed with Permission denied; chmod +x added in the index
2026-12-29 19:21 UTC | START   | 0.3.1    | reading START_HERE, WORKFLOW, COMMUNICATION, RELEASES, then HONESTY/VISION/TECHNIQUES/ARCHITECTURE/DECISIONS/STATUS/LOG
2026-12-29 19:22 UTC | NOTE    | 0.3.1    | read in full this session: START_HERE (rules: everything on one branch, talk in LOG.md constantly, never break the build, be honest), HONESTY, WORKFLOW, COMMUNICATION, RELEASES, VISION, TECHNIQUES, ARCHITECTURE, DECISIONS, STATUS, last LOG lines, whole BACKLOG
2026-12-29 19:22 UTC | DONE    | 0.3.1    | read START_HERE, HONESTY, WORKFLOW, COMMUNICATION, RELEASES, VISION, TECHNIQUES, ARCHITECTURE, DECISIONS, STATUS, LOG tail, BACKLOG in this session; the three rules in START_HERE: everything on one branch, talk in the log constantly, never break main (ready.sh before every push) - and honesty/verify-everything from HONESTY
2026-12-29 19:22 UTC | START   | 0.3.2    | confirming LOG.md is non-empty and STATUS.md shows Phase 0, then updating STATUS with the steps finished this session
2026-12-29 19:22 UTC | DONE    | 0.3.2    | ran the step check this session: test -s docs/LOG.md && grep -q 'Phase: 0' docs/STATUS.md exited 0; STATUS.md rewritten with last done, next step, blockers and the remote URL
2026-12-29 19:22 UTC | BLOCKED | 0.3.3    | ran GODOT=tools/bin/godot tools/ready.sh this session: it stops at [1/5] 'NOT READY: you are not on main' (this session is pinned to arena/baea7b5e-...); ready.sh's other gates were run by hand and pass except the render gate (no Godot, no xvfb in sandbox). Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/1
2026-12-29 19:22 UTC | DONE    | 0.4.1    | verified, not created by me: gh repo view reports https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (private, default branch main); URL recorded in docs/STATUS.md. No owner action needed - the repo predates these rules
2026-12-29 19:22 UTC | DONE    | 0.4.2    | ran the check this session: git ls-remote origin main printed 83b7f59a5c019b3475b7496bd5e0aefb77cd1d0f refs/heads/main
2026-12-29 19:23 UTC | START   | 0.4.2a   | writing .github/workflows/ci.yml and preview-release.yml (the repo has no .github at all); ci must go green on this branch's push
2026-12-29 19:28 UTC | DONE    | 0.4.2a   | ci green on this branch: run 52596462102 https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52596462102 (final job in 36s), artifact preview-pngs 96080 bytes. The frame came back through the check-run API and I opened it: grey/beige and tan boxes on a flat ground plane, pale blue-grey sky, no visible cast shadows. docs/RENDER_CHECK.md says how. 0.2.1-0.2.3 re-verified the same way this session.
2026-12-29 19:29 UTC | START   | 0.4.2b   | adding the blocker/decision issue templates the docs reference, the labels they use, and a ready.sh job for main in ci.yml
2026-12-29 19:30 UTC | NOTE    | 0.4.2b   | step is half done on purpose and left unticked: .github/ISSUE_TEMPLATE/{blocker,decision}.yml added, blocker/decision labels created and applied to #1-#3, and a ready job added to ci.yml that runs tools/ready.sh on main only. Its check was run (templates and ready job present) and the ready job reports 'skipped' on the branch push; the half that needs main (the job actually running ready.sh there) cannot be seen until the PR merges
2026-12-29 19:30 UTC | NOTE    | 0.4.2a   | added after the tick: tools/tests/test_png_tools.py (7 tests, python3 -m unittest discover -s tools/tests -> OK this session), wired into ci.yml, and a ResourceWarning cleanup in png_thumb.py
