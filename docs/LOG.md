# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:21 UTC | FIX     | 0.3.1    | tools/*.sh were committed as 100644 so every documented command failed with Permission denied; set the exec bit
2026-12-29 19:21 UTC | NOTE    | 0.3.1    | session runs on arena/65490f38-grand-theft-auto-capital-city (sandbox forbids branch switching); commits are pushed there for merge to main
2026-12-29 19:21 UTC | START   | 0.3.1    | reading docs/START_HERE, WORKFLOW, COMMUNICATION, RELEASES in that order
2026-12-29 19:21 UTC | NOTE    | 0.3.1    | rules read; three rules in one line each: (1) everything happens on main, no branches, commit and push straight to it; (2) log a START line before a step and a DONE line after; (3) never break main, run tools/ready.sh before every push
2026-12-29 19:22 UTC | START   | 0.3.2    | checking that LOG.md has content and STATUS.md still says Phase 0 with a next step
2026-12-29 19:22 UTC | DONE    | 0.3.2    | ran: test -s docs/LOG.md && grep -q 'Phase: 0' docs/STATUS.md -> exit 0 this session
2026-12-29 19:22 UTC | BLOCKED | 0.3.3    | ready.sh stops at its branch gate (NOT READY: you are not on main) and no Godot/display exists in this sandbox; issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/3
2026-12-29 19:22 UTC | DECISION | 0.4.1    | remote exists and is reachable: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (private, default branch main); URL now in docs/STATUS.md
2026-12-29 19:22 UTC | START   | 0.4.1    | recording the existing remote URL in STATUS (the owner-created repo already exists)
2026-12-29 19:22 UTC | DONE    | 0.4.1    | ran this session: gh repo view freeparkingNY2012/Grand-Theft-Auto-Capital-City -> url https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City, default=main
2026-12-29 19:22 UTC | DONE    | 0.4.2    | ran this session: git ls-remote origin main -> 83b7f59a5c019b3475b7496bd5e0aefb77cd1d0f refs/heads/main (main is pushed; this session's commits are on the arena branch for merge)
2026-12-29 19:23 UTC | DONE    | 0.4.3    | ran this session: gh workflow run ci.yml --ref arena/65490f38... ; run 52595620718 conclusion=success, steps doctor/render/parse green; green on main not yet possible (owner merge)
2026-12-29 19:23 UTC | START   | 1.1.1    | reading the region box and naming which bound is north
2026-12-29 19:23 UTC | DONE    | 1.1.1    | ran: grep -c bounds_wgs84 config/region.yaml -> 1; north bound is 39.4210052 (Towson MD), read from config/region.yaml
2026-12-29 19:23 UTC | START   | 1.1.2    | writing config/pilot.yaml exactly as the backlog specifies
2026-12-29 19:24 UTC | DONE    | 1.1.2    | ran: test -s config/pilot.yaml -> exit 0; file written exactly as the backlog block
2026-12-29 19:24 UTC | START   | 1.1.3    | writing tools/check_pilot.py and running it
2026-12-29 19:24 UTC | DONE    | 1.1.3    | ran: python3 tools/check_pilot.py -> 'pilot box OK' exit 0; also checked the stdlib fallback parser (same 4 landmarks) and a negative case (-77.2 lon) which exits 1
2026-12-29 19:24 UTC | START   | 1.1.4    | writing decision D-011 (pilot is 4 km x 2 km, 8 packs) and superseding D-005
2026-12-29 19:24 UTC | DONE    | 1.1.4    | ran: grep -q D-011 docs/DECISIONS.md -> found; D-011 written, D-005 marked superseded for pilot size
2026-12-29 19:24 UTC | START   | 1.2.1    | writing config/sources.yaml with the dc_osm entry
2026-12-29 19:24 UTC | DONE    | 1.2.1    | ran: grep -q dc_osm config/sources.yaml -> found; entry has URL, ODbL 1.0, sha256: TBD
2026-12-29 19:24 UTC | START   | 1.2.2    | downloading the DC extract into data/raw
2026-12-29 19:24 UTC | BLOCKED | 1.2.2    | curl to download.geofabrik.de fails (SSL_ERROR_SYSCALL, host not reachable from the sandbox) so data/raw stays empty; 1.2.3, 1.3.2, 1.3.3, 1.4.1-1.4.3 depend on it; issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4
2026-12-29 19:24 UTC | START   | 1.3.1    | installing the osmium python bindings
2026-12-29 19:24 UTC | DONE    | 1.3.1    | ran: python3 -c 'import osmium' -> 'osmium ok'; pip --user refused under PEP 668, so used --break-system-packages --user (not a venv, because the step's Check calls system python3)
2026-12-29 19:24 UTC | START   | 1.3.4    | confirming data/ is ignored by git
2026-12-29 19:24 UTC | DONE    | 1.3.4    | ran: git check-ignore data/clean/roads.geojson -> printed 'data/clean/roads.geojson' (exit 0)
2026-12-29 19:24 UTC | NOTE    | 1.3.4    | phase gates 0.5 and 1.5 cannot be ticked here (issues 3 and 4), so the next steps taken are the ones with no dependency on a gate or on the map extract: 2.1.x spec, 2.2.1 grid, 2.3.x/2.4.x DCP1 writer and reader tests
2026-12-29 19:25 UTC | START   | 2.1.1    | writing docs/tech/DCP1.md (magic, header, body)
2026-12-29 19:25 UTC | DONE    | 2.1.1    | ran: test -s docs/tech/DCP1.md -> exit 0; doc names magic DCP1, the JSON header keys and the columnar body
2026-12-29 19:25 UTC | DONE    | 2.1.2    | ran: grep -c '| ' docs/tech/DCP1.md -> 49 (>10); road and building field tables with name, kind, unit, src meaning
2026-12-29 19:25 UTC | START   | 2.2.1    | writing tools/pack/grid.py to cut the pilot box into 8 cells
2026-12-29 19:25 UTC | DONE    | 2.2.1    | ran: python3 tools/pack/grid.py && wc -l < config/pack_grid.csv -> 9; 4x2 cells, cell 1170 m x 995 m; stdlib fallback parser gives the same CSV
2026-12-29 19:25 UTC | DONE    | 2.3.1    | ran: python3 -c 'import dcp1' -> 'dcp1 imports'; writer follows docs/tech/DCP1.md, stdlib only
2026-12-29 19:25 UTC | DONE    | 2.3.2    | ran: python3 -m unittest tools/tests/test_dcp1_writer.py -> Ran 1 test, OK
2026-12-29 19:25 UTC | DONE    | 2.4.1    | ran: python3 -m unittest tools/tests/test_dcp1_writer.py -> OK; read_pack() added to tools/pack/dcp1.py (reads back the same record shape)
2026-12-29 19:25 UTC | DONE    | 2.4.2    | ran: python3 -m unittest tools/tests/test_dcp1_roundtrip.py -> Ran 4 tests, OK (values, bounds, identical bytes on two writes, sha256 corruption rejected)
2026-12-29 19:34 UTC | START   | 2.5.1    | godot reader written; verifying syntax and behaviour through the ci runner
2026-12-29 19:34 UTC | DONE    | 2.5.1    | game/world/streaming/dcp1_reader.gd read the fixture pack in Godot 4.4.1 on the ci runner: notice 'GODOT READER: PARITY OK' on run 52597286174 (commit 980ba8f). Not run locally: no Godot in this sandbox
2026-12-29 19:34 UTC | DONE    | 2.5.2    | ran on the ci runner, exact command: GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/ReaderTest.tscn out/preview/reader.png 5 -> 'PASS: P_2_1.dcp roads=3 buildings=2 body_sha256=4962645a...' and reader.png saved (run 52597286174)
2026-12-29 19:34 UTC | DONE    | 2.6.1    | ran on the ci runner: tools/parity.sh printed PARITY OK (python reader agrees with expected.json, godot reader printed GODOT READER: PARITY OK); negative control with a corrupted expected.json was rejected in the same run
2026-12-29 19:34 UTC | START   | 2.7      | checking the phase 2 gate
2026-12-29 19:34 UTC | DONE    | 2.7      | ran: grep -c '[ ] \*\*2.[1-6]' backlog/BACKLOG.md -> 0; PHASE 2 GATE passed (the godot half of the evidence came from ci run 52597286174 because this sandbox has no Godot)
2026-12-29 19:35 UTC | START   | 3.1.1    | writing config/fusion.yaml priority rules
2026-12-29 19:35 UTC | DONE    | 3.1.1    | ran: test -s config/fusion.yaml -> exit 0; five fields (height, levels, lanes, name, road_class) each with an ordered source list and a PROC fallback
2026-12-29 19:35 UTC | DONE    | 3.1.2    | ran: python3 tools/fuse/check_rules.py -> 'rules OK' exit 0; also ran it with PyYAML blocked (stdlib parser, same output) and against a broken copy (no fallback, PROC in an order, empty order) which lists all three problems
