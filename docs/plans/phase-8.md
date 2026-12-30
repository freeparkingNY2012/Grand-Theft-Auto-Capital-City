# PHASE 8 — Vegetation and street furniture (DRAFT)

Status: **draft by Planner-A**, not yet in `backlog/BACKLOG.md`. Ledger adopts it when the Phase 7 gate (7.6) passes, then copies these steps into the backlog under `## PHASE 8`, keeping the same ids. Decision numbers below are placeholders: Ledger assigns the real `D-` numbers.

Goal: the streets have trees, street lamps, benches, bins, bollards and hydrants. Trees sway in the wind. Far away, trees and furniture drop out or simplify. The frame budget still holds while driving.

Status today (checked 2026-12-29 on `origin/main` 9993839): there is no vegetation or furniture code. `game/world/` has `roads`, `buildings`, `terrain`, `water`, `streaming` only. `docs/tech/DCP1.md` says trees "arrive with their phases and bump `schema`". `docs/TECHNIQUES.md` puts wind shaders, LOD for trees and buildings, and MultiMesh instancing in Phase 8.

Dependencies: Phase 7 gate (7.6) passed. Phase 8 needs the `schema 3` reader from 7.1.2. Terrain heights come from the DTM1 path (Phase 5).

---

## 8.1 — The data

- [ ] **8.1.1** Decide the tree and furniture records for schema 4.
  - Do: write `docs/tech/DCP4.md` with two new record types. `tree`: `x_mm`, `y_mm` (`id`, EPSG:32618), `height_mm`, `crown_mm`, `species` (enum: unknown, broadleaf, conifer), with `src` tags. `furniture`: `x_mm`, `y_mm`, `kind` (enum: lamp, bench, bin, bollard, hydrant), `src` tags. Container stays `DCP1` version 1. Record the decision with the next free number from Ledger (placeholder `D-0NN`).
  - Check: `python3 -m unittest tools/tests/test_docs_paths.py >/dev/null 2>&1 && grep -c "^### \`tree\`\|^### \`furniture\`" docs/tech/DCP4.md` prints `2`.
  - Done when: the count prints `2` and the docs test passes.
  - Log: `tools/log.sh DONE 8.1.1 "DCP4 tree and furniture records agreed"`

- [ ] **8.1.2** Extract trees and furniture from the map data.
  - Do: in `tools/data/extract_pilot.py`, read OSM `natural=tree` points and `highway=street_lamp`, `amenity=bench`, `amenity=waste_basket`, `barrier=bollard`, `emergency=fire_hydrant` points inside the pilot box. Where the data has no lamps, place them by rule every 30 m along roads of class tertiary or higher, seeded by the pack id, with `src` = `PROC`. Print two count lines.
  - Check: `python3 tools/pack/compile.py --pilot | grep -c "lamps placed by rule:"` prints `1`.
  - Done when: the count prints `1` and `python3 -m unittest tools/tests/test_extract_pilot.py` passes.
  - Log: `tools/log.sh DONE 8.1.2 "trees and furniture extracted, lamps placed by rule"`

- [ ] **8.1.3** Carry schema 4 through writer, reader and round trip.
  - Do: extend `tools/pack/compile.py`, the reader under `tools/fuse/`, and `game/world/streaming/dcp1_reader.gd` for `schema 4`. A `schema 3` file must still load with no trees or furniture. Add `tools/tests/test_dcp4_roundtrip.py`.
  - Check: `python3 -m unittest tools/tests/test_dcp4_roundtrip.py tools/tests/test_dcp3_roundtrip.py 2>&1 | tail -1` prints `OK`.
  - Done when: it prints `OK`, and `tools/parity.sh` prints `PARITY OK` on a `schema 4` pack.
  - Log: `tools/log.sh DONE 8.1.3 "tree and furniture records round-trip in schema 4"`

## 8.2 — Trees

- [ ] **8.2.1** Place trees on the ground, not on roads or buildings.
  - Do: `game/world/vegetation/tree_placement.gd`, pure data. Trees from the `tree` records keep their position. Sample the ground height from the heightfield (`game/world/terrain/heightfield.gd`). Drop any tree within 2 m of a road ribbon or a building footprint, and count the drops. Build the scene in `game/scenes/tests/VegetationTest.tscn`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VegetationTest.tscn out/preview/trees.png 10` prints `PASS: TREES placed=` with a count above zero, followed by `on_road=0`.
  - Done when: the line prints with `on_road=0`.
  - Log: `tools/log.sh DONE 8.2.1 "trees placed on ground"`

- [ ] **8.2.2** One draw call per tree type per pack (MultiMesh).
  - Do: `game/world/vegetation/tree_multimesh.gd` builds one `MultiMeshInstance3D` per tree species per pack. Keep the mesh count low: procedural trunk plus crown, no imported assets.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VegetationTest.tscn out/preview/multimesh.png 10` prints `PASS: MULTIMESH instances=` and `draw_calls=`, with `draw_calls` below 10 and `instances` above 0.
  - Done when: the line prints and the draw count is under the limit.
  - Log: `tools/log.sh DONE 8.2.2 "tree multimesh"`

- [ ] **8.2.3** Wind on the trees.
  - Do: `game/world/vegetation/wind.gdshader`, a vertex shader. Sway is zero at the trunk base and grows with height. The test reads the amplitude at base and crown back and checks it.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VegetationTest.tscn out/preview/wind.png 10` prints `PASS: WIND base_amp=0 crown_amp=` followed by a number above zero.
  - Done when: the line prints with `base_amp=0`. Preview GIF (TECHNIQUES, Phase 8) is a follow-up in 8.5.2 if a display is available; otherwise the log records it as `pending`.
  - Log: `tools/log.sh DONE 8.2.3 "wind sway on trees"`

## 8.3 — Street furniture

- [ ] **8.3.1** Lamps, benches, bins, bollards and hydrants from the records only.
  - Do: `game/world/vegetation/furniture_multimesh.gd` draws one MultiMesh per `kind`. Nothing is invented: every piece comes from a `furniture` record.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VegetationTest.tscn out/preview/furniture.png 10` prints `PASS: FURNITURE kinds=` with a count of at least 5.
  - Done when: the line prints with `kinds=` at least 5.
  - Log: `tools/log.sh DONE 8.3.1 "street furniture multimesh"`

- [ ] **8.3.2** Furniture stays on the footway, not in the road.
  - Do: drop any furniture piece that falls inside a road ribbon, and count the drops. Pieces on a sidewalk strip (from 6.5.1) are kept.
  - Check: the same capture prints `PASS: FURNITURE on_road=0`.
  - Done when: the count is zero.
  - Log: `tools/log.sh DONE 8.3.2 "furniture off the road"`

## 8.4 — Detail by distance

- [ ] **8.4.1** Visibility ranges and LOD for trees, furniture and buildings.
  - Do: trees hidden beyond 150 m and replaced by a lower-poly crown between 60 and 150 m. Furniture hidden beyond 60 m. Buildings keep window detail under 200 m and use the plain wall colour beyond it. Values go in `docs/PERFORMANCE.md` as written numbers, not guesses.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VegetationTest.tscn out/preview/lod.png 10` prints `PASS: LOD far_trees=` with a count, which must be `0` beyond 150 m.
  - Done when: the line prints with `far_trees=0`.
  - Log: `tools/log.sh DONE 8.4.1 "visibility ranges and LOD"`

## 8.5 — Frame budget and publish

- [ ] **8.5.1** Hold the budget with trees and furniture on.
  - Do: run `FrameProbe` over the pilot with trees, furniture and LOD on, at the `docs/PERFORMANCE.md` resolution. Write the numbers to `reports/` and quote them in the log. The sandbox has no GPU, so this runs on the runner.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/FrameProbe.tscn out/preview/vegetation_frame.png 300` prints `PASS: FRAME` and a p95 under the budget.
  - Done when: it prints and the p95 is under budget, or the step records `BLOCKED` with the measured value.
  - Log: `tools/log.sh DONE 8.5.1 "vegetation inside the frame budget"`

- [ ] **8.5.2** Publish the vegetation preview.
  - Do: add `VegetationTest` captures to `tools/preview_scenes.txt`, then publish the next `preview-NNNN` tag following `docs/RELEASES.md`. Never reuse a tag. Add the wind preview GIF if 8.2.3 was left `pending`.
  - Check: MANUAL — the release exists on GitHub with the vegetation PNGs attached, or the log says `preview pending` with the exact blocker.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 8.5.2 "vegetation preview released: <link>"`

## 8.6 — Gate

- [ ] **8.6** PHASE 8 GATE.
  - Do: confirm 8.1.1 to 8.5.2 are ticked. Update `docs/STATUS.md` to Phase 9 (lighting and atmosphere).
  - Check: `grep -c "^- \[ \] \*\*8\.[1-5]" backlog/BACKLOG.md` prints `0` (the pattern stops at `8.5`, so it cannot count this gate's own line).
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 8.6 "PHASE 8 GATE passed"`
