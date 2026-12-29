# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:25 UTC | START   | 0.3.1    | reading START_HERE, WORKFLOW, COMMUNICATION, RELEASES this session; will state the three START_HERE rules
2026-12-29 19:26 UTC | NOTE    | 0.3.1    | rules read: (1) everything happens on main, no branches, commit and push straight to main; (2) talk all the time, log a line before and after every step and when stuck; (3) never break main, run tools/ready.sh before every push and don't push if it fails. START_HERE also lists rules 0 (read/document/check more) and 4 (be honest).
2026-12-29 19:26 UTC | DONE    | 0.3.2    | log and status ok
2026-12-29 19:26 UTC | START   | 0.3.3    | running the ready check (GODOT=tools/bin/godot tools/ready.sh)
2026-12-29 19:28 UTC | BLOCKED | 0.3.3    | ready.sh [1/5] requires branch main; arena override pins this session to arena/3fe95c3a and forbids switching to or pushing main. Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/1
