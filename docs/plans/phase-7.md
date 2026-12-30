# PHASE 7 — Buildings in detail (DRAFT)

Status: **draft by Planner-A**, not yet in `backlog/BACKLOG.md`. Ledger adopts it when the Phase 6 gate (6.8) passes, then copies these steps into the backlog under `## PHASE 7`, keeping the same ids. Decision numbers below are placeholders: Ledger assigns the real `D-` numbers.

Goal: buildings stop being grey extrusions. Each one has a roof, floors and windows, and a facade chosen from data (with a seeded procedural fallback), and the frame budget still holds while driving.

Status today (checked 2026-12-29 on `origin/main` 9993839): `game/world/buildings/building_mesh.gd` extrudes each footprint to `height_mm` (fallback 10 m) in one flat colour per building. The `building` record (`docs/tech/DCP1.md` §4.2) has `height_mm`, `levels`, `name` only. There is no roof, facade, or building-class field.

Dependencies: Phase 6 gate (6.8) passed. Phase 7 uses the `schema 2` reader that 6.1.2 adds.

---

## 7.1 — The building tags

- [ ] **7.1.1** Decide the building fields for schema 3.
  - Do: write `docs/tech/DCP3.md` listing the new fields for the `building` record, each with kind, unit and `src` tag: `class` (enum from OSM `building=*`, e.g. house, apartments, commercial, office, civic, other), `roof_shape` (enum: flat, gabled, hipped, unknown), `roof_colour` (colour as packed `0xRRGGBB`, `i`), `facade` (enum: brick, concrete, glass, stone, unknown). Add `src_class`, `src_roof_shape`, `src_roof_colour`, `src_facade`. Container stays `DCP1` version 1. `schema 2` files stay readable with the new fields defaulted. Record the decision with the next free number from Ledger (placeholder `D-0NN`).
  - Check: `python3 -m unittest tools/tests/test_docs_paths.py >/dev/null 2>&1 && grep -c "^| \`roof_shape\`" docs/tech/DCP3.md` prints `1`.
  - Done when: the count prints `1` and the docs test passes.
  - Log: `tools/log.sh DONE 7.1.1 "DCP3 building fields agreed"`

- [ ] **7.1.2** Carry the schema 3 fields through writer, reader and round trip.
  - Do: extend `tools/pack/compile.py` (writer), the reader under `tools/fuse/`, and `game/world/streaming/dcp1_reader.gd` for `schema 3`. A `schema 2` file must still load, with the new fields set to `unknown` or `0`. Add `tools/tests/test_dcp3_roundtrip.py`.
  - Check: `python3 -m unittest tools/tests/test_dcp3_roundtrip.py tools/tests/test_dcp2_roundtrip.py 2>&1 | tail -1` prints `OK`.
  - Done when: it prints `OK`, and a `schema 2` fixture still reads in the Godot reader test (`tools/parity.sh` prints `PARITY OK`).
  - Log: `tools/log.sh DONE 7.1.2 "building fields round-trip in schema 3"`

- [ ] **7.1.3** Extract the building tags, and fill the gaps from data first.
  - Do: widen the building keys in `tools/data/extract_pilot.py`. Derive `levels` from `height / 3.2 m` when OSM has no `building:levels`. Set `roof_shape` by class (commercial and office flat, house gabled). Mark every derived value `PROC`. Print one count line.
  - Check: `python3 tools/pack/compile.py --pilot | grep -c "building roof from class:"` prints `1`.
  - Done when: the count prints `1` and `python3 -m unittest tools/tests/test_extract_pilot.py` passes.
  - Log: `tools/log.sh DONE 7.1.3 "building tags extracted, PROC gaps filled"`

## 7.2 — Facades

- [ ] **7.2.1** Procedural facade shader.
  - Do: create `game/world/buildings/facade.gdshader`. Windows are a grid from `levels` (rows) and the wall length (columns, about 3.5 m bays). Palette comes from `facade` (brick, concrete, glass, stone). No textures. The shader is applied to the walls only, and the roof keeps its own colour.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BuildingsTest.tscn out/preview/facades.png 10` prints `PASS: FACADE types=` with a count of at least 3.
  - Done when: `PASS: FACADE` prints with `types=` at least 3.
  - Log: `tools/log.sh DONE 7.2.1 "procedural facade shader"`

- [ ] **7.2.2** Window layout as pure data.
  - Do: create `game/world/buildings/facade_layout.gd`, a pure function that takes `levels` and wall length and returns the window rows and columns. It runs on the worker thread like `building_mesh.gd`. Unit-test it in `BuildingsTest` for a fixed input.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BuildingsTest.tscn out/preview/facade_layout.png 10` prints `PASS: FACADE LAYOUT windows=` with a count above zero.
  - Done when: the count prints.
  - Log: `tools/log.sh DONE 7.2.2 "facade layout as pure data"`

## 7.3 — Roofs

- [ ] **7.3.1** Roof shapes from the footprint.
  - Do: create `game/world/buildings/roof_mesh.gd`. Flat roof with a 0.6 m parapet, gabled roof on the short axis, hipped roof for near-square footprints. Anything unknown or non-convex falls back to flat. Built in the same worker pass as the walls.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BuildingsTest.tscn out/preview/roofs.png 10` prints `PASS: ROOFS shapes=` with a count of at least 3.
  - Done when: the count prints.
  - Log: `tools/log.sh DONE 7.3.1 "roof shapes"`

- [ ] **7.3.2** Roof colour from data, then from the palette.
  - Do: use `roof_colour` when the pack has it. Otherwise pick from a seeded palette keyed to the building id. Print how many came from data and how many from the palette. Aerial sampling (TECHNIQUES, Phase 7) is out of scope here: no aerial source is in `config/sources.yaml`. Record it as `BLOCKED` with that reason, not as done.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BuildingsTest.tscn out/preview/roof_colour.png 10` prints `PASS: ROOF COLOUR tagged=` followed by a count.
  - Done when: the line prints with both counts.
  - Log: `tools/log.sh DONE 7.3.2 "roof colour from data or palette"`

## 7.4 — Building types

- [ ] **7.4.1** Three building types side by side.
  - Do: house, commercial and civic each get their own facade and roof rules from the class field. Add the three to `BuildingsTest` so one picture shows all three.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BuildingsTest.tscn out/preview/building_types.png 10` prints `PASS: BUILDING TYPES types=3`.
  - Done when: the line prints with `types=3`.
  - Log: `tools/log.sh DONE 7.4.1 "three building types"`

- [ ] **7.4.2** Seeded tint so a block does not look copied.
  - Do: a small per-building tint from the building id (seeded, deterministic). Same input gives the same tint on every run.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/BuildingsTest.tscn out/preview/tints.png 10` prints `PASS: BUILDING TINT distinct=` with a count above 10.
  - Done when: the count prints.
  - Log: `tools/log.sh DONE 7.4.2 "seeded building tint"`

## 7.5 — Frame budget and publish

- [ ] **7.5.1** Hold the budget with facades and roofs on.
  - Do: run `FrameProbe` over the pilot with the facade and roof code on, at the `docs/PERFORMANCE.md` resolution. Write the numbers to `reports/` and quote them in the log. The sandbox has no GPU, so this runs on the runner.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/FrameProbe.tscn out/preview/buildings_frame.png 300` prints `PASS: FRAME` and a p95 under the budget.
  - Done when: it prints and the p95 is under budget, or the step records `BLOCKED` with the measured value.
  - Log: `tools/log.sh DONE 7.5.1 "buildings inside the frame budget"`

- [ ] **7.5.2** Publish the building preview.
  - Do: add `BuildingsTest` captures to `tools/preview_scenes.txt`, then publish the next `preview-NNNN` tag following `docs/RELEASES.md`. Never reuse a tag.
  - Check: MANUAL — the release exists on GitHub with the building PNGs attached, or the log says `preview pending` with the exact blocker.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 7.5.2 "building preview released: <link>"`

## 7.6 — Gate

- [ ] **7.6** PHASE 7 GATE.
  - Do: confirm 7.1.1 to 7.5.2 are ticked. Update `docs/STATUS.md` to Phase 8 (vegetation and street furniture).
  - Check: `grep -c "^- \[ \] \*\*7\.[1-5]" backlog/BACKLOG.md` prints `0` (the pattern stops at `7.5`, so it cannot count this gate's own line).
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 7.6 "PHASE 7 GATE passed"`
