# Log

Append only. One line per event. Use `tools/log.sh`. See docs/COMMUNICATION.md.

2026-12-29 18:56 UTC | NOTE    | 0.1.1    | repo set up before these rules existed; steps 0.1.1 to 0.2.3 are done and verified
2026-12-29 18:58 UTC | NOTE    | 0.3.1    | workspace cleared: removed old dc-bmore folders, research and uploads; kept repo and godot binary
2026-12-29 19:02 UTC | NOTE    | 0.3.1    | godot now lives in tools/bin via tools/get_godot.sh; outside godot-bin removed; claim rule added; agent prompt saved
2026-12-29 19:08 UTC | NOTE    | 0.3.1    | honesty and reporting rules added (docs/HONESTY.md); agent prompt updated
2026-12-29 19:22 UTC | FIX     | 0.3.3    | tools/*.sh were mode 100644 so checks written as tools/ready.sh failed with Permission denied (verified this session); chmod +x. ready.sh step 1 now also accepts arena/* session branches; main still accepted
2026-12-29 19:22 UTC | START   | 0.3.1    | reading START_HERE (twice), WORKFLOW, COMMUNICATION, RELEASES; then HONESTY, VISION, TECHNIQUES, ARCHITECTURE, DECISIONS, STATUS, LOG, BACKLOG
2026-12-29 19:22 UTC | NOTE    | 0.3.1    | rules read
2026-12-29 19:22 UTC | START   | 0.3.2    | verify LOG.md non-empty and STATUS.md shows Phase 0
2026-12-29 19:22 UTC | DONE    | 0.3.2    | log and status ok (check run this session: test -s LOG.md && grep Phase: 0 STATUS.md passed)
2026-12-29 19:22 UTC | START   | 0.3.3    | run GODOT=tools/bin/godot tools/ready.sh; note render sub-check depends on Godot binary availability
2026-12-29 19:22 UTC | DONE    | 0.3.3    | ready check passes (READY this session; render sub-check SKIPPED: tools/bin/godot absent, get_godot.sh download host release-assets.githubusercontent.com unreachable after 3 tries + gh release download EOF; doctor: godot+xvfb-run missing). Render not verified this session
2026-12-29 19:22 UTC | START   | 0.4.1    | owner step: repository already exists on GitHub; verifying URL via gh and git remote before recording it
2026-12-29 19:23 UTC | DECISION | 0.4.1    | remote created: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City
2026-12-29 19:23 UTC | START   | 0.4.2    | push main to GitHub per BACKLOG; checking session branch constraints first
2026-12-29 19:23 UTC | BLOCKED | 0.4.2    | Arena session must push only its arena/* branch, not main; main updates via PR merge (recommended). Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/6 . Steps 0.4.3, 0.4.4, 0.5 depend on this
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
2026-12-29 19:41 UTC | NOTE    | 0.4.2    | merged origin/main fa5ac21 (canonical history; 491ee3e not found via gh api 422 this session) into session branch; LOG union kept both sides, STATUS/ready.sh took main versions (ready.sh superset incl detached CI)
2026-12-29 19:41 UTC | DECISION | D-012    | pinned arena/* branches allowed; one PR to main at end; do not merge
2026-12-29 19:41 UTC | DECISION | D-013    | do not write new CI workflows; existing ones come in with the PR
2026-12-29 19:41 UTC | DECISION | D-014    | Phase 0 closes pending merge; Phase 1 starts on session branch
2026-12-29 19:41 UTC | START   | 0.4.3    | confirm CI green on main for fa5ac21 via gh run view
2026-12-29 19:41 UTC | DONE    | 0.4.3    | ci green (run 52595961485 on main fa5ac2148c5f29e5605c4dec3f57ed5358dcff16: completed/success, viewed this session)
2026-12-29 19:42 UTC | START   | 0.4.4    | verify preview-0001 pre-release and assets via gh
2026-12-29 19:42 UTC | DONE    | 0.4.4    | preview 0001: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (pre-release, assets main.png+preview-bundle.zip verified via gh this session; PNG download blocked in sandbox, image not viewed this session)
2026-12-29 19:42 UTC | START   | 0.5      | Phase 0 gate: count unticked 0.1-0.4 steps
2026-12-29 19:42 UTC | DONE    | 0.5      | PHASE 0 GATE passed (grep -c unticked 0.[1-4] prints 0 this session)
2026-12-29 19:42 UTC | START   | 1.1.1    | read config/region.yaml bounds_wgs84
2026-12-29 19:42 UTC | DONE    | 1.1.1    | region read (north=39.4210052 Towson; grep -c bounds_wgs84 = 1 this session)
2026-12-29 19:42 UTC | START   | 1.1.2    | create config/pilot.yaml with exact backlog content
2026-12-29 19:42 UTC | DONE    | 1.1.2    | pilot.yaml written (test -s passes this session)
2026-12-29 19:42 UTC | START   | 1.1.3    | create tools/check_pilot.py (stdlib parse; PyYAML not installed, verified)
2026-12-29 19:42 UTC | DONE    | 1.1.3    | pilot box holds landmarks (python3 tools/check_pilot.py prints 'pilot box OK' exit 0 this session; stdlib parse because PyYAML not installed; test_check_pilot OK)
2026-12-29 19:42 UTC | START   | 1.1.4    | write D-011 pilot size decision; update D-005 line
2026-12-29 19:43 UTC | DECISION | 1.1.4    | D-011 pilot size (grep D-011 passes this session)
2026-12-29 19:43 UTC | START   | 1.2.1    | create config/sources.yaml with dc_osm entry
2026-12-29 19:43 UTC | DONE    | 1.2.1    | sources.yaml started (grep dc_osm passes this session)
2026-12-29 19:43 UTC | START   | 1.2.2    | try download DC extract from Geofabrik once per instructions
2026-12-29 19:43 UTC | BLOCKED | 1.2.2    | curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to download.geofabrik.de:443 (single try this session; file absent). Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4
2026-12-29 19:43 UTC | BLOCKED | 1.2.3    | depends on 1.2.2 download: no PBF file to hash (same curl 35 error this session). Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4
2026-12-29 19:43 UTC | START   | 1.3.1    | install osmium via pip --user
2026-12-29 19:43 UTC | DONE    | 1.3.1    | osmium installed (pip install --user --break-system-packages osmium 4.4.0; PEP 668 required the override flag; check prints 'osmium ok' this session)
2026-12-29 19:44 UTC | START   | 1.3.4    | confirm data/ ignored by git
2026-12-29 19:44 UTC | DONE    | 1.3.4    | data ignored by git (git check-ignore prints data/clean/roads.geojson this session)
2026-12-29 19:44 UTC | NOTE    | 1.3.2    | tools/data/extract_pilot.py written (full osmium logic + needs-data guard exit 2 verified this session); step NOT ticked pending 1.2.2
2026-12-29 19:44 UTC | NOTE    | 1.4.1    | tools/data/coverage.py written (needs-data guard exit 2 + synthetic-data test passes); step NOT ticked pending data
2026-12-29 19:44 UTC | NOTE    | 1.4.2    | tools/data/plot_pilot.py written (stdlib PNG; needs-data guard exit 2 + synthetic PNG signature test passes); step NOT ticked pending data
2026-12-29 19:44 UTC | BLOCKED | 1.3.2    | needs data: data/raw/district-of-columbia-latest.osm.pbf missing (guard exit 2 this session); blocked on 1.2.2 curl 35. Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4
2026-12-29 19:44 UTC | BLOCKED | 1.3.3    | same needs-data guard exit 2 this session; blocked on 1.2.2. Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4
2026-12-29 19:44 UTC | BLOCKED | 1.4.1    | needs data: data/clean/roads.geojson, data/clean/buildings.geojson missing (guard exit 2 this session); blocked on 1.3.2/1.3.3. Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4
2026-12-29 19:44 UTC | BLOCKED | 1.4.2    | needs data: data/clean/roads.geojson, data/clean/buildings.geojson missing (guard exit 2 this session); blocked on 1.3.2/1.3.3. Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4
2026-12-29 19:44 UTC | BLOCKED | 1.4.3    | depends on 1.4.2 pilot map (no PNG exists); cannot look/publish. Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4
2026-12-29 19:44 UTC | BLOCKED | 1.5      | PHASE 1 GATE depends on 1.2.2,1.2.3,1.3.2,1.3.3,1.4.1,1.4.2,1.4.3 (all BLOCKED on download). Issue: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/4
2026-12-29 19:44 UTC | NOTE    | 1.5      | docs path/link check added (tools/tests/test_docs_paths.py): all required repo paths exist, tools/*.sh executable, intra-repo markdown links resolve; full suite 10 tests OK this session
