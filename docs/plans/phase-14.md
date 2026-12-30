# PHASE 14 — Performance and quality tiers (DRAFT)

Status: **draft by Planner-D**, not yet in `backlog/BACKLOG.md`. Ledger adopts it when the Phase 13 gate (13.6, Audio) passes, then copies these steps into the backlog under `## PHASE 14` with the same ids. Decision numbers below are placeholders: Ledger assigns the real `D-` numbers. Nothing here is claimed or started.

Goal: each quality tier (low, medium, high, ultra) holds its frame target and its draw-call, triangle and pack-cache budgets, measured on the owner's GPU machine. The game picks the best tier the machine can hold. The sandbox and the runner keep a regression baseline, which catches large slowdowns but does not prove a frame target.

Status today (checked 2026-12-29 on `origin/main` `f156099`, PR #161): `tools/bench.sh` is a placeholder that prints `not implemented yet` and exits 2. `game/scripts/frame_probe.gd` runs 300 frames and prints `FRAME PROBE` with `worst`, `median`, `mean` and `over50`; it does not print a 95th percentile on main. **Changed by PR #152 (step 6.7.2, CLOSED UNMERGED, last head `e43c1f5`; not on main):** that PR rewrites `tools/bench.sh` as a frame-budget wrapper around `FrameProbe`, and the probe prints `PASS: FRAME frames=300 p95=… ms worst=… ms mean=… ms median=… ms over50=N budget_p95_ms=16.7 ms verdict=…`, with a tracked baseline in `reports/bench.txt`. Phase 14 builds on that file; it does not replace it. `docs/PERFORMANCE.md` has four tiers with budgets, marked provisional until this phase measures them. `config/` has no quality file. `game/project.godot` has Forward+, MSAA off, and `scaling_3d/mode=0`.

Dependencies: step 6.7.2 (PR #152, closed unmerged) must land on main before 14.1.1, because both steps change `tools/bench.sh`. Phase 7 (facade textures, for 14.3.3), Phase 8 (trees and furniture, for the LOD in 14.3.2), Phase 9 (shadows and lighting, for the cascades in 14.2.2), Phase 11 (traffic, which the `low` cap sets), Phase 13 (audio, which is in the frame cost). Phase 14 is the last phase that changes how everything is drawn, so it runs after all of them.

Conventions used by the Checks (same as Phases 2 to 13):
- Godot test scenes print one line on success: `PASS: <NAME> <key>=<value> ...`. A Check runs the scene with `tools/shot.sh` and counts the PASS line with `grep -c`. A Check prints `1` on success.
- Python Checks use the standard library, or PyYAML the same way `tools/fuse/check_rules.py` already does, so they run in the sandbox as well as on the runner.
- Measurements from the sandbox or runner are labelled as such. They are never written as GPU numbers (`docs/PERFORMANCE.md`: the sandbox numbers are regression-only).
- The GPU-machine steps are marked `[GPU]`, so Relay can list them for the owner. Until they are done they record `BLOCKED` with the value, not a tick.
- The gate's Check counts unticked steps by their three-part id (`14.x.y`), anchored at the start of the line. It cannot count its own two-part line `14.6`, and it does count a later step such as `14.6.1`.
- Bench file names: `reports/gpu_bench_<tier>.csv` for GPU runs and `reports/sandbox_bench_baseline.csv` for the regression baseline. The two patterns do not overlap, so `ls reports/gpu_bench_*.csv` counts only GPU runs.

---

## 14.1 — The bench

- [ ] **14.1.1** A fixed route and a CSV.
  - Do: start only after step 6.7.2 has landed on main (PR #152 is closed unmerged). This step edits the `tools/bench.sh` that #152 leaves; it does not rewrite it. On main today the file is still the exit-2 placeholder, so 6.7.2 merges first, then this step adds the `--tier low|medium|high|ultra` flag. The script runs `game/scenes/tests/BenchTest.tscn` over the fixed route in `tools/bench_route.txt` (600 frames: the same waypoints in the same order on every run), and writes `out/bench/<tier>.csv` with the columns `frame,ms,draw_calls,triangles,pack_mb,main_ms`. The 600-frame route is a different measurement from the 300-frame `FrameProbe` run of 4.5.1 and 6.7.2. Their numbers are never compared with each other, and the summary and the CSV say which one they came from. `pack_mb` is the pack cache in use and `main_ms` is the main-thread time spent on pack commit and streaming. The route file lists its waypoints, and the script refuses to run if the file is missing.
  - Check: `GODOT=tools/bin/godot tools/bench.sh --tier low >/dev/null 2>&1; tail -n +2 out/bench/low.csv | wc -l` prints `600`.
  - Done when: the count prints `600`.
  - Log: `tools/log.sh DONE 14.1.1 "bench route and CSV, 600 frames"`

- [ ] **14.1.2** Draw calls and triangles from the renderer.
  - Do: `BenchTest` reads `RenderingServer.get_rendering_info()` for `RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME` and `RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME` once per frame and writes them to the CSV. These two constants are believed to exist in Godot 4.4.1 but are UNVERIFIED until the runner prints them; if a constant is missing, the step records the Godot error and does not tick.
  - Check: `awk -F, 'NR>1 && $3>0 && $4>0' out/bench/low.csv | wc -l` prints `600`.
  - Done when: the count prints `600`, so every frame has a non-zero draw-call count and a non-zero triangle count.
  - Log: `tools/log.sh DONE 14.1.2 "draw calls and triangles per frame from the renderer"`

- [ ] **14.1.3** Summary with a 95th percentile.
  - Do: create `tools/bench/summarise.py`. It reads one bench CSV and prints one line `PASS: BENCH p95_ms=<x> median_ms=<x> worst_ms=<x> frames=<n>`, and writes `out/bench/summary.md` with the same numbers. The 95th percentile is the nearest-rank value on the `ms` column. It also prints `FAIL: BENCH` and exits 1 when the file has fewer than 600 rows. Create `tools/tests/test_bench_summary.py` with a synthetic CSV whose answer is known.
  - Check: `python3 -m unittest tools/tests/test_bench_summary.py 2>&1 | grep -c "^OK$"` prints `1`.
  - Done when: the count prints `1`, and `python3 tools/bench/summarise.py out/bench/low.csv | grep -c "PASS: BENCH p95_ms="` prints `1` after 14.1.1 has run.
  - Log: `tools/log.sh DONE 14.1.3 "bench summary with p95, unit test OK"`

- [ ] **14.1.4** Sandbox regression baseline.
  - Do: the CI runner (llvmpipe, `gl_compatibility` under xvfb, as in `game/scripts/frame_probe.gd`) runs `tools/bench.sh --tier low` and uploads `out/bench/low.csv`. Commit that file as `reports/sandbox_bench_baseline.csv`, with a header comment line stating the runner and the commit it was measured on. Create `tools/bench/compare.py`, which compares a new CSV with the baseline and prints the number of tiers whose p95 is more than 25% over the baseline. CI fails on any regression over that.
  - Check: `python3 tools/bench/compare.py reports/sandbox_bench_baseline.csv out/bench/low.csv --count` prints `0`.
  - Done when: it prints `0`. If CI cannot run because the Actions billing block is still open (issues #121 and #123), the step records `BLOCKED` and gives Relay one line.
  - Log: `tools/log.sh DONE 14.1.4 "sandbox regression baseline on the CI runner: <p95> ms"`

## 14.2 — Quality tiers

- [ ] **14.2.1** The tier table as config.
  - Do: create `config/quality.yaml` with four tiers, `low`, `medium`, `high` and `ultra`. Each has the frame target, the draw-call cap, the triangle cap, the pack-cache size in MB, the number of shadow cascades (low 1, medium 2, high 3, ultra 4), the render scale and whether TAA is on. The frame, draw-call, triangle and cache numbers are copied from `docs/PERFORMANCE.md` as written; the table writes them as `2,500`, `2 M`, `512 MB` and `1 GB`, and the YAML stores them as plain numbers (`2500`, `2000000`, `512`, `1024`). Create `tools/bench/check_tiers.py`, which parses the table in `docs/PERFORMANCE.md`, converts the units (`,` removed; `M` times 1,000,000; `GB` times 1024 MB), compares it with the YAML and prints the number of values that differ.
  - Check: `python3 tools/bench/check_tiers.py` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 14.2.1 "quality tiers in config, match PERFORMANCE.md"`

- [ ] **14.2.2** Apply a tier while the game runs.
  - Do: create `game/world/quality/quality_tier.gd`. It sets the shadow cascades, the pack-cache limit used by the streaming code, and the draw distance rings from the tier, without a restart. `game/scenes/tests/QualityTest.tscn` applies the four tiers in turn and checks the values it set.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/QualityTest.tscn out/preview/tiers.png 10 | grep -c "PASS: TIERS applied=4"` prints `1`.
  - Done when: the count prints `1`.
  - Log: `tools/log.sh DONE 14.2.2 "tiers applied at run time"`

- [ ] **14.2.3** Auto-tune picks the best tier.
  - Do: create `game/world/quality/auto_tune.gd`, a pure function that takes the measured p95 for each tier and the targets from `config/quality.yaml`, and returns the highest tier whose p95 is at or under its target. On first start the game runs a 120-frame probe at ultra and steps down, stores the result in `user://settings.cfg` under `quality/tier`, and sets `quality/auto=1`. The player can turn auto-tune off in the menu from Phase 12. The chooser is tested with fixed numbers, so the sandbox can run the test. Real measurements come from 14.5.1.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/QualityTest.tscn out/preview/autotune.png 10 | grep -c "PASS: AUTOTUNE chosen=high"` prints `1`. The test feeds the p95 values ultra 22 ms, high 15 ms, medium 12 ms, low 9 ms, so the answer must be `high`.
  - Done when: the count prints `1`.
  - Log: `tools/log.sh DONE 14.2.3 "auto-tune chooser, tested with fixed numbers"`

## 14.3 — Cost of the scene

- [ ] **14.3.1** Occlusion culling behind tall buildings.
  - Do: each building taller than 20 m gets an `OccluderInstance3D` with a `BoxOccluder3D` sized to the inside of its footprint. The occluders are built in the same worker pass as the walls (`game/world/buildings/building_mesh.gd`), grouped one per block, not one per building. `use_occlusion_culling` is switched on in `game/project.godot`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BenchTest.tscn out/preview/occluders.png 10 | grep -c "PASS: OCCLUDERS count=[1-9]"` prints `1`.
  - Done when: the count prints `1`.
  - Log: `tools/log.sh DONE 14.3.1 "occlusion boxes behind tall buildings"`

- [ ] **14.3.2** Far city as a few meshes.
  - Do: a block of about 200 m beyond 1 km is drawn as one merged mesh of roads, buildings and furniture reduced to silhouettes. Beyond 3 km, one mesh per pack. The reduction rules are written in `docs/PERFORMANCE.md` as numbers, not guesses.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BenchTest.tscn out/preview/block_lod.png 10 | grep -c "PASS: BLOCK LOD far_per_pack=1"` prints `1`.
  - Done when: the count prints `1`.
  - Log: `tools/log.sh DONE 14.3.2 "block and pack LOD for the far city"`

- [ ] **14.3.3** Texture arrays with mipmaps.
  - Do: the facade textures from Phase 7 go into one `Texture2DArray` with mipmaps, so a whole block draws in one call per material. The array is built once at start and is not rebuilt per pack.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BenchTest.tscn out/preview/texture_array.png 10 | grep -c "PASS: TEXTURE ARRAY .* mipmaps=1"` prints `1`.
  - Done when: the count prints `1`.
  - Log: `tools/log.sh DONE 14.3.3 "facade texture array with mipmaps"`

## 14.4 — Upscaling and anti-aliasing (high tiers)

- [ ] **14.4.1** Render scale and upscaling per tier.
  - Do: high and ultra render at a lower internal resolution and upscale with FSR 2, with TAA on; low and medium stay at native resolution with the current bilinear mode. The `scaling_3d/mode` value for FSR 2 in Godot 4.4.1 is UNVERIFIED in this draft; the step checks it against the Godot documentation for 4.4.1 and records the value it uses. Set per tier from `config/quality.yaml`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/QualityTest.tscn out/preview/upscale.png 10 | grep -c "PASS: UPSCALE fsr2_tiers=2"` prints `1`.
  - Done when: the count prints `1`.
  - Log: `tools/log.sh DONE 14.4.1 "FSR 2 and TAA on high and ultra"`

- [ ] **14.4.2** `[GPU]` Look at upscaling on the GPU machine.
  - Do: the owner's GPU machine renders ultra with TAA and FSR 2 and at native resolution from the same camera spot. Post one sentence per picture on the PR, with the run ID and byte size of each file, saying whether the upscaled picture shows artefacts on road edges and tree leaves. This is GPU-only and cannot be judged in the sandbox (`docs/TECHNIQUES.md`).
  - Check: `gh pr view <PR> --json comments --jq '[.comments[] | select(.body | startswith("GPU PICTURE ")) ] | length'` prints `2`, where `<PR>` is the PR that carries this step. Each picture comment starts `GPU PICTURE <ultra-taa-fsr2|ultra-native> run=<id> file=<name> bytes=<n>` and then one sentence, so the count is the number of pictures described. The two pictures are the upscaled and the native frame from the same camera spot.
  - Done when: confirmed. Until then the step is `BLOCKED` (owner GPU), and one line goes to Relay.
  - Log: `tools/log.sh DONE 14.4.2 "upscaling checked on the GPU machine"`

## 14.5 — Proof on the GPU machine, and publish

- [ ] **14.5.1** `[GPU]` Bench all four tiers.
  - Do: on the owner's GPU machine, run `tools/bench.sh --tier <tier>` for low, medium, high and ultra, and save each CSV as `reports/gpu_bench_<tier>.csv` with a header comment line stating the GPU, driver, Godot version and commit. Each run uses the same 600-frame route (14.1.1). Quote the p95 of each in `docs/LOG.md`. The numbers in `docs/PERFORMANCE.md` change only with these measurements, in the commit message and in `docs/LOG.md`, as its header rule says.
  - Check: `ls reports/gpu_bench_*.csv | wc -l` prints `4`.
  - Done when: it prints `4`. If the machine is not available, the step records `BLOCKED` with the owner's name for the machine, and is not ticked.
  - Log: `tools/log.sh DONE 14.5.1 "GPU bench: low <p95>, medium <p95>, high <p95>, ultra <p95> ms"`

- [ ] **14.5.2** `[GPU]` Budget held on each tier.
  - Do: `tools/bench/tier_budgets.py` (a separate script from the `summarise.py` of 14.1.3, which only reads one CSV) writes `reports/gpu_bench_summary.md` with one line per tier: `PASS <tier>` when the p95 is at or under the frame target and the draw calls, triangles and pack cache are at or under their caps; otherwise `FAIL <tier>` with the value that failed. A tier that fails keeps its place in the table. It is not moved to a lower budget to pass.
  - Check: `grep -c "^PASS " reports/gpu_bench_summary.md` prints `4`.
  - Done when: it prints `4`. A `FAIL` line means the step is not ticked; the fix goes into a new step under 14.5, and the numbers are not changed to pass.
  - Log: `tools/log.sh DONE 14.5.2 "all four tiers inside their budgets"`

- [ ] **14.5.3** Publish the performance preview.
  - Do: add `BenchTest` captures and `reports/gpu_bench_summary.md` to `tools/preview_scenes.txt` and the release. Publish the next `preview-NNNN` per `docs/RELEASES.md`. The release notes give the table of tiers and say what is known to be over budget, if anything; "none known" only if it is true.
  - Check: `gh release view "$TAG" --json assets --jq '[.assets[].name | select(. == "gpu_bench_summary.md")] | length'` prints `1`, where `$TAG` is the `preview-NNNN` published by this step. The PNG captures are attached too, but the summary is the count that gates. If the release is not published, the log says `preview pending` with the exact blocker and the count is not run.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 14.5.3 "performance preview released: <link>"`

## 14.6 — Gate

- [ ] **14.6** PHASE 14 GATE.
  - Do: confirm 14.1.1 to 14.5.3 are ticked. Update `docs/STATUS.md` to Phase 15 (saves).
  - Check: `grep -cE "^- \[ \] \*\*14\.[0-9]+\.[0-9]+\*\*" backlog/BACKLOG.md` prints `0`. The pattern is anchored and counts three-part ids only, so it cannot match this gate's two-part line `14.6`, and it counts any unticked `14.x.y` step added later. Before Ledger adopts this phase the backlog has no Phase 14 steps, so the count is `0` for that reason only; it means something after adoption.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 14.6 "PHASE 14 GATE passed"`

---

## Decisions this draft asks Ledger to record on adoption

- Quality tier table in `config/quality.yaml`: the frame, draw-call, triangle and cache numbers are the ones in `docs/PERFORMANCE.md`, unchanged. The shadow cascades (1, 2, 3, 4) and the render scales are proposed here, not measured; the GPU bench (14.5.1) decides whether they stay.
- Bench route: 600 frames, the same waypoints every run, in `tools/bench_route.txt`.
- Regression rule: a p95 more than 25% over the sandbox baseline fails CI. This rule is for the runner only and never stands for a GPU number (`docs/PERFORMANCE.md`: the sandbox numbers are a regression signal only). It is a new rule proposed here, not an existing decision.
- On main at `f156099`, `frame_probe.gd` prints `worst`, `median`, `mean` and `over50` and no p95. PR #152 (closed unmerged, last head `e43c1f5`) would change that: the probe then prints `PASS: FRAME frames=300 p95=…`. Cross-references outside this draft are UNVERIFIED here: the Phase 7.5.1 and 8.5.1 Checks that match `PASS: FRAME`, and the Phase 11.4.1 Check that expects `PASS: TRAFFIC FRAME p95_ms=`, live in drafts or backlog sections not on main (`backlog/BACKLOG.md` has Phases 0 to 6 broken down; 7 to 17 are "not yet broken down"). Ledger checks each of them on adoption. Step 14.1.3 reads the bench CSV and does not replace the probe's p95.
- Auto-tune starts at ultra and steps down, chooses the highest tier under target, and can be turned off by the player.
