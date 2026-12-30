# Performance budgets (provisional)

These are targets until the bench (task 14) measures them on the GPU machine. Change a number only with a measurement in the commit message and in docs/LOG.md.

| Tier | Frame target | Draw calls | Triangles | Pack cache |
|---|---|---|---|---|
| low | 33 ms | 2,500 | 2 M | 512 MB |
| medium | 16.7 ms | 4,000 | 4 M | 1 GB |
| high | 16.7 ms | 6,000 | 8 M | 2 GB |
| ultra | 16.7 ms | 8,000 | 12 M | 3 GB |

Main-thread work per frame: pack commit at most 2 ms; streaming decisions at most 0.2 ms. No single frame over 50 ms during normal driving.

The sandbox has no GPU. Sandbox numbers are a regression signal only.

## Step 6.7.2 frame budget: how to reproduce (PERF-1, Perf)

Status (updated 16:30 UTC, PERF-5): the owner chose option (b) on 2026-12-30: the llvmpipe number is a regression signal, not a GPU measurement. Under WF-2 (D-058) Pace decides owner-only items, and Pace ticked 6.7.2 provisionally at about 15:36 UTC with the outcome BLOCKED and the measured value (see the section below). Perf does not change that tick. A budget change (option c) needs a GPU machine, which is an owner action.

### The command

```
tools/frame_budget.sh 1 300     # one run, 300 timed frames
tools/frame_budget.sh 5 300     # five runs, prints a p95 summary
```

The script does what the CI step `Frame budget over the pilot with roads on (6.7.2)` does, in the same order:

1. `tools/get_godot.sh` (Godot 4.4.1 into `tools/bin/godot`), then `tools/synthetic/clean_geojson.py`, `tools/fuse/run.py --pilot --twice`, `tools/pack/compile.py --pilot`, `tools/pack/verify.py out/packs/pilot`.
2. `tools/make_test_terrain.py` and `tools/make_test_water.py` (the synthetic D-016 fixtures; CI runs them earlier in the job).
3. `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/FrameProbePilot.tscn out/preview/roads_frame_runN.png 300`, once per run.

Needs: `xvfb-run`, `python3` with pyyaml, and about 2.5 minutes for one run plus setup. Nothing is written to git: `data/`, `out/` and `tools/bin/` are ignored.

### The scene and the measurement

- **Scene:** `game/scenes/tests/FrameProbePilot.tscn`, script `game/scripts/frame_probe_pilot.gd`. It instances `PilotStreamed` with `kerbs_on = true`, waits for `streamed_ready`, skips 30 warm-up frames, then times 300 frames (`_process` delta).
- **Budget printed:** 16.7 ms (medium tier, table above). The line is `PASS: FRAME` when p95 is at or under budget and `MEASURED: FRAME OVER BUDGET` when it is over. The CI step fails only on a crash or a missing line, so an over-budget result is recorded, not red.
- **Data:** the **synthetic** D-016 fixtures that CI builds (2 packs, 2 roads, 2 buildings, 26 terrain tiles, 4 water polygons). The repo has no real OSM extract. So the scene is a small test city, not the full pilot, and the frame cost on the real pilot is **UNVERIFIED**.
- **Where it ran:** llvmpipe (Mesa 25.0.7, software renderer). Not a GPU number.

### Results

| Run | Commit | Machine | p95 (ms) | p50 (ms) | worst (ms) | Status |
|---|---|---|---|---|---|---|
| CI run 52699858166, job 163096354346, step "Frame budget ... (6.7.2)" | 6d9d30b | GitHub `ubuntu-latest` runner, llvmpipe | **104.11** | 100.00 | 115.49 | VERIFIED: read from the job log via the API this session (`MEASURED: FRAME OVER BUDGET ... frames=300 kerb_packs=2`) |
| Sandbox, `tools/shot.sh` (4 runs plus 1 repeat) | f137570 | 2 vCPU Intel Xeon 2.60 GHz, 2 GB RAM, Godot 4.4.1, Xvfb | 142.42, 144.54, 145.83, 143.78, 144.07 | 132.69 to 133.36 | 147.62 to 149.61 | VERIFIED: logs in this session |
| Sandbox, `tools/frame_budget.sh 2 300` | f137570 | same | 144.44, 143.74 | 133.33 | 147.61, 148.10 | VERIFIED: logs in this session |
| Sandbox, `tools/frame_budget.sh 2 300` (worktree) | 6d9d30b | same | 141.67, 144.44 | 135.71, 133.33 | 149.48, 148.84 | VERIFIED: logs in this session |

Sandbox summary, 7 runs on f137570: p95 mean 144.12 ms, min 142.42, max 145.83, standard deviation 1.03 ms (n=7; counted from the logs with Python `statistics`).

### CI spread on main (PERF-2, recounted with `tools/frame_ci_samples.py`)

Window note (PERF-4, same tool, later window): the table above covers the runs from 13:08 to 14:48 UTC. A recount of the 29 successful ci runs on main from 14:50 to 15:42 UTC (`python3 tools/frame_ci_samples.py 30`, VERIFIED this session) gives min 69.44, median 116.38, mean 110.79, max 141.67 ms, stdev 20.17 ms; 29 of 29 over 16.7 ms. The newer window's max (141.67 ms, run 52779333617, commit 130cf43) is a CI value, not a sandbox one. The larger window is the one to quote.

The single CI run above (104.11 ms) is one sample, not the CI number. The recount of the last 28 successful ci runs on main (`GH_TOKEN=... python3 tools/frame_ci_samples.py 28`, read from the `ready` job logs through the API, all VERIFIED this session):

| Samples | min p95 | median p95 | mean p95 | max p95 | stdev | runs over 16.7 ms |
|---|---|---|---|---|---|---|
| 28 (runs 52756440170 to 52773739193, 13:08 to 14:48 UTC) | 70.51 ms | 110.85 ms | 108.94 ms | 131.82 ms | 19.43 ms | 28 of 28 |

Two things stand out:

- **Same code, different numbers.** Many adjacent runs have an identical `game/` tree. For example run 52772057997 (95fa417) gave p95 70.51 ms and its older neighbour run 52771782386 (4013667) gave 122.43 ms; both trees are the same. So the spread of roughly 70 to 130 ms is noise on the runner, not a code change. (The script's "game/ same as older sample" column shows this for every row.)
- **The sandbox sits above the CI range.** Sandbox p95 was 141.67 to 145.83 ms on every run here, above the CI maximum of 131.82 ms. Why is not measured (CPU count, llvmpipe build and load are all candidates). UNVERIFIED.

So the 6.7.2 number is not a single fixed value. Any budget decision needs the spread, and a GPU run (owner action) is the only way to get a GPU number.

What these numbers mean, stated carefully:

- **Repeatable here.** The sandbox p95 spread is about 3.4 ms across runs on one commit. CI is not repeatable at that level (see the spread above).
- **Same code, different machine.** The sandbox gives p95 about 142 to 146 ms on 6d9d30b and f137570 alike, and CI gives 70 to 132 ms on the same code. The commit does not explain the gap. Why the sandbox sits higher is **UNVERIFIED**; it is not measured.
- **Both are over 16.7 ms.** Neither machine meets the medium-tier target on this scene. Both are llvmpipe, so neither says anything about a GPU.
- Earlier sandbox runs recorded in `docs/LOG.md` (Port-Roads 07:02 UTC: p95 144.28 with kerbs, 143.91 without) agree with the sandbox numbers above. The kerb toggle made no measurable difference on this scene.

### Caveats

- The probe reads frame time as `_process` delta, so it includes the whole frame, and llvmpipe runs the GPU work on the CPU. Frame interval is not GPU time (the FrameBudget tool's own docs say the same, see `docs/tech/REUSE.md` Task 3).
- The synthetic scene has very few roads and buildings. A heavier pilot could be slower, and a GPU could be faster. Neither is measured.
- Godot prints `ERROR: Condition "err != 1" ... Returning: -1` about 43 times per run, and a `libpulse.so.0` line. They come from the probe run in the sandbox and are not investigated here; the FRAME line is still printed and the screenshot is written.
- The probe's HUD label overlaps the pilot's own label at the top-left of `roads_frame.png` (both draw there). Cosmetic; the FRAME line is in the log.

### Re-measure on current main (PERF-3)

The sandbox probe was run again after `game/` changed on main (the water fix and culling change). Command: `tools/frame_budget.sh 2 300`, Godot 4.4.1, llvmpipe. Run on commit 85f2d36; the `game/` and `tools/` trees there equal 82b1c90 (only LOG and this file differ), so the code measured is the code on main at 82b1c90.

| Run | Commit | p95 (ms) | p50 (ms) | worst (ms) | Status |
|---|---|---|---|---|---|
| 1 | 85f2d36 | 143.15 | 133.33 | 148.68 | VERIFIED: `MEASURED: FRAME OVER BUDGET` line in this session |
| 2 | 85f2d36 | 144.44 | 133.33 | 149.63 | VERIFIED: same |

The sandbox p95 is unchanged within the earlier range (141.67 to 145.83 ms). It is still above the CI range (70.51 to 131.82 ms, PERF-2). Neither says anything about a GPU.

### 6.7.2 provisional tick (Pace, Workflow v2, D-058)

Pace ticked 6.7.2 provisionally on 2026-12-30 (about 15:40 UTC), as the owner directed on #136 under D-058. The tick records the step's own Done-when outcome, `BLOCKED` with the measured value. It does not say the budget is met.

Recount for this tick, `python3 tools/frame_ci_samples.py 28` (VERIFIED this session, 2026-12-30 about 15:40 UTC, runs 52773404146 to 52778190862):

| Samples | min p95 | median p95 | mean p95 | max p95 | stdev | runs over 16.7 ms |
|---|---|---|---|---|---|---|
| 28 (llvmpipe CI, main) | 69.44 ms | 120.41 ms | 111.84 ms | 141.67 ms | 20.55 ms | 28 of 28 |

Undo: `git revert` the commit that carries this tick. The number above is a regression signal on llvmpipe, not a GPU measurement. The budget (medium tier, 16.7 ms) is not met on this scene.

### Next (Perf)

- Option (c), a budget change, needs a measurement on a GPU machine. That is an owner action and is requested on #136. No budget number is changed in this file.
- 6.7.2: the provisional tick is Pace's under D-058 (see above). Perf does not change it.
