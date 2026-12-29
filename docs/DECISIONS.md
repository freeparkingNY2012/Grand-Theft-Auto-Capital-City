# Decisions

Format: number, status, decision, and why. Changing a decision means a new entry that supersedes the old one.


**D-001 — Godot 4.4.1 native, Forward+ as the quality target.** Accepted. Reason: the target is a high visual bar on a personal desktop; native gives the best renderer and threading. The sandbox uses the Compatibility renderer under a virtual display for smoke tests and screenshots.

**D-002 — Region is the Baltimore–DC corridor box in `config/region.yaml`.** Accepted. The east edge is Baltimore City for now; Baltimore County is the alternative.

**D-003 — UTM 18N (EPSG:32618).** Accepted. Keeps distances in metres across the 75 km box.

**D-004 — Own pack format DCP1.** Accepted. We design our own format so we can version it and test it. The method (tiles, packs, streaming) follows the BikeNYC world-building approach; no code or format is copied.

**D-005 — Pilot area is downtown DC (National Mall and Capitol).** Proposed. Confirmed when the owner reviews the first preview. Size and pack count: see D-011.

**D-006 — Sandbox does data, tests and software screenshots. The owner's GPU machine signs off visuals.** Accepted.

**D-007 — Previews are pre-releases built from tags in CI.** Accepted. See RELEASES.md.

**D-008 — DCP1 compression: zlib first; zstd only if measured to be needed.** Proposed.

**D-009 — Terrain approach: Godot chunked meshes first; Terrain3D only after a spike.** Proposed.

**D-010 — Global illumination: SDFGI first, VoxelGI as the fallback.** Proposed. Decided on the GPU machine.

**D-011 — Pilot is 4 km by 2 km around the Mall (8 packs of 1 km), not one pack.** Proposed (agent decision for step 1.1.4; the owner confirms it when the pilot preview is reviewed). Reason: the Lincoln Memorial (−77.0502) and the Capitol (−77.0091) are 4 km apart, and the box in `config/pilot.yaml` measures 4.68 km east–west by 2.00 km north–south, which is 8 packs on the 1 km pack grid. One pack could not hold both ends. Supersedes the size question left open by D-005; D-005 says nothing about pack count. **Correction (measured, accepted):** the Lincoln Memorial–Capitol distance measures 3.56 km (not 4 km), the box measures 4.68 × 1.99 km, and at 1024 m packs that is 5 × 2 = 10 packs (not 8). Box coordinates in `config/pilot.yaml` are unchanged.

**D-012 — Phase-1 data is built by a GitHub runner, and results come back as text.** Proposed (agent decision on 2026-12-29; the owner confirms or rejects). Reason: the Arena sandbox reaches only `github.com`, `codeload.github.com`, `api.github.com`, `pypi.org`, `files.pythonhosted.org` and `registry.npmjs.org`. `download.geofabrik.de` returns HTTP 000 there (issue #4), and release assets, Actions artifacts and job logs are served from `release-assets.githubusercontent.com`, `productionresultssa*.blob.core.windows.net` and `objects.githubusercontent.com`, which are also unreachable. So `.github/workflows/data-pilot.yml` downloads the extract and runs the pipeline on a runner, and reports back through channels that are text on `api.github.com`: the body of a `data-report-<run>` pre-release (counts, extract sha256, output of any failed step) and, on pull requests, comment text including a base64 copy of the map. Data itself still never enters git. Rejected alternative: allow-listing the data and asset hosts for the sandbox.

**D-013 — A session works on its own `arena/<id>` branch and returns to `main` by pull request; `tools/ready.sh` accepts it.** Accepted (agent decision, 2026-12-29). Reason: every Arena session is bound to one branch and may not switch to `main`, so "everything happens on `main`" from `docs/START_HERE.md` is carried out by merging a pull request from the session branch. `tools/ready.sh` [1/5] therefore accepts `main`, `arena/*` and a detached CI checkout, and still refuses any other branch. The rule about never breaking `main` is unchanged: CI runs on the pull request before it merges.

**D-014 — Do not write new CI workflows; the existing ones (`ci`, `preview-release`, `data-pilot`) come in with the PR.** Entered from main's D-014 during the PR #21 integration merge (PR #21's local D-014 on ticking-by-runner evidence is renumbered to D-024 below, so both decisions are kept). Reason: workflows already exist (step 0.4.3a and the data-pilot workflow).

**D-015 — Phase 0 can close as `pending merge`; Phase 1 can start on the session branch.** Entered from main's D-015 during the PR #21 integration merge. Reason: parallel sessions would otherwise idle behind merges they cannot perform.

**D-016 — Synthetic test data is allowed for pipeline and reader tests, and must be labelled.** Accepted (agent decision, 2026-12-29). Reason: the pilot extract cannot be fetched in the sandbox (issue #4, `docs/SANDBOX.md`), but the fusion, compile, pack-index and streaming code can still be exercised on a small pack that `tools/make_test_pack.py` writes: `out/packs/test/P_2_1.dcp`, three roads and two buildings, fixed coordinates, byte-identical on every run. It is not the pilot extract and is never presented as map data. Rules: (a) any step whose Check reads synthetic output says so in its DONE line ("on synthetic data, not the pilot extract"); (b) a step whose Done-when talks about real pilot data (counts above 500 roads, 1000 buildings, coverage percentages) is not ticked on synthetic data; (c) the synthetic pack lives in `out/`, which is git-ignored, and is rebuilt on demand.

**D-022 — Use `origin/main`'s `tools/ready.sh` as it stands; “render check skipped, not verified” wording accepted.** Accepted. Reason: commit `491ee3e` is not in the repo or fetched refs (checked this session), and main’s `ready.sh` already accepts `arena/*` (D-013) and skips the render sub-check with a “skipped: no Godot” line when Godot is missing. Log lines must say the render check was skipped and is not verified; no render is claimed from the sandbox.

**D-023 — `.gitignore` data pattern anchored to the repo root (`/data/`).** Accepted. Renumbered from a session-local D-015 (main’s D-015 is the pending-merge decision). Reason: the unanchored `data/` pattern also ignored `tools/data/*.py` (verified with `git check-ignore` this session); root `data/` stays ignored.


**D-024 — A step is ticked when its Check has run on the exact commit, in the sandbox or on a runner, and the DONE line says where.** Accepted (agent decision, 2026-12-29; renumbered from PR #21's local D-014 during integration, main's D-014 kept above). Reason: some Checks need a display, a GPU, a host or a data file the sandbox cannot reach (issues #3, #4, #11; `docs/SANDBOX.md`). Blocking every such step would stall the project behind hardware it does not control, so the Check runs on a GitHub runner through `.github/workflows/ci.yml`, the result is read back through `api.github.com` (step conclusions, check-run annotations, release bodies), and the DONE line states "on the runner, run <id>, commit <sha>" instead of claiming a local run. A Check that has run nowhere this session is never ticked; it is logged BLOCKED with its exact error.

