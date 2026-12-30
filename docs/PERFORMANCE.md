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

Status: **6.7.2 stays unticked.** The owner chose option (b) on 2026-12-30: the llvmpipe number is a regression signal, not a GPU measurement, and 6.7.2 ticks only when the owner confirms on #136. A budget change (option c) needs a GPU machine, which is an owner action.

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

What these numbers mean, stated carefully:

- **Repeatable here.** The sandbox p95 spread is about 3.4 ms across runs on one commit.
- **Same code, different machine.** The same commit (6d9d30b) gives p95 about 142 to 144 ms in the sandbox and 104.11 ms on the CI runner. The commit does not explain the gap: the sandbox gives the same value on 6d9d30b and f137570. The likely cause is the machine (CPU count, llvmpipe build), but **that is UNVERIFIED**; it is not measured.
- **Both are over 16.7 ms.** Neither machine meets the medium-tier target on this scene. Both are llvmpipe, so neither says anything about a GPU.
- Earlier sandbox runs recorded in `docs/LOG.md` (Port-Roads 07:02 UTC: p95 144.28 with kerbs, 143.91 without) agree with the sandbox numbers above. The kerb toggle made no measurable difference on this scene.

### Caveats

- The probe reads frame time as `_process` delta, so it includes the whole frame, and llvmpipe runs the GPU work on the CPU. Frame interval is not GPU time (the FrameBudget tool's own docs say the same, see `docs/tech/REUSE.md` Task 3).
- The synthetic scene has very few roads and buildings. A heavier pilot could be slower, and a GPU could be faster. Neither is measured.
- Godot prints `ERROR: Condition "err != 1" ... Returning: -1` about 43 times per run, and a `libpulse.so.0` line. They come from the probe run in the sandbox and are not investigated here; the FRAME line is still printed and the screenshot is written.
- The probe's HUD label overlaps the pilot's own label at the top-left of `roads_frame.png` (both draw there). Cosmetic; the FRAME line is in the log.

### Next (Perf)

- Option (c), a budget change, needs a measurement on a GPU machine. That is an owner action and is requested on #136. No budget number is changed in this file.
- 6.7.2 ticks only when the owner confirms on #136.
