# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:22 UTC | START   | 0.3.1    | read START_HERE/WORKFLOW/COMMUNICATION/RELEASES in order this session (START_HERE twice); will state rules and write NOTE; restore exec bits on tools/*.sh (100644 prevented running documented commands)
2026-12-29 19:23 UTC | NOTE    | 0.3.1    | rules read this session: (0) read/document/check more than seems needed, every step starts reading and ends with a written record; (1) everything happens on main, no branches or PRs in repo docs - exception this Arena session is pinned to arena/e756ba5c-grand-theft-auto-capital-city and must push only there; (2) talk all the time - START line in docs/LOG.md before a step and another when finished, STATUS kept current; (3) never break main - tools/ready.sh must print READY before every push; (4) be honest - report only what was run/seen this session, label the rest unverified per docs/HONESTY.md
2026-12-29 19:23 UTC | START   | 0.3.2    | open LOG and STATUS, run Check exactly as written
2026-12-29 19:23 UTC | DONE    | 0.3.2    | log and status ok - test -s docs/LOG.md && grep -q Phase:0 docs/STATUS.md exited 0 this session; STATUS shows Phase 0 and next step 0.3.2
2026-12-29 19:23 UTC | START   | 0.3.3    | run GODOT=tools/bin/godot tools/ready.sh exactly as written; probe get_godot/doctor first per routine if godot missing
2026-12-29 19:23 UTC | BLOCKED | 0.3.3    | GODOT=tools/bin/godot tools/ready.sh exited 1 this session: NOT READY you are not on main (ready.sh [1/5] vs Arena pinned arena/e756ba5c branch); tools/get_godot.sh exited 35 curl SSL to release-assets.githubusercontent.com and tools/doctor.sh exited 2 (Godot+xvfb-run missing) this session so rendering unverified; sub-checks bash-n and dup-ids passed manually. Issues: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/1 and https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/3
2026-12-29 19:23 UTC | NOTE    | 0.3.3    | PR opened this session: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/pull/9 (base main, head arena/e756ba5c-grand-theft-auto-capital-city); 0.3.3 remains BLOCKED and unticked pending owner decision on issue #1
