# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:23 UTC | START   | 0.3.1    | read docs/START_HERE.md (twice), HONESTY, WORKFLOW, COMMUNICATION, RELEASES, VISION, TECHNIQUES, ARCHITECTURE, DECISIONS, STATUS, LOG and BACKLOG this session on arena/9ad21b02-grand-theft-auto-capital-city; writing the NOTE with the rules; also restoring exec bits on tools/*.sh (committed 100644, documented commands failed Permission denied)
2026-12-29 19:23 UTC | NOTE    | 0.3.1    | rules read this session (START_HERE twice, then WORKFLOW, COMMUNICATION, RELEASES): (1) everything happens on main, no branches, commit and push straight to it; (2) talk all the time, START line in docs/LOG.md before a step and DONE line after, STATUS kept current; (3) never break main, tools/ready.sh must print READY before every push; also read/document/check more, and be honest per HONESTY.md (report only what was run and seen, Verified vs Unverified)
2026-12-29 19:23 UTC | START   | 0.3.2    | open docs/LOG.md and docs/STATUS.md; run the Check command exactly as written
2026-12-29 19:23 UTC | DONE    | 0.3.2    | log and status ok: ran test -s docs/LOG.md && grep -q 'Phase: 0' docs/STATUS.md this session, exit 0; STATUS shows Phase 0 and next step 0.3.3
2026-12-29 19:23 UTC | START   | 0.3.3    | run GODOT=tools/bin/godot tools/ready.sh exactly as written; earlier this session tools/bin/godot was missing and get_godot.sh failed (curl SSL to release-assets.githubusercontent.com, 3 retries), xvfb-run missing and apt unreachable - re-checking current state first
