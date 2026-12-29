# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:22 UTC | START   | 0.3.1    | reading the rules (START_HERE, HONESTY, WORKFLOW, COMMUNICATION, RELEASES, VISION, TECHNIQUES, ARCHITECTURE, DECISIONS, BACKLOG). Working on branch arena/f0ca2010-grand-theft-auto-capital-city per session branch rule, not main
2026-12-29 19:23 UTC | NOTE    | 0.3.1    | rules read this session: START_HERE, HONESTY, WORKFLOW, COMMUNICATION, RELEASES, VISION, TECHNIQUES, ARCHITECTURE, DECISIONS, STATUS, LOG tail, BACKLOG. Three START_HERE rules in one line each: 0 read/document/check more; 1 everything on main (conflicts with session branch rule, branch rule followed); 2 talk via LOG; 3 never break main, run ready.sh; 4 be honest. Also 2 and 3 apply to the claim/log trail
2026-12-29 19:23 UTC | DONE    | 0.3.1    | rules read (checked this session by reading the files); 0.3.1 Check is MANUAL, done by agent
2026-12-29 19:23 UTC | DONE    | 0.3.2    | run this session: test -s docs/LOG.md && grep -q "Phase: 0" docs/STATUS.md -> exit 0
2026-12-29 19:23 UTC | BLOCKED | 0.3.3    | cannot run GODOT=tools/bin/godot tools/ready.sh to READY here. get_godot.sh fails (release-assets.githubusercontent.com SSL error, not on sandbox allowlist), no Godot binary, xvfb-run missing (not root), and ready.sh stops at [1/5] because session branch is not main. Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/3 (Godot) and /issues/6 (branch rule)
2026-12-29 19:23 UTC | NOTE    | 0.3.3    | session branch arena/f0ca2010-grand-theft-auto-capital-city; re-checked this session: get_godot.sh SSL error to release-assets.githubusercontent.com, no godot, xvfb-run missing. Re-verified the same blocker, see issue 3
