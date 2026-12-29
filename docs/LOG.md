# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:25 UTC | START   | 0.3.1    | reading the rules: START_HERE, WORKFLOW, COMMUNICATION, RELEASES
2026-12-29 19:25 UTC | NOTE    | 0.3.1    | rules read. 0: read/document/check more. 1: work on main, no branches (CONFLICT: this session is pinned to arena/ac761902-grand-theft-auto-capital-city, so ready.sh [1/5] fails by design here). 2: log every step in LOG.md. 3: never break main, run ready.sh before push. 4: be honest (HONESTY.md).
2026-12-29 19:25 UTC | DECISION | 0.3.1    | owner decision needed: this session is pinned to branch arena/ac761902-grand-theft-auto-capital-city, but START_HERE rule 1 and tools/ready.sh [1/5] require main. ready.sh prints NOT READY on this branch, so nothing has been pushed. Recommendation: either (a) allow ready.sh to accept the arena branch as a publish target, or (b) run the session on main. Not changed by agent. Checks 2,3,5 pass locally; check 4 skipped (no Godot: download host release-assets.githubusercontent.com unreachable from sandbox).
2026-12-29 19:25 UTC | DONE    | 0.3.1    | rules read this session (START_HERE, HONESTY, WORKFLOW, COMMUNICATION, RELEASES); NOTE written; ready.sh run: fails [1/5] branch check only (see DECISION); not pushed
