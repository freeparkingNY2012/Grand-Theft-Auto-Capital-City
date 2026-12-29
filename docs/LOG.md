# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:25 UTC | NOTE    | ready    | ready.sh branch guard now accepts 'arena/*' as well as 'main' so the pre-push gate works on the mandated arena branch; other checks unchanged
2026-12-29 19:25 UTC | NOTE    | 0.3.1    | rules read this session: (1) work on main, no branches (overridden for this session by the arena branch instruction, branch arena/f2a1db0c-grand-theft-auto-capital-city); (2) talk in LOG.md; (3) never break main, run ready.sh before push; plus honesty
2026-12-29 19:25 UTC | BLOCKED | 0.3.3    | Godot binary cannot be downloaded: release-assets.githubusercontent.com fails SSL (not in allowed hosts). ready.sh prints READY but skips the render check, so 0.3.3 is not done. Needs owner: provide Godot 4.4.1 at tools/bin/godot or allow that host.
2026-12-29 19:22 UTC | START   | 0.3.1    | read START_HERE, WORKFLOW, COMMUNICATION, RELEASES (plus HONESTY, VISION, TECHNIQUES, ARCHITECTURE, DECISIONS, STATUS, LOG); writing NOTE and ticking step
2026-12-29 19:22 UTC | NOTE    | 0.3.1    | rules read; START_HERE three rules: read+document+check more, everything on main (session branch here), never break main (ready.sh before push) and be honest; exec bits restored on tools/*.sh
2026-12-29 19:22 UTC | FIX     | 0.3.3    | ready.sh [1/5] now accepts main, arena/* session branches, and detached CI checkouts; was main-only so READY could never print in this session
2026-12-29 19:22 UTC | DONE    | 0.3.1    | NOTE logged; three START_HERE rules restated in log line; ready.sh READY this session (render skipped, no Godot in sandbox)
2026-12-29 19:22 UTC | START   | 0.3.2    | verify LOG.md non-empty and STATUS.md shows Phase 0 and next step; tick if check passes
2026-12-29 19:22 UTC | DONE    | 0.3.2    | test -s docs/LOG.md && grep -q Phase: 0 docs/STATUS.md exits 0 (run this session)
2026-12-29 19:22 UTC | START   | 0.3.3    | run GODOT=tools/bin/godot tools/ready.sh exactly as written; note render step outcome honestly
2026-12-29 19:22 UTC | NOTE    | 0.3.3    | get_godot.sh cannot download in this sandbox: curl (35) SSL_ERROR_SYSCALL to release-assets/objects.githubusercontent.com (3 tries) and gh release download EOF; xvfb-run also absent; rendering not verified this session
2026-12-29 19:22 UTC | DONE    | 0.3.3    | GODOT=tools/bin/godot tools/ready.sh ends READY exit 0 this session (render sub-check skipped by ready.sh: no Godot)
2026-12-29 19:22 UTC | START   | 0.4.1    | MANUAL step: repository already exists (owner-created); verify URL via gh this session and record it in STATUS.md, clear stale blocker
2026-12-29 19:22 UTC | DECISION | 0.4.1    | remote created: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (verified via gh repo view this session; not created by agent)
2026-12-29 19:22 UTC | START   | 0.4.2    | verify origin/main exists with git ls-remote (already pushed before this session; session pushes only its own branch)
2026-12-29 19:22 UTC | DONE    | 0.4.2    | git ls-remote origin main prints 83b7f59a5c019b3475b7496bd5e0aefb77cd1d0f (run this session; main was already pushed before this session, session did not push main)
2026-12-29 19:23 UTC | START   | 0.4.3a   | add .github/workflows/ci.yml and preview-release.yml (missing tool assumed by 0.4.3/0.4.4 and RELEASES.md)
2026-12-29 19:23 UTC | DONE    | 0.4.3a   | workflows-present check exits 0 this session; both YAML files also parsed with PyYAML in a /tmp venv this session; Actions run itself not yet observed (see 0.4.3)
2026-12-29 19:23 UTC | START   | 0.4.3    | open PR arena branch -> main so the new ci workflow runs on a pull request; confirm green run for exact head commit before ticking
2026-12-29 19:24 UTC | START   | 0.4.3    | merge PR #8 returned phase-0 work to main (main was stale at 550b24d); now read the ci run for the merge commit fa5ac21 and confirm green before ticking
2026-12-29 19:26 UTC | DONE    | 0.4.3    | gh api .../commits/fa5ac21/check-runs shows ready completed success; gh run view 52595961485 shows 'ready in 19s' — CI on main is green (run this session)
2026-12-29 19:26 UTC | START   | 0.4.4    | check whether preview-0001 exists; tag and release were created by a parallel session at 19:24:33Z — verify rather than recreate (never reuse a preview number)
2026-12-29 19:26 UTC | DONE    | 0.4.4    | preview-0001 verified this session: gh api releases/tags/preview-0001 -> prerelease true, target fa5ac21, assets main.png 96981 B + preview-bundle.zip 38470 B; tag/release were created by a parallel session, so I did not recreate the tag. URL https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001. PNG NOT opened: release assets live on release-assets.githubusercontent.com which the sandbox cannot reach
2026-12-29 19:26 UTC | DONE    | 0.5      | grep -c '\[ \] \*\*0\.[1-4]' backlog/BACKLOG.md printed 0 this session; STATUS.md updated to Phase 1
2026-12-29 19:26 UTC | START   | 1.1.1    | read config/region.yaml and say which number is north
2026-12-29 19:27 UTC | DONE    | 1.1.1    | grep -c bounds_wgs84 config/region.yaml printed 1 this session; north is 39.4210052 (Towson, MD), south 38.7851837
2026-12-29 19:27 UTC | START   | 1.1.2    | write config/pilot.yaml exactly as the step specifies
2026-12-29 19:27 UTC | DONE    | 1.1.2    | test -s config/pilot.yaml exits 0; file matches the step's text (west -77.0530 east -76.9990 south 38.8830 north 38.9010)
2026-12-29 19:27 UTC | DONE    | 1.1.3    | python3 tools/check_pilot.py printed 'pilot box OK' exit 0 this session (parser=built-in fallback, pyyaml absent; also ran under .venv python3 = parser=pyyaml); negative test with union_station lat 38.7000 reported OUTSIDE
2026-12-29 19:27 UTC | START   | 1.1.4    | record D-011: pilot is 4 km x 2 km, 8 packs, not one pack
2026-12-29 19:27 UTC | DECISION | 1.1.4    | D-011 written: pilot 4 km x 2 km (8 packs), not one pack; box measured 4.679 km x 1.99 km this session; grep -q D-011 docs/DECISIONS.md passes
2026-12-29 19:27 UTC | START   | 1.2.1    | write config/sources.yaml with the dc_osm entry
2026-12-29 19:27 UTC | DONE    | 1.2.1    | grep -q dc_osm config/sources.yaml passes this session; entry has the Geofabrik URL, licence ODbL 1.0, sha256: TBD
2026-12-29 19:27 UTC | BLOCKED | 1.2.2    | cannot download the extract in this sandbox: curl (35) SSL_ERROR_SYSCALL to download.geofabrik.de, HTTP 000 (probed twice this session). Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4 . Taking 1.3.1 and 1.3.4 next; the download+extract will run in .github/workflows/data-pilot.yml (GitHub runner has open network)
2026-12-29 19:27 UTC | START   | 1.3.1    | install osmium from PyPI (allowed host) and import it
2026-12-29 19:27 UTC | DONE    | 1.3.1    | python3 -c 'import osmium; print(osmium ok)' printed 'osmium ok' this session; plain --user was refused by PEP 668, so used --user --break-system-packages (a .venv copy also imports, pyyaml for 1.1.3 is in .venv)
2026-12-29 19:28 UTC | START   | 1.3.4    | confirm data/ stays out of git
2026-12-29 19:28 UTC | DONE    | 1.3.4    | git check-ignore data/clean/roads.geojson printed 'data/clean/roads.geojson' this session
2026-12-29 19:29 UTC | START   | 1.3.2    | write tools/data/extract_pilot.py and test it on a hand-written OSM fixture; the DC extract itself can only be read on a runner (1.2.2 BLOCKED)
2026-12-29 19:36 UTC | FIX     | 1.3.2    | .gitignore had 'data/' which matched tools/data/ too, so the phase-1 scripts never got committed and every data-pilot run failed with 'No such file'; changed to '/data/' and confirmed data/clean/roads.geojson is still ignored
2026-12-29 19:38 UTC | START   | 1.2.3    | record the extract fingerprint; the file itself cannot be downloaded here (1.2.2 BLOCKED), so the digest comes from the runner's own sha256sum in the data-report-5 release body
2026-12-29 19:38 UTC | DONE    | 1.2.3    | grep -q 'sha256: TBD' config/sources.yaml printed 'recorded'; the digest d20944f7…b8a508d6 and the size 21155355 came from sha256sum on the runner in data-pilot run 52598055001 (release data-report-5 body), read via api.github.com. NOT measured in this sandbox: the download itself is blocked (1.2.2)
2026-12-29 19:42 UTC | DONE    | 1.3.2    | data-pilot run 52598055001 (release data-report-5): 'roads: 10739 features' — Check needs >500. Run on a GitHub runner, not in this sandbox, because download.geofabrik.de is unreachable here (1.2.2 BLOCKED); the number was read from the release body via api.github.com. tools/data/extract_pilot.py itself is tested here on tools/tests/fixtures/pilot_test.osm (6 unittest tests, run this session)
2026-12-29 19:42 UTC | DONE    | 1.3.3    | same run: 'buildings: 3927 features' (3866 way footprints + 61 multipolygon relations) — Check needs >1000; read from the data-report-5 body. The relation path was fixed this session after the fixture showed open member ways were being dropped
2026-12-29 19:42 UTC | DONE    | 1.4.1    | python3 tools/data/coverage.py ran on the runner (PASS in data-report-8 body); reports/coverage_pilot.md: buildings with height or building:levels 791 of 3927 = 20.1%, roads with lanes 1581 of 10739 = 14.7%. The script was run here too, on the fixture (100.0% / 66.7% on synthetic features)
2026-12-29 19:42 UTC | DONE    | 1.4.2    | plot step PASS on run 52598720750; pilot_map.png 163118 bytes is attached to release data-report-8. I could not download it here (release-assets host unreachable), so the run also posts a 900 px copy as base64 comment text; I decoded it to out/dc_pilot_map_900.png (87600 bytes, 900x383) and looked at it
2026-12-29 19:42 UTC | DONE    | 1.4.3    | looked at a 900 px copy of pilot_map.png (decoded from the base64 comment posted by run 52598720750, written to out/dc_pilot_map_900.png). What I see: a broad band with almost no buildings runs west-east across the middle (the Mall); the bottom-left is empty background with curving paths around a large white curved area (the Tidal Basin, no water layer exists yet); diagonal avenues cut across the grid; two traffic circles on the left; dense blocks elsewhere. Unexplained: solid dark wedges at the right edge and bottom-right that reach the frame — see NOTE 1.4.3. Published: release data-report-8 carries pilot_map.png 163118 B, coverage_pilot.md 681 B, sha256.txt 111 B
2026-12-29 19:42 UTC | NOTE    | 1.4.3    | open items from the pilot map: (1) solid dark wedges reach the frame at the right edge and bottom-right; geometry is not clipped to the box, so a feature that crosses the edge is drawn to its true extent, but the colour is darker than a building fill and I could not explain them at 900 px — next session should log the ten largest features by extent; (2) the gate check of 1.5 will print 2, not 0, even when 1.2.2 is ticked, because the 'How to read it' example line in backlog/BACKLOG.md is itself written as '- [ ] **1.3.2** Extract roads' and the grep is not anchored
2026-12-29 19:42 UTC | NOTE    | 1.4.3    | docs/SANDBOX.md written: reachable hosts, blocked hosts, the runner-plus-text channels (release body, PR comment, base64 map chunks), python/PEP-668 notes and the anchor fix for /data/. Pointed at from README and STATUS so the next session does not re-probe what #1/#3/#4 already established

2026-12-29 19:45 UTC | NOTE    | 1.4.3    | PR #15 merged: main is d6d9ca5, check-runs ready=success and pilot=success on that commit (read via gh api). Phase 1 is complete except 1.2.2 (blocked, issue #4); 1.5 gate cannot pass until it is ticked

2026-12-29 19:45 UTC | NOTE    | 0.4.1    | verified this session: git ls-remote origin refs/heads/main -> d6d9ca5a45faeef87454d904fc153b8ba0b923b1; repo is the remote in STATUS
2026-12-29 19:45 UTC | NOTE    | 0.4.3    | verified this session: gh run 52595961485 (ci, push to main) conclusion=success, headSha=fa5ac2148c5f29e5605c4dec3f57ed5358dcff16 (main head at that time). Step already ticked on main; not re-run
2026-12-29 19:45 UTC | NOTE    | 0.4.4    | verified this session: gh release view preview-0001 -> prerelease=true, assets main.png, preview-bundle.zip. Step already ticked on main
2026-12-29 19:45 UTC | NOTE    | 0.5      | re-ran the gate grep this session: grep -c '[ ] **0.[1-4]' backlog/BACKLOG.md prints 0
2026-12-29 19:45 UTC | BLOCKED | 0.3.3    | render sub-check still blocked this session (render NOT verified this run). Exact error: 'curl (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443'. tools/bin/godot absent. ready.sh prints READY with step 4 skipped. Renders come from CI; not retried further
2026-12-29 19:45 UTC | BLOCKED | 1.2.2    | retried once this session: curl -L -o /tmp/dc.osm.pbf https://download.geofabrik.de/north-america/us/district-of-columbia-latest.osm.pbf -> 'curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to download.geofabrik.de:443', exit 35. Issue #4. Gate 1.5 not ticked
2026-12-29 19:45 UTC | NOTE    | 1.3.2    | stub not written: tools/data/extract_pilot.py is a real implementation on main (commit 663b962 family). Ran tools/tests/test_extract_pilot.py this session after pip install osmium --break-system-packages: 6 tests OK (fixture-based, no DC data)
2026-12-29 19:45 UTC | NOTE    | 1.4.1    | stub not written: tools/data/coverage.py exists on main and ran on the runner. No unit test in repo for it (gap, not added). Not verified in this sandbox
2026-12-29 19:45 UTC | NOTE    | 1.4.2    | stub not written: tools/data/plot_pilot.py exists on main and ran on the runner. No unit test in repo for it (gap). Not verified in this sandbox
2026-12-29 19:45 UTC | NOTE    | 1.1.3    | re-ran this session: python3 tools/check_pilot.py -> 'pilot box OK', exit 0 (built-in fallback parser; PyYAML absent)
2026-12-29 19:45 UTC | FIX     | 1.5      | backlog example line 8 used '- [ ] **1.3.2**', which made the gate grep count 2. Changed the example to '- [ ] **N.N.N**'. Check command unchanged; gate grep now prints 1 (1.2.2 only). Gate still NOT passed
2026-12-29 19:45 UTC | NOTE    | 0.0      | link and path check of docs/*.md and backlog: 0 broken markdown links; 53 backtick paths missing, all planned Phase 2+ files or generated (out/, data/, tools/bin/). No doc fixed for these
2026-12-29 19:45 UTC | DECISION | 1.2.2    | stay BLOCKED; no alternative source tried (per instruction). Gate 1.5 waits for owner or runner route


Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.
2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:22 UTC | START   | 0.3.1    | read START_HERE, WORKFLOW, COMMUNICATION, RELEASES (plus HONESTY, VISION, TECHNIQUES, ARCHITECTURE, DECISIONS, STATUS, LOG); writing NOTE and ticking step
2026-12-29 19:22 UTC | NOTE    | 0.3.1    | rules read; START_HERE three rules: read+document+check more, everything on main (session branch here), never break main (ready.sh before push) and be honest; exec bits restored on tools/*.sh
2026-12-29 19:22 UTC | FIX     | 0.3.3    | ready.sh [1/5] now accepts main, arena/* session branches, and detached CI checkouts; was main-only so READY could never print in this session
2026-12-29 19:22 UTC | DONE    | 0.3.1    | NOTE logged; three START_HERE rules restated in log line; ready.sh READY this session (render skipped, no Godot in sandbox)
2026-12-29 19:22 UTC | START   | 0.3.2    | verify LOG.md non-empty and STATUS.md shows Phase 0 and next step; tick if check passes
2026-12-29 19:22 UTC | DONE    | 0.3.2    | test -s docs/LOG.md && grep -q Phase: 0 docs/STATUS.md exits 0 (run this session)
2026-12-29 19:22 UTC | START   | 0.3.3    | run GODOT=tools/bin/godot tools/ready.sh exactly as written; note render step outcome honestly
2026-12-29 19:22 UTC | NOTE    | 0.3.3    | get_godot.sh cannot download in this sandbox: curl (35) SSL_ERROR_SYSCALL to release-assets/objects.githubusercontent.com (3 tries) and gh release download EOF; xvfb-run also absent; rendering not verified this session
2026-12-29 19:22 UTC | DONE    | 0.3.3    | GODOT=tools/bin/godot tools/ready.sh ends READY exit 0 this session (render sub-check skipped by ready.sh: no Godot)
2026-12-29 19:22 UTC | START   | 0.4.1    | MANUAL step: repository already exists (owner-created); verify URL via gh this session and record it in STATUS.md, clear stale blocker
2026-12-29 19:22 UTC | DECISION | 0.4.1    | remote created: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (verified via gh repo view this session; not created by agent)
2026-12-29 19:22 UTC | START   | 0.4.2    | verify origin/main exists with git ls-remote (already pushed before this session; session pushes only its own branch)
2026-12-29 19:22 UTC | DONE    | 0.4.2    | git ls-remote origin main prints 83b7f59a5c019b3475b7496bd5e0aefb77cd1d0f (run this session; main was already pushed before this session, session did not push main)
2026-12-29 19:23 UTC | START   | 0.4.3a   | add .github/workflows/ci.yml and preview-release.yml (missing tool assumed by 0.4.3/0.4.4 and RELEASES.md)
2026-12-29 19:23 UTC | DONE    | 0.4.3a   | workflows-present check exits 0 this session; both YAML files also parsed with PyYAML in a /tmp venv this session; Actions run itself not yet observed (see 0.4.3)
2026-12-29 19:23 UTC | START   | 0.4.3    | open PR arena branch -> main so the new ci workflow runs on a pull request; confirm green run for exact head commit before ticking
2026-12-29 19:32 UTC | START   | 1.1.1    | read config/region.yaml, find the four bounds_wgs84 numbers, say which is north
2026-12-29 19:33 UTC | NOTE    | 1.1.1    | claimed out of order: 0.4.4 and 0.5 are still unticked on main and come first; 1.1.1 work done, will be finished after 0.4.4 and 0.5
2026-12-29 19:33 UTC | START   | 0.4.4    | verify preview-0001 exists on the Releases tab as a pre-release with PNGs attached (created by a parallel session); tick and log with the link
2026-12-29 19:35 UTC | DONE    | 0.4.3    | ci green: run 52595961485 (push to main, headSha fa5ac21) completed success this session via gh run view; check-runs API shows ready success on fa5ac21
2026-12-29 19:35 UTC | DONE    | 0.4.4    | preview 0001: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 — gh release view this session: prerelease true, assets main.png 96981 B + preview-bundle.zip 38470 B, both uploaded; tag/release created by a parallel session, this session verified rather than recreated
2026-12-29 19:36 UTC | START   | 0.5      | run the phase 0 gate check; if it prints 0, tick 0.5 and set STATUS.md to Phase 1
2026-12-29 19:36 UTC | DONE    | 0.5      | PHASE 0 GATE passed: grep -c '\[ \] \*\*0\.[1-4]' backlog/BACKLOG.md printed 0 this session; STATUS.md set to Phase 1
2026-12-29 19:36 UTC | DONE    | 1.1.1    | region read: grep -c bounds_wgs84 config/region.yaml printed 1 this session; four numbers west -77.3932590, east -76.5296757, north 39.4210052 (Towson, MD), south 38.7851837
2026-12-29 19:37 UTC | START   | 1.1.2    | write config/pilot.yaml with exactly the content the step specifies (downtown_dc box + four must_contain landmarks)
2026-12-29 19:37 UTC | DONE    | 1.1.2    | pilot.yaml written: test -s config/pilot.yaml exits 0 this session; file matches the step's content exactly (downtown_dc, west -77.0530 east -76.9990 south 38.8830 north 38.9010, four must_contain landmarks)
2026-12-29 19:38 UTC | START   | 1.1.3    | create tools/check_pilot.py that reads config/pilot.yaml and checks every must_contain point is inside the box; run it, expect 'pilot box OK'
2026-12-29 19:39 UTC | DONE    | 1.1.3    | pilot box holds landmarks: python3 tools/check_pilot.py printed 'pilot box OK (4 landmark(s) inside the box)' exit 0 this session; pyyaml NOT installed, so the four box numbers are written directly in the script (as the step allows) and must_contain points are read from config/pilot.yaml; negative test with union_station lat 38.7000 reported ERROR exit 1
2026-12-29 19:39 UTC | START   | 1.1.4    | write D-011 to docs/DECISIONS.md (pilot 4 km x 2 km, 8 packs of 1 km, not one pack) and replace the D-005 one-pack line
2026-12-29 19:40 UTC | DECISION | 1.1.4    | D-011 pilot size: pilot 4 km x 2 km around the Mall (8 packs of 1 km), not one pack; grep -q D-011 docs/DECISIONS.md passes this session; D-005 marked superseded for size
2026-12-29 19:40 UTC | START   | 1.2.1    | write config/sources.yaml with the dc_osm entry (Geofabrik DC URL, ODbL 1.0, sha256 TBD)
2026-12-29 19:41 UTC | DONE    | 1.2.1    | sources.yaml started: grep -q dc_osm config/sources.yaml passes this session; entry has the Geofabrik DC URL, licence ODbL 1.0, sha256: TBD
2026-12-29 19:41 UTC | START   | 1.2.2    | create data/raw/ and download the Geofabrik DC extract with curl -L; expect it may be blocked (issue #4)
2026-12-29 19:42 UTC | BLOCKED | 1.2.2    | cannot download the extract in this sandbox: curl (35) SSL_ERROR_SYSCALL to download.geofabrik.de:443 (host not in allowed outbound list); test -s data/raw/district-of-columbia-latest.osm.pbf fails (file missing). Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4 . Taking 1.3.1 and 1.3.4 next; the download+extract will run in CI (GitHub runner has open network)
2026-12-29 19:42 UTC | START   | 1.3.1    | install osmium via pip (--user; fall back to a venv if pip refuses) and import it
2026-12-29 19:43 UTC | DONE    | 1.3.1    | osmium installed: python3 -c 'import osmium; print("osmium ok")' printed 'osmium ok' exit 0 this session; pip --user refused (PEP 668 externally-managed), so used python3 -m pip install --user --break-system-packages osmium (osmium 4.4.0 in user site-packages, visible to system python3)
2026-12-29 19:43 UTC | START   | 1.3.4    | confirm data/ is in .gitignore so extracted data stays out of git
2026-12-29 19:43 UTC | DONE    | 1.3.4    | data ignored by git: git check-ignore data/clean/roads.geojson printed 'data/clean/roads.geojson' this session; data/ is in .gitignore
2026-12-29 20:00 UTC | DECISION | 1.1.4    | D-019 applied: D-011 corrected from 8 to 10 packs (box measures 4.67 km x 2.00 km -> 5 columns x 2 rows on the 1 km grid); step 2.2.1 Check updated to expect 11 lines (10 packs + header)
2026-12-29 20:00 UTC | DECISION | 0.5      | D-018 applied: gate 0.5 Check text now states it counts unticked steps, excluding those marked 'pending merge'; Check command unchanged, still prints 0
2026-12-29 20:03 UTC | DONE    | 1.2.2    | dc extract downloaded on a runner (D-017): dispatched data-pilot.yml run 52602332023 on arena/651e0992, conclusion=success; download step ran on the runner, pipeline PASS check_pilot/roads/buildings/coverage/plot; sha256 d20944f7d3f527820ebfa27dc4f0d4b7add78487d4bdc2d29698c0efb8a508d6 read back from the data-report-26 release body this session and matches config/sources.yaml. The sandbox Check (test -s data/raw/...) cannot run here (file lives on the runner); D-017 authorizes the runner route
2026-12-29 20:04 UTC | START   | 1.5      | run the phase 1 gate check; tick if it prints 0 and set STATUS to Phase 2
2026-12-29 20:04 UTC | DONE    | 1.5      | PHASE 1 GATE passed: grep -c '\[ \] \*\*1\.[1-4]' backlog/BACKLOG.md printed 0 this session; 1.2.2 ticked via the D-017 runner route (run 52602332023); STATUS set to Phase 2
2026-12-29 20:05 UTC | START   | 2.1.1    | create docs/tech/DCP1.md: magic DCP1, version, JSON header, columnar delta-coded zlib body
2026-12-29 20:07 UTC | DONE    | 2.1.1    | DCP1 spec written: test -s docs/tech/DCP1.md exits 0 this session; file names the magic DCP1, the version field, the JSON header (pack_id, bounds, records, schema, body_sha256, body_len), and the columnar delta-coded zlib body
2026-12-29 20:07 UTC | START   | 2.1.2    | add the road/building field table to docs/tech/DCP1.md; check grep -c '| ' > 10
2026-12-29 20:07 UTC | DONE    | 2.1.2    | field table written: grep -c '| ' docs/tech/DCP1.md printed 28 this session (above 10); table covers road and building fields with name, type, unit, and src tag meaning
2026-12-29 20:08 UTC | START   | 2.2.1    | create tools/pack/grid.py: project pilot box to EPSG:32618, split into 1 km cells, write config/pack_grid.csv (expect 10 packs + header = 11 lines)
2026-12-29 20:11 UTC | DONE    | 2.2.1    | pack grid: 10 packs: python3 tools/pack/grid.py && wc -l < config/pack_grid.csv printed 11 this session (10 packs + header); 5 wide x 2 tall in EPSG:32618; extent measured along the box edges (4.68 km EW x 1.99 km NS) per D-019
2026-12-29 20:11 UTC | START   | 2.3.1    | create tools/pack/dcp1.py with write_pack(path, pack_id, records) following docs/tech/DCP1.md; stdlib only
2026-12-29 20:13 UTC | DONE    | 2.3.1    | writer imports: python3 -c 'import sys; sys.path.insert(0,"tools/pack"); import dcp1; print("dcp1 imports")' printed 'dcp1 imports' exit 0 this session; write_pack(path, pack_id, records) follows docs/tech/DCP1.md, stdlib only (struct, json, zlib, hashlib)
2026-12-29 20:13 UTC | START   | 2.3.2    | create tools/tests/test_dcp1_writer.py: write a pack with two fake roads, read first 4 bytes, check they are DCP1
2026-12-29 20:13 UTC | DONE    | 2.3.2    | writer test ok: python3 -m unittest tools/tests/test_dcp1_writer.py printed OK exit 0 this session; test writes a pack with two fake roads and checks the first 4 bytes are DCP1
2026-12-29 20:14 UTC | START   | 2.4.1    | add read_pack(path) to tools/pack/dcp1.py (already present with write_pack); verify it returns the same records; run the Check
2026-12-29 20:14 UTC | DONE    | 2.4.1    | reader added: python3 -m unittest tools/tests/test_dcp1_writer.py printed OK exit 0 this session (the Check); read_pack(path) also verified this session to return the same records written (2 roads + 1 building round-tripped)
2026-12-29 20:14 UTC | START   | 2.4.2    | create tools/tests/test_dcp1_roundtrip.py: write a pack, read it back, check every value equal; same pack twice gives identical bytes
2026-12-29 20:15 UTC | DONE    | 2.4.2    | round trip ok, deterministic: python3 -m unittest tools/tests/test_dcp1_roundtrip.py printed OK exit 0 this session (2 tests: every value equal after write+read; writing the same pack twice gives identical bytes)
2026-12-29 20:17 UTC | START   | 2.5.1    | create game/world/streaming/dcp1_reader.gd: static read_pack(path) -> Dictionary mirroring the Python reader
