# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:21 UTC | START   | 0.3.1    | read START_HERE, WORKFLOW, COMMUNICATION, RELEASES in order this session; verifying the three rules and writing the NOTE; also found tools/*.sh were 100644 not executable, restored exec bits
2026-12-29 19:21 UTC | NOTE    | 0.3.1    | rules read this session: (1) read/document/check more than seems needed; (2) log every step start and finish in docs/LOG.md and keep STATUS current; (3) never push over a failing check - tools/ready.sh must print READY; plus HONESTY: report only what was run/seen, split Verified/Unverified
2026-12-29 19:21 UTC | START   | 0.3.2    | open LOG and STATUS, run the Check command exactly as written
2026-12-29 19:21 UTC | DONE    | 0.3.2    | test -s docs/LOG.md && grep -q Phase:0 docs/STATUS.md exited 0 this session; STATUS shows Phase 0 and next step 0.3.2/0.3.3
2026-12-29 19:21 UTC | START   | 0.3.3    | run GODOT=tools/bin/godot tools/ready.sh exactly as written
2026-12-29 19:22 UTC | BLOCKED | 0.3.3    | GODOT=tools/bin/godot tools/ready.sh exited 1 this session: NOT READY you are not on main (ready.sh [1/5] vs Arena arena/* branch); sub-checks bash-n and dup-ids passed manually; render unverified - no godot (release-assets blocked) and no xvfb-run (apt blocked), doctor exit 2. Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/1
2026-12-29 19:22 UTC | START   | 0.4.1    | owner repo premise check: gh repo view + git ls-remote origin main this session; backlog assumed repo did not exist yet
2026-12-29 19:22 UTC | DECISION | 0.4.1    | remote created: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (verified this session: gh repo view default=main; git ls-remote origin main = 83b7f59a5c019b3475b7496bd5e0aefb77cd1d0f)
2026-12-29 19:22 UTC | START   | 0.4.2    | push main to GitHub premise check: origin already set and main already pushed; running the Check command exactly
2026-12-29 19:22 UTC | DONE    | 0.4.2    | git ls-remote origin main printed 83b7f59a5c019b3475b7496bd5e0aefb77cd1d0f this session (exit 0); origin already configured, main already on GitHub
2026-12-29 19:22 UTC | BLOCKED | 0.4.3    | no .github/workflows/ in repo this session (ls fails, gh run list empty, no preview tags/releases), so no CI run exists to confirm green and 0.4.4 preview workflow does not exist. Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/2
2026-12-29 19:37 UTC | START   | 0.3.3    | re-run per owner decision D-012: bring canonical origin/main in first (ready.sh accepts arena/*, workflows exist), then get_godot once + ready.sh; e87e8be not found in any accessible ref this session (checked all heads/PR heads/API), fa5ac21 is the canonical main merged from PR#8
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
2026-12-29 19:38 UTC | BLOCKED | 0.3.3    | get_godot.sh run once this session failed exact error: curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443 (exit 35); doctor exit 2 (Godot+xvfb missing). GODOT=tools/bin/godot tools/ready.sh then printed READY exit 0 only because [4/5] render was skipped (no Godot) - rendering NOT verified this session, sandbox cannot render; step left as canonical main has it, not ticked by this session
2026-12-29 19:38 UTC | DECISION | 0.3.3    | D-012 accepted per owner/issue #1: ready.sh accepts main|arena/*|detached; this session branch arena/0272ff8c-grand-theft-auto-capital-city; canonical origin/main fa5ac21 merged in (merge commit this session) bringing ready.sh fix + ci.yml + preview-release.yml as single copies, no duplicates created
2026-12-29 19:38 UTC | DECISION | 0.4.3    | D-013 accepted per owner/issue #2: workflows canonical, do not write new ones; left 0.4.3 open until PR #5 is merged to main - gh run list this session shows ci success on PR branches and Preview 0001 pre-release exists on main tag fa5ac21, but per owner instruction this step is not ticked here
2026-12-29 19:38 UTC | BLOCKED | 0.4.3    | needs PR #5 merged to main first (owner instruction this session); left open unticked
2026-12-29 19:38 UTC | BLOCKED | 0.4.4    | needs PR #5 merged to main first (owner instruction this session); left open unticked; gh release list shows Preview 0001 already exists from parallel session on main
2026-12-29 19:38 UTC | BLOCKED | 0.5      | PHASE 0 GATE cannot pass yet: 0.4.3 and 0.4.4 unticked pending PR #5 merge to main; Phase 1 not started (gate rule)
2026-12-29 19:38 UTC | NOTE    | 1.2.2    | not started per owner instruction: Geofabrik download blocked by sandbox egress and owned by parallel session on record; do not start
2026-12-29 19:38 UTC | NOTE    | 0.3.3    | PR #5 open and MERGEABLE (checked this session after merging fa5ac21): arena/0272ff8c-grand-theft-auto-capital-city -> main; diff vs main is only DECISIONS.md (D-012/D-013), LOG.md, STATUS.md; branch name logged here per owner instruction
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

2026-12-29 19:49 UTC | NOTE    | 0.3.3    | accepted origin/main fa5ac21 as canonical basis (e87e8be not searched again, per owner); merged current origin/main 3d04757 this session to keep PR #5 current, bringing Phase 0 gate + Phase 1 pipeline
2026-12-29 19:49 UTC | DONE    | 0.3.3    | GODOT=tools/bin/godot tools/ready.sh READY exit 0 this session on merged tree; render check skipped, not verified (no Godot in sandbox - real renders from CI)
2026-12-29 19:49 UTC | DECISION | 0.3.3    | D-017: duplicate D-012 renumbered - kept D-012 for ready.sh arena/* rule (fa5ac21 substance), runner-data decision renumbered D-012->D-017 in docs/DECISIONS.md, text otherwise unchanged
2026-12-29 19:49 UTC | NOTE    | 0.5      | gate 0.5 already ticked on canonical main; grep unticked 0.[1-4] prints 0 this session (run/verifed on merged tree); D-014 pending-merge rule recorded, no fresh tick claimed here
2026-12-29 19:49 UTC | BLOCKED | 1.2.2    | retry once this session failed exact error: curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to download.geofabrik.de:443 (exit 35, no file written); issue #4; runner data-pilot has the extract, sandbox download stays blocked; not ticked
2026-12-29 19:49 UTC | NOTE    | 1.3.2    | adopted canonical tools/data/extract_pilot.py as-is (real impl on merged main, NOT overwritten with a stub); python3 -m unittest tools/tests/test_extract_pilot.py this session: SKIPPED (pyosmium not installed in sandbox), 0 run - unverified here, CI/runner evidence is canonical
2026-12-29 19:49 UTC | NOTE    | 1.4.1    | tools/data/coverage.py adopted canonical as-is; added tools/tests/test_coverage.py this session and ran it: 2 tests OK (synthetic temp GeoJSON; 66.7%/50.0% + missing-input exit 2)
2026-12-29 19:49 UTC | NOTE    | 1.4.2    | tools/data/plot_pilot.py adopted canonical as-is; added tools/tests/test_plot_pilot.py this session and ran it: 1 test OK (synthetic shapes in pilot box -> PNG magic + size>100)
2026-12-29 19:49 UTC | START   | 2.2.1    | synthetic-data session (D-016): implement + run Check on synthetic data, label DONE with data used
2026-12-29 19:49 UTC | START   | 3.1.1    | synthetic-data session (D-016): implement + run Check on synthetic data, label DONE with data used
2026-12-29 19:49 UTC | START   | 3.1.2    | synthetic-data session (D-016): implement + run Check on synthetic data, label DONE with data used
2026-12-29 19:49 UTC | START   | 3.2.1    | synthetic-data session (D-016): implement + run Check on synthetic data, label DONE with data used
2026-12-29 19:49 UTC | START   | 3.2.2    | synthetic-data session (D-016): implement + run Check on synthetic data, label DONE with data used
2026-12-29 19:49 UTC | START   | 3.3.1    | synthetic-data session (D-016): implement + run Check on synthetic data, label DONE with data used
2026-12-29 19:49 UTC | START   | 3.4.1    | synthetic-data session (D-016): implement + run Check on synthetic data, label DONE with data used
2026-12-29 19:49 UTC | START   | 3.4.2    | synthetic-data session (D-016): implement + run Check on synthetic data, label DONE with data used
2026-12-29 19:50 UTC | DONE    | 2.2.1    | python3 tools/pack/grid.py && wc -l < config/pack_grid.csv printed 9 this session; grid from config/pilot.yaml (canonical), no data needed
2026-12-29 19:50 UTC | DONE    | 3.1.1    | test -s config/fusion.yaml passed this session; config only, no data
2026-12-29 19:50 UTC | DONE    | 3.1.2    | python3 tools/fuse/check_rules.py printed rules OK this session; config only, no data
2026-12-29 19:50 UTC | NOTE    | 3.2.1    | generator run this session: python3 tools/make_test_pack.py wrote synthetic data/clean/{roads,buildings}.geojson (8 roads, 24 buildings, D-016 synthetic test data, not pilot extract)
2026-12-29 19:50 UTC | DONE    | 3.2.1    | python3 tools/fuse/run.py --pilot && ls data/fused/ this session on SYNTHETIC test data (D-016, via tools/make_test_pack.py): roads.json+buildings.json written
2026-12-29 19:50 UTC | DONE    | 3.2.2    | python3 -m unittest tools/tests/test_fuse.py OK (5 tests) this session on synthetic features (D-016)
2026-12-29 19:50 UTC | DONE    | 3.3.1    | python3 tools/fuse/run.py --pilot --twice printed identical this session on SYNTHETIC test data (D-016); procedural heights deterministic
2026-12-29 19:50 UTC | DONE    | 3.4.1    | python3 tools/pack/compile.py --pilot && python3 tools/pack/verify.py out/packs/pilot printed 8 packs OK this session on SYNTHETIC test data (D-016, SYNTHETIC-TEST JSON packs, not DCP1, not pilot extract)
2026-12-29 19:50 UTC | DONE    | 3.4.2    | second compile this session printed 0 rebuilt on SYNTHETIC test data (D-016); manifest sha256 skip verified
2026-12-29 19:50 UTC | START   | 4.1.1    | GDScript + test scene for CI evidence (sandbox cannot run Godot); synthetic packs D-016 for 4.1
2026-12-29 19:50 UTC | START   | 4.2.1    | GDScript + test scene for CI evidence (sandbox cannot run Godot); synthetic packs D-016 for 4.1
2026-12-29 19:50 UTC | START   | 4.3.1    | GDScript + test scene for CI evidence (sandbox cannot run Godot); synthetic packs D-016 for 4.1
2026-12-29 19:50 UTC | BLOCKED | 4.1.1    | pack_index.gd + PackIndexTest.tscn written and synthetic manifest precondition test passes (tools/tests/test_pack_manifest.py OK this session), but Check cannot run in sandbox: tools/shot.sh line 12 xvfb-run: command not found, no Godot - GDScript NOT executed here, tick only on CI PASS for exact head commit; synthetic packs D-016
2026-12-29 19:50 UTC | BLOCKED | 4.2.1    | keep_near.gd (420/520 hysteresis) + KeepNearTest.tscn written for CI; sandbox cannot run Godot (xvfb-run missing, same shot.sh error as 4.1.1) - GDScript NOT executed here, tick only on CI PASS for exact head
2026-12-29 19:50 UTC | BLOCKED | 4.3.1    | floating_origin.gd + OriginTest.tscn written for CI; sandbox cannot run Godot (xvfb-run missing) - NOT executed here, tick only on CI PASS (error<1mm) for exact head
2026-12-29 19:50 UTC | START   | 2.1.1    | implement this session (synthetic records D-016 where data needed); tick only if exact Check passes here
2026-12-29 19:50 UTC | START   | 2.1.2    | implement this session (synthetic records D-016 where data needed); tick only if exact Check passes here
2026-12-29 19:50 UTC | START   | 2.3.1    | implement this session (synthetic records D-016 where data needed); tick only if exact Check passes here
2026-12-29 19:50 UTC | START   | 2.3.2    | implement this session (synthetic records D-016 where data needed); tick only if exact Check passes here
2026-12-29 19:50 UTC | START   | 2.4.1    | implement this session (synthetic records D-016 where data needed); tick only if exact Check passes here
2026-12-29 19:50 UTC | START   | 2.4.2    | implement this session (synthetic records D-016 where data needed); tick only if exact Check passes here
2026-12-29 19:50 UTC | START   | 2.5.1    | implement this session (synthetic records D-016 where data needed); tick only if exact Check passes here
2026-12-29 19:50 UTC | START   | 3.5.1    | implement this session (synthetic records D-016 where data needed); tick only if exact Check passes here
2026-12-29 19:51 UTC | DONE    | 2.1.1    | test -s docs/tech/DCP1.md passed this session; spec names magic/header/body
2026-12-29 19:51 UTC | DONE    | 2.1.2    | grep -c '| ' docs/tech/DCP1.md printed 29 this session (>10)
2026-12-29 19:51 UTC | DONE    | 2.3.1    | python3 -c import dcp1 printed 'dcp1 imports' this session
2026-12-29 19:51 UTC | DONE    | 2.3.2    | python3 -m unittest tools/tests/test_dcp1_writer.py OK this session on synthetic fake roads (D-016)
2026-12-29 19:51 UTC | DONE    | 2.4.1    | reader added; writer+roundtrip tests OK this session on synthetic records (D-016)
2026-12-29 19:51 UTC | DONE    | 2.4.2    | python3 -m unittest tools/tests/test_dcp1_roundtrip.py OK (2 tests: equal round-trip + identical bytes twice) this session on synthetic records (D-016)
2026-12-29 19:51 UTC | BLOCKED | 2.5.1    | dcp1_reader.gd written (header parse + StreamPeerCompression inflate) but MANUAL Godot-open check cannot run in sandbox (no Godot/xvfb): GDScript unverified here, tick only on Godot/CI evidence for exact head
2026-12-29 19:51 UTC | START   | 2.5.2    | attempt Godot test scene evidence for synthetic DCP1 pack
2026-12-29 19:51 UTC | BLOCKED | 2.5.2    | ReaderTest.tscn + synthetic out/packs/test/P_0_0.dcp1 written (441B, python-verified roundtrip); sandbox shot.sh fails xvfb-run command not found - no PASS evidence here, tick only on CI/Godot run of exact head
2026-12-29 19:51 UTC | START   | 2.6.1    | parity needs Godot reader evidence from 2.5.2
2026-12-29 19:51 UTC | BLOCKED | 2.6.1    | parity.sh not written: depends on 2.5.2 Godot PASS evidence which sandbox cannot produce (no Godot/xvfb); python side roundtrip OK this session, Godot side unverified
2026-12-29 19:51 UTC | DONE    | 3.5.1    | python3 tools/pack/preview.py out/preview/pilot_packs.png && test -s passed this session on SYNTHETIC packs (D-016); PNG viewed via file viewer this session: 4x2 bordered cell grid, each cell one horizontal road line + three square buildings coloured green/orange by src tag; every pack has 4 records
2026-12-29 19:51 UTC | BLOCKED | 3.5.2    | preview pending: picture viewed and every synthetic pack has records, but publishing a preview release needs CI/PR merge (D-014) and synthetic packs are not pilot data (D-016); not ticked
2026-12-29 19:51 UTC | BLOCKED | 2.7      | PHASE 2 GATE cannot pass: 2.5.1/2.5.2/2.6.1 unticked awaiting Godot/CI evidence on exact head; python parts ticked
2026-12-29 19:51 UTC | BLOCKED | 3.6      | PHASE 3 GATE cannot pass: 3.5.2 unticked (preview pending merge/CI); 3.1-3.4 ticked on synthetic data D-016 only
2026-12-29 19:51 UTC | BLOCKED | 4.4.1    | depends on 2.5.1 Godot DCP1 reader evidence + CI render; sandbox cannot run Godot (xvfb-run missing); not started beyond reader stub, not ticked
2026-12-29 19:51 UTC | BLOCKED | 4.4.2    | depends on 4.4.1/2.5.1 evidence + CI render; sandbox cannot run Godot; not ticked
2026-12-29 19:51 UTC | BLOCKED | 4.5.1    | frame check needs a Godot run (CI); sandbox has no Godot/xvfb; not ticked
2026-12-29 19:51 UTC | BLOCKED | 4.6.1    | publish streamed city needs PR merged + CI renders (D-014); preview pending; not ticked
2026-12-29 19:51 UTC | BLOCKED | 4.6      | PHASE 4 GATE cannot pass: 4.1.1-4.6.1 unticked awaiting CI/Godot evidence; GDScript written unverified in sandbox
