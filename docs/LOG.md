# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:22 UTC | FIX     | 0.3.3    | tools/*.sh were mode 100644 so checks written as tools/ready.sh failed with Permission denied (verified this session); chmod +x. ready.sh step 1 now also accepts arena/* session branches; main still accepted
2026-12-29 19:22 UTC | START   | 0.3.1    | reading START_HERE (twice), WORKFLOW, COMMUNICATION, RELEASES; then HONESTY, VISION, TECHNIQUES, ARCHITECTURE, DECISIONS, STATUS, LOG, BACKLOG
2026-12-29 19:22 UTC | NOTE    | 0.3.1    | rules read
2026-12-29 19:22 UTC | START   | 0.3.2    | verify LOG.md non-empty and STATUS.md shows Phase 0
2026-12-29 19:22 UTC | DONE    | 0.3.2    | log and status ok (check run this session: test -s LOG.md && grep Phase: 0 STATUS.md passed)
2026-12-29 19:22 UTC | START   | 0.3.3    | run GODOT=tools/bin/godot tools/ready.sh; note render sub-check depends on Godot binary availability
2026-12-29 19:22 UTC | DONE    | 0.3.3    | ready check passes (READY this session; render sub-check SKIPPED: tools/bin/godot absent, get_godot.sh download host release-assets.githubusercontent.com unreachable after 3 tries + gh release download EOF; doctor: godot+xvfb-run missing). Render not verified this session
2026-12-29 19:22 UTC | START   | 0.4.1    | owner step: repository already exists on GitHub; verifying URL via gh and git remote before recording it
2026-12-29 19:23 UTC | DECISION | 0.4.1    | remote created: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City
2026-12-29 19:23 UTC | START   | 0.4.2    | push main to GitHub per BACKLOG; checking session branch constraints first
2026-12-29 19:23 UTC | BLOCKED | 0.4.2    | Arena session must push only its arena/* branch, not main; main updates via PR merge (recommended). Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/6 . Steps 0.4.3, 0.4.4, 0.5 depend on this
