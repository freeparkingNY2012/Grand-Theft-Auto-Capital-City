# Phase 8 — Vegetation and street furniture (DRAFT)

Status: **draft by Keeper** (claim `plans-7-8-11`, LOG 2026-12-30 14:58 UTC; the phase 7 and 8 part was released by Pace at 14:53 UTC). Not in `backlog/BACKLOG.md` yet. Ledger adopts it into the backlog when the Phase 7 gate passes. Until then nothing here is claimed or started. Nothing in this draft has been run in Godot; every Check below is UNVERIFIED until a step runs it.

Depends on: Phase 6 (sidewalks and kerbs, which decide where furniture can stand), Phase 7 (the building footprints that placement must keep clear of), and D-057 (the same placement runs on live OSM tiles).

What is on main today (VERIFIED by reading the files on main 2256ed9):
- `docs/tech/DCP1.md` (line 131) says there is no elevation, water or trees yet, and that those record types arrive with their phases and bump `schema`. So there is no tree or furniture record in the pack today.
- `game/world/roads/sidewalk.gd` builds the kerb and footway strips that furniture must avoid or use.
- No vegetation or street-furniture code exists under `game/`.

Conventions used by the Checks (same as Phases 2 to 6 and 11):
- Each test scene prints one line on success: `PASS: <NAME> <key>=<value> ...`. On failure it prints `FAIL: <NAME> ...`.
- Checks run the scene with `tools/shot.sh` and count the PASS line with `grep -c`. A Check prints `1` on success.
- MANUAL steps do not print PASS; they are listed as MANUAL in the draft.

Goal: the streets have trees, street lamps, benches and bins where the map says so, placed so they do not stand in the road or inside a building. Instances stay under the draw-call and triangle limits in `docs/PERFORMANCE.md` for each tier.

Source note: the tags come from OpenStreetMap (ODbL). Attribution stays on screen and in exports, as in D-057 step E.

---

## PHASE 8 — Vegetation and street furniture

### 8.1 — The records

- [ ] **8.1.1** Decide the tree and furniture records.
  - Do: write `docs/tech/DCP3.md` (or the next DCP number Ledger picks) with two record types: `tree` (`osm_id`, position in EPSG:32618 mm, `height_mm` with `src`, `species` as an optional string, `src` tags) and `street_furniture` (`osm_id`, position, `kind` from `highway=street_lamp`, `amenity=bench`, `amenity=waste_basket`, with `src`). Keep every older `schema` file readable by treating the new record types as absent. Record the decision in `docs/DECISIONS.md`.
  - Check: `grep -c "^### \`tree\`" docs/tech/DCP3.md` prints `1` and `grep -c "^### \`street_furniture\`" docs/tech/DCP3.md` prints `1`.
  - Done when: both print `1`.
  - Log: `tools/log.sh DONE 8.1.1 "tree and furniture records agreed"`

- [ ] **8.1.2** Extract, round-trip and count.
  - Do: extend `tools/data/extract_pilot.py` to read `natural=tree` points and the furniture tags listed in 8.1.1. Extend `tools/pack/compile.py` and `game/world/streaming/dcp1_reader.gd`. Print one count line per record type. Add `tools/tests/test_dcp3_trees_roundtrip.py`.
  - Check: `python3 -m unittest tools/tests/test_extract_pilot.py tools/tests/test_dcp3_trees_roundtrip.py` prints `OK`, and `python3 tools/pack/compile.py --pilot` prints `tree records:` and `furniture records:`.
  - Done when: both hold, and an older-schema fixture still reads.
  - Log: `tools/log.sh DONE 8.1.2 "tree and furniture records round-trip"`

- [ ] **8.1.3** Derive the values OSM leaves out, and tag them `PROC`.
  - Do: when a tree has no `height_mm`, use a fixed height by a documented rule (written in the code and in DCP3), tagged `PROC`. Do not invent species. Print one count line for each derived value.
  - Check: `python3 -m unittest tools/tests/test_extract_pilot.py` passes and `python3 tools/pack/compile.py --pilot` prints `tree height from rule:`.
  - Done when: both hold.
  - Log: `tools/log.sh DONE 8.1.3 "tree heights derived and tagged"`

### 8.2 — Placement and geometry

- [ ] **8.2.1** Trees as instanced meshes.
  - Do: create `game/world/vegetation/tree_instances.gd`. Draw trees with one `MultiMeshInstance3D` per tree type, not one node per tree. Trees sit on the terrain height (the heightfield in `game/world/terrain/heightfield.gd`).
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VegetationTest.tscn out/preview/trees.png 10 | grep -c "PASS: TREES instances="` prints `1`.
  - Done when: the command prints `1` and the instance count is above zero.
  - Log: `tools/log.sh DONE 8.2.1 "trees as multimesh instances"`

- [ ] **8.2.2** Street furniture on the sidewalk, not in the road.
  - Do: create `game/world/vegetation/furniture_placer.gd`. Place each furniture item on the sidewalk strip from 6.5.1, and drop it when it lies inside the road ribbon or a building footprint. Count the drops.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VegetationTest.tscn out/preview/furniture.png 10 | grep -c "PASS: FURNITURE placed=.* in_road=0 in_building=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 8.2.2 "furniture on the sidewalk, none in the road"`

- [ ] **8.2.3** Keep trees off roads and buildings.
  - Do: a tree is dropped when it lies inside the road ribbon or a building footprint, with a clearance of 2 m. The same rule runs for live tiles.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VegetationTest.tscn out/preview/tree_clear.png 10 | grep -c "PASS: TREE CLEARANCE violations=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 8.2.3 "trees clear of roads and buildings"`

### 8.3 — Streaming and budget

- [ ] **8.3.1** Vegetation follows the keep-near radius.
  - Do: vegetation for a tile is built when the tile loads at 420 m and freed when it drops beyond 520 m (`game/world/streaming/keep_near.gd`, D-057 step C). Build it on a worker thread, and attach it on the main thread.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LiveTileTest.tscn out/preview/live_trees.png 60 | grep -c "PASS: LIVE VEGETATION tiles="` prints `1`.
  - Done when: the command prints `1` and the count is above zero.
  - Log: `tools/log.sh DONE 8.3.1 "vegetation streams with the tile"`

- [ ] **8.3.2** Instance caps per tier, inside the draw-call budget.
  - Do: cap tree and furniture instances per tier, with the `low` cap as the starting value, so the draw calls stay under the `docs/PERFORMANCE.md` limit for that tier (low: 2,500 draw calls). Record the caps in `docs/PERFORMANCE.md`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VegetationTest.tscn out/preview/veg_caps.png 10 | grep -c "PASS: VEGETATION CAP draws<=2500"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 8.3.2 "vegetation caps per tier"`

- [ ] **8.3.3** Hold the budget with vegetation on.
  - Do: run `tools/frame_budget.sh` (PERF-1) over the pilot with trees and furniture on. Record the numbers in `docs/PERFORMANCE.md`. Sandbox numbers are a regression signal only (no GPU here).
  - Check: `PASS: FRAME` or `MEASURED: FRAME` with the p95, as in 7.3.2, under the budget for the tier the owner names.
  - Done when: it prints and the number is under budget, or the step records `BLOCKED` with the measured value.
  - Log: `tools/log.sh DONE 8.3.3 "vegetation inside the frame budget"`

### 8.4 — Look, publish, gate

- [ ] **8.4.1** Publish the vegetation preview.
  - Do: add the vegetation captures to `tools/preview_scenes.txt` and publish a preview release following `docs/RELEASES.md`.
  - Check: MANUAL — the release exists on GitHub with the vegetation PNGs attached, or the log says `preview pending` with the exact blocker.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 8.4.1 "vegetation preview released: <link>"`

- [ ] **8.4** PHASE 8 GATE.
  - Do: confirm 8.1.1 to 8.4.1 are ticked. Update `docs/STATUS.md` to Phase 9 (lighting and atmosphere).
  - Check: `grep -Ec '^- \[ \] \*\*8\.[1-4]\.[0-9]+\*\*' backlog/BACKLOG.md` prints `0`. (The pattern counts the 8.4.x steps, so it cannot skip its own publish step.)
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 8.4 "PHASE 8 GATE passed"`

---

## Decisions this draft asks Ledger to record on adoption

- The tree and furniture records go in DCP3 (or the next DCP number), with `schema` bumped (8.1.1).
- The tree height rule and the furniture kinds (8.1.1, 8.1.3).
- Species is not invented; it stays empty unless OSM gives it (8.1.3).
- Clearances: 2 m from road ribbons and building footprints (8.2.3).
- Instance caps per tier, starting from the `low` tier (8.3.2).
