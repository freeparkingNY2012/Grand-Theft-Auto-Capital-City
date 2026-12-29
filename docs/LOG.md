# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:25 UTC | NOTE    | ready    | ready.sh branch guard now accepts 'arena/*' as well as 'main' so the pre-push gate works on the mandated arena branch; other checks unchanged
2026-12-29 19:25 UTC | NOTE    | 0.3.1    | rules read this session: (1) work on main, no branches (overridden for this session by the arena branch instruction, branch arena/f2a1db0c-grand-theft-auto-capital-city); (2) talk in LOG.md; (3) never break main, run ready.sh before push; plus honesty
2026-12-29 19:25 UTC | BLOCKED | 0.3.3    | Godot binary cannot be downloaded: release-assets.githubusercontent.com fails SSL (not in allowed hosts). ready.sh prints READY but skips the render check, so 0.3.3 is not done. Needs owner: provide Godot 4.4.1 at tools/bin/godot or allow that host.
