# Phase 7 — Buildings in detail (DRAFT)

Status: **draft by Keeper** (claim `plans-7-8-11`, LOG 2026-12-30 14:58 UTC; the phase 7 and 8 part was released by Pace at 14:53 UTC). Not in `backlog/BACKLOG.md` yet. Ledger adopts it into the backlog when the Phase 6 gate (`6.8`) passes. Until then nothing here is claimed or started. Nothing in this draft has been run in Godot; every Check below is UNVERIFIED until a step runs it.

Depends on: Phase 6 (roads and kerbs, so buildings sit on the same ground and sidewalk rules), and the live streaming work of D-057 (buildings come from live OSM tiles as well as from packs).

What is on main today (VERIFIED by reading the files on main 2256ed9):
- `game/world/buildings/building_mesh.gd` extrudes each footprint ring to its height and gives each building one flat colour (`_tone_for(osm_id)`). Top faces are a triangle fan, which is exact only for convex footprints. A missing height falls back to 10 m.
- DCP1 §4.2 `building` carries `height_mm`, `levels` (with `src_levels`), `name`, and the footprint. It has no roof shape, no facade or colour tag, and no window data.
- No facade, window or roof code exists under `game/`.

Conventions used by the Checks (same as Phases 2 to 6 and 11):
- Each test scene prints one line on success: `PASS: <NAME> <key>=<value> ...`. On failure it prints `FAIL: <NAME> ...`.
- Checks run the scene with `tools/shot.sh` and count the PASS line with `grep -c`. A Check prints `1` on success.
- MANUAL steps do not print PASS; they are listed as MANUAL in the draft.

Goal: buildings read as buildings, not boxes. Each one has storeys, windows, and a roof that matches its shape where the data says so. The build stays on worker threads, and the frame budget in `docs/PERFORMANCE.md` still holds with buildings on.

---

## PHASE 7 — Buildings in detail

### 7.1 — The data a facade needs

- [ ] **7.1.1** Decide which building fields enter the pack.
  - Do: write `docs/tech/DCP3.md` (or extend DCP2 if Ledger prefers) listing the fields facades need: `roof_shape` (OSM `roof:shape`, default `flat`), `building_class` (OSM `building=*` value), and `facade_colour` (OSM `building:colour`, empty when missing). Each field gets kind, unit and a `src` tag. Keep every older `schema` file readable by defaulting the new fields, and never rewrite an existing pack, as in Phase 6.1.1. Record the decision in `docs/DECISIONS.md`.
  - Check: `grep -c "^| \`roof_shape\`" docs/tech/DCP3.md` prints `1`.
  - Done when: it prints `1`.
  - Log: `tools/log.sh DONE 7.1.1 "building fields agreed"`

- [ ] **7.1.2** Carry the new fields through the writer, the reader and the round trip.
  - Do: extend `tools/pack/compile.py` and `game/world/streaming/dcp1_reader.gd` for the new schema. Add `tools/tests/test_dcp3_roundtrip.py` modelled on `test_dcp2_roundtrip.py`. An older pack must still load, with the new fields empty.
  - Check: `python3 -m unittest tools/tests/test_dcp3_roundtrip.py` prints `OK`.
  - Done when: it prints `OK` and an older-schema fixture still reads.
  - Log: `tools/log.sh DONE 7.1.2 "building fields round-trip"`

- [ ] **7.1.3** Derive the values OSM leaves out, and say so.
  - Do: when `levels` is missing, derive it from `height_mm` at one storey per 3.0 m (the constant is written in the code and in DCP3), tagged `PROC`. When both are missing, keep the 10 m fallback in `building_mesh.gd` and tag it `PROC`. Print one count line for each.
  - Check: `python3 -m unittest tools/tests/test_extract_pilot.py` passes and `python3 tools/pack/compile.py --pilot` prints `building levels from height:`.
  - Done when: both hold.
  - Log: `tools/log.sh DONE 7.1.3 "building levels derived and tagged"`

### 7.2 — Facade geometry

- [ ] **7.2.1** Storey bands and a per-building colour.
  - Do: in `game/world/buildings/building_mesh.gd`, split each wall into storeys of 3.0 m so that a band line can show between floors. Use `facade_colour` when present, otherwise the existing `_tone_for(osm_id)` colour. Keep `build_arrays` pure, so it still runs on a WorkerThreadPool thread.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BuildingTest.tscn out/preview/buildings_bands.png 10 | grep -c "PASS: BUILDING BANDS storeys="` prints `1`.
  - Done when: the command prints `1` and the storey count is above zero.
  - Log: `tools/log.sh DONE 7.2.1 "storey bands and facade colour"`

- [ ] **7.2.2** Windows as a procedural material, no image files.
  - Do: one `StandardMaterial3D` (or a shader) per storey count class, with a window grid generated in code. No texture files are added to the repo; the window pattern is written as code and noted in `docs/ASSETS.md`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BuildingTest.tscn out/preview/buildings_windows.png 10 | grep -c "PASS: BUILDING WINDOWS materials="` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 7.2.2 "procedural windows"`

- [ ] **7.2.3** Roof shapes: flat, gable and hip.
  - Do: build a flat roof for `roof_shape=flat` or missing. Build a gable or hip roof only for simple convex footprints (4 points or fewer after simplification). Any other shape falls back to flat and prints a count, so nothing is silently wrong.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BuildingTest.tscn out/preview/buildings_roofs.png 10 | grep -c "PASS: BUILDING ROOFS gable=.* fallback="` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 7.2.3 "roof shapes with flat fallback"`

### 7.3 — Streaming and budget

- [ ] **7.3.1** Live buildings use the same builder.
  - Do: buildings from live OSM tiles (`game/world/streaming/osm_client.gd`, `keep_near.gd`) go through `building_mesh.gd` with the same arrays, and carry the same `src` tags. Attribution stays on screen and in exports (D-057 step E).
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LiveTileTest.tscn out/preview/live_buildings.png 60 | grep -c "PASS: LIVE BUILDINGS tiles="` prints `1`.
  - Done when: the command prints `1` and the count is above zero.
  - Log: `tools/log.sh DONE 7.3.1 "live tiles build facades"`

- [ ] **7.3.2** Hold the budget with buildings on.
  - Do: run the frame probe over the pilot with buildings, roads and kerbs on, using `tools/frame_budget.sh` (PERF-1). Record the numbers in `docs/PERFORMANCE.md`. Sandbox numbers are a regression signal only (no GPU here).
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/FrameProbePilot.tscn out/preview/buildings_frame.png 300` prints `PASS: FRAME` (or `MEASURED: FRAME` with the p95) and a p95 under the budget for the tier the owner names.
  - Done when: it prints and the number is under budget, or the step records `BLOCKED` with the measured value. The owner decides the tier, as for 6.7.2.
  - Log: `tools/log.sh DONE 7.3.2 "buildings inside the frame budget"`

### 7.4 — Look, publish, gate

- [ ] **7.4.1** Publish the building preview.
  - Do: add the building captures to `tools/preview_scenes.txt` and publish a preview release following `docs/RELEASES.md`.
  - Check: MANUAL — the release exists on GitHub with the building PNGs attached, or the log says `preview pending` with the exact blocker.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 7.4.1 "building preview released: <link>"`

- [ ] **7.4** PHASE 7 GATE.
  - Do: confirm 7.1.1 to 7.4.1 are ticked. Update `docs/STATUS.md` to Phase 8 (vegetation and street furniture).
  - Check: `grep -Ec '^- \[ \] \*\*7\.[1-4]\.[0-9]+\*\*' backlog/BACKLOG.md` prints `0`. (The pattern counts the 7.4.x steps, so it cannot skip its own publish step.)
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 7.4 "PHASE 7 GATE passed"`

---

## Decisions this draft asks Ledger to record on adoption

- The new building fields go in DCP3 (or DCP2), not in a side file (7.1.1).
- The storey height of 3.0 m and the rule for derived levels (7.1.3).
- Window patterns are procedural code, not image files (7.2.2).
- Roof shapes beyond flat are limited to simple convex footprints, with a flat fallback that is counted (7.2.3).
