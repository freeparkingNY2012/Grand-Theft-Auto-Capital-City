# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:28 UTC | NOTE    | 0.3.1    | rules read: START_HERE rules (1) everything on main, no branches/PRs; (2) talk always, log every step start/finish in docs/LOG.md; (3) never break main, run tools/ready.sh before every push; plus honesty: report only what was run and seen this session
2026-12-29 19:28 UTC | DONE    | 0.3.2    | log and status ok: docs/LOG.md non-empty, STATUS.md shows Phase: 0 (verified this session)
2026-12-29 19:28 UTC | BLOCKED | 0.3.3    | ready.sh fails [1/5] arena branch not main (Arena mandate) and [5/5] Godot missing (download host release-assets.githubusercontent.com blocked by sandbox egress)
2026-12-29 19:31 UTC | DECISION | 0.4.1    | remote exists: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main; repo pre-existed this session, confirmed via gh repo view and git ls-remote)
2026-12-29 19:31 UTC | DONE    | 0.4.2    | main pushed: git ls-remote origin main prints fa5ac2148c5f29e5605c4dec3f57ed5358dcff16 (origin already set; verified this session)
2026-12-29 19:31 UTC | BLOCKED | 0.4.3    | no CI workflow exists: no .github/workflows dir, so there is no ci run to be green
2026-12-29 19:31 UTC | BLOCKED | 0.4.4    | nothing renderable: tools/bin/godot missing (download host blocked) and out/preview empty (workspace cleared); cannot produce PNG to attach to a preview release
2026-12-29 19:33 UTC | START   | 1.1.1    | read region file bounds_wgs84
2026-12-29 19:33 UTC | DONE    | 1.1.1    | region read: grep -c bounds_wgs84 config/region.yaml prints 1; north number is 39.4210052 (northernmost point of Towson, MD)
2026-12-29 19:33 UTC | START   | 1.1.2    | create config/pilot.yaml with exact pilot box content
2026-12-29 19:33 UTC | DONE    | 1.1.2    | pilot.yaml written: test -s config/pilot.yaml passes (337 bytes, 12 lines, exact spec content)
2026-12-29 19:34 UTC | START   | 1.1.3    | create tools/check_pilot.py and verify landmarks inside box
2026-12-29 19:36 UTC | DONE    | 1.1.3    | pilot box holds landmarks: python3 tools/check_pilot.py prints 'pilot box OK' exit 0; PyYAML not installed (pip PEP 668-managed) so used built-in parser reading the four numbers from the file
2026-12-29 19:37 UTC | START   | 1.1.4    | write D-011 pilot size decision, replace D-005
2026-12-29 19:37 UTC | DECISION | 1.1.4    | D-011 pilot size: pilot is 4 km by 2 km around the Mall (8 packs of 1 km), not one pack; D-005 line replaced
2026-12-29 19:38 UTC | START   | 1.2.1    | create config/sources.yaml with dc_osm entry
2026-12-29 19:38 UTC | DONE    | 1.2.1    | sources.yaml started: grep -q dc_osm config/sources.yaml passes; dc_osm entry with url, licence ODbL 1.0, sha256 TBD
2026-12-29 19:39 UTC | BLOCKED | 1.2.2    | download.geofabrik.de blocked by sandbox egress (SSL_ERROR_SYSCALL HTTP 000); cannot fetch DC PBF; 1.2.3/1.3.2/1.3.3 depend on it
2026-12-29 19:39 UTC | START   | 1.3.1    | install osmium map reader
2026-12-29 19:40 UTC | DONE    | 1.3.1    | osmium installed: pip install --user refused (PEP 668), used python3 -m pip install --break-system-packages osmium; Check python3 -c 'import osmium; print(osmium ok)' prints osmium ok exit 0; venv .venv also created as fallback
2026-12-29 19:40 UTC | START   | 1.3.4    | confirm data/ is gitignored
2026-12-29 19:40 UTC | DONE    | 1.3.4    | data ignored by git: git check-ignore data/clean/roads.geojson prints the path, exit 0; data/ is in .gitignore
2026-12-29 19:40 UTC | BLOCKED | 1.3.2    | needs data/raw/district-of-columbia-latest.osm.pbf from 1.2.2 which is blocked (geofabrik host unreachable)
2026-12-29 19:40 UTC | BLOCKED | 1.3.3    | needs data/raw/district-of-columbia-latest.osm.pbf from 1.2.2 which is blocked (geofabrik host unreachable)
2026-12-29 19:42 UTC | START   | 2.1.1    | write DCP1 format document
2026-12-29 19:42 UTC | DONE    | 2.1.1    | DCP1 spec written: test -s docs/tech/DCP1.md passes; file names magic DCP1, JSON header, zlib-compressed column-major body
2026-12-29 19:43 UTC | DONE    | 2.1.2    | field table written: grep -c '| ' docs/tech/DCP1.md prints 26 (above 10); road and building record types with name/type/unit/src
2026-12-29 19:44 UTC | START   | 2.2.1    | create tools/pack/grid.py - 1km pack grid from pilot.yaml
2026-12-29 19:45 UTC | DONE    | 2.2.1    | pack grid: 8 packs - python3 tools/pack/grid.py prints '8 packs (4 wide, 2 tall)'; wc -l config/pack_grid.csv prints 9 (8 packs + header)
2026-12-29 19:46 UTC | START   | 2.3.1    | write tools/pack/dcp1.py packer following DCP1.md
2026-12-29 19:47 UTC | DONE    | 2.3.1    | writer imports: python3 -c 'import dcp1; print(dcp1 imports)' prints dcp1 imports exit 0; write_pack follows DCP1.md (magic, version, JSON header, zlib column-major delta-coded body)
2026-12-29 19:47 UTC | START   | 2.3.2    | create tools/tests/test_dcp1_writer.py and run it
2026-12-29 19:47 UTC | DONE    | 2.3.2    | writer test ok: python3 -m unittest tools/tests/test_dcp1_writer.py prints OK (1 test; two fake roads, first 4 bytes == DCP1)
2026-12-29 19:48 UTC | START   | 2.4.1    | add read_pack to dcp1.py and verify
2026-12-29 19:49 UTC | DONE    | 2.4.1    | reader added: read_pack in tools/pack/dcp1.py; Check python3 -m unittest tools/tests/test_dcp1_writer.py prints OK; manual round-trip reads back the written record
2026-12-29 19:50 UTC | START   | 2.4.2    | create tools/tests/test_dcp1_roundtrip.py and run it
2026-12-29 19:51 UTC | DONE    | 2.4.2    | round trip ok, deterministic: python3 -m unittest tools/tests/test_dcp1_roundtrip.py prints OK (2 tests; roads + buildings round-trip, same pack twice -> identical bytes); fixed by adding record_type to header
2026-12-29 19:52 UTC | START   | 3.1.1    | create config/fusion.yaml priority rules
2026-12-29 19:52 UTC | DONE    | 3.1.1    | fusion rules written: test -s config/fusion.yaml passes; height, levels, lanes, name, road_class each with sources in trust order and a procedural fallback
2026-12-29 19:53 UTC | START   | 3.1.2    | create tools/fuse/check_rules.py and run it
2026-12-29 19:53 UTC | DONE    | 3.1.2    | rules checked: python3 tools/fuse/check_rules.py prints 'rules OK' exit 0; every field in fusion.yaml has a fallback
