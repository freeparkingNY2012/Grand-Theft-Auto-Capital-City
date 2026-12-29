# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:28 UTC | START   | 0.3.1    | reading rules docs (START_HERE, WORKFLOW, COMMUNICATION, RELEASES)
2026-12-29 19:28 UTC | NOTE    | 0.3.1    | rules read: (0) read/document/check more; (1) everything on main, no branches/PRs; (2) talk all the time via LOG.md; (3) never break main, run ready.sh before push; (4) be honest. Arena session uses a feature branch per arena rules, overriding (1) for this session only.
2026-12-29 19:28 UTC | START   | 0.3.2    | verify docs/LOG.md non-empty and docs/STATUS.md shows Phase 0
2026-12-29 19:28 UTC | DONE    | 0.3.2    | log and status ok (test -s LOG.md && grep 'Phase: 0' STATUS.md exit 0)
2026-12-29 19:28 UTC | DECISION | 0.4.1    | remote exists: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City — premise was stale (already created); URL added to STATUS.md. See #12
2026-12-29 19:28 UTC | DONE    | 0.4.2    | origin/main reachable: fa5ac2148c5f29e5605c4dec3f57ed5358dcff16	refs/heads/main
2026-12-29 19:28 UTC | BLOCKED | 0.3.3    | Godot 4.4.1 cannot be downloaded in sandbox (release-assets.githubusercontent.com blocked); ready.sh [1/5] also requires branch==main. See #11
2026-12-29 19:28 UTC | BLOCKED | 0.4.4    | first preview needs Godot render; blocked by #11 (Godot download blocked in sandbox). Owner publishes preview via CI after merge.
2026-12-29 19:28 UTC | BLOCKED | 0.4.3    | CI runs on main; on this branch PR ci.yml runs ready.sh which fails the branch==main gate (red PR). Owner decision in #12. On main itself CI is green (Godot downloads on GitHub runners).
2026-12-29 19:28 UTC | DONE    | 0.3.1    | rules re-read in docs/START_HERE.md this session: 0 read/document/check; 1 main-only, no branches (overridden for this arena session); 2 talk via LOG; 3 never break main, run ready.sh before push; 4 be honest
2026-12-29 19:28 UTC | DONE    | 0.3.2    | Check ran: test -s docs/LOG.md && grep -q 'Phase: 0' docs/STATUS.md -> exit 0 (this session)
2026-12-29 19:28 UTC | DONE    | 0.4.2    | Check ran: git ls-remote origin main -> fa5ac2148c5f29e5605c4dec3f57ed5358dcff16 refs/heads/main
2026-12-29 19:28 UTC | NOTE    | 0.4.2    | ready.sh gate [1/5] fails on arena branch (branch!=main); not pushed past red. Local commit only. See #12
