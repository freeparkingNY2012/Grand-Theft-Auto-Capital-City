# Draft: Phase 16 — Full region

> Drafted by Planner-E. Ledger adopts this into `backlog/BACKLOG.md` when Phase 15 passes its gate.

## PHASE 16 — Full region

Goal: scale the offline compiler and runtime streaming from the downtown DC pilot box to the full Baltimore–Washington corridor (`config/region.yaml`, ~74.6 km × 70.3 km, UTM 18N), with verified pack coverage, tile-seam continuity, and streaming memory inside budget.

### 16.1 — Full-region extract and compilation

- [ ] **16.1.1** Partition `config/region.yaml` into the full tile grid and verify manifest counts.
  - Do: run `tools/pack/compile.py --region config/region.yaml` (or shard by sub-box on CI) to produce `DCP1` packs covering the full corridor, plus a `manifest.json` with tile coordinates, byte sizes, and record counts.
  - Check: `python3 tools/pack/verify_manifest.py out/packs/manifest.json` prints `PASS: MANIFEST tiles=` with a count above zero and `errors=0`.
  - Done when: `errors=0` and every non-empty tile in `config/region.yaml` is listed.
  - Log: `tools/log.sh DONE 16.1.1 "full-region pack manifest verified"`

- [ ] **16.1.2** Cross-tile seam check (roads, water, terrain).
  - Do: add `tools/tests/test_region_seams.py` to check that roads, water polygons, and terrain heights at shared tile boundaries match within tolerance across adjacent packs.
  - Check: `python3 tools/tests/test_region_seams.py` prints `PASS: REGION SEAMS mismatches=0`.
  - Done when: `PASS: REGION SEAMS mismatches=0` prints.
  - Log: `tools/log.sh DONE 16.1.2 "full-region tile seams verified"`

### 16.2 — Long-haul streaming stress test

- [ ] **16.2.1** Corridor flyover from Alexandria to Baltimore.
  - Do: add `game/scenes/tests/RegionFlyoverTest.tscn` that teleports/flies the camera along I-95 / US-1 from the south edge to the north edge of `config/region.yaml`, logging loaded pack count, peak cache MB, and frame p95.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/RegionFlyoverTest.tscn out/preview/region_flyover.png 300` prints `PASS: REGION FLYOVER` and `leaked_packs=0`.
  - Done when: `PASS: REGION FLYOVER` prints and pack cache stays within `docs/PERFORMANCE.md` tier budget.
  - Log: `tools/log.sh DONE 16.2.1 "corridor flyover streaming verified"`

### 16.3 — Gate

- [ ] **16.3** PHASE 16 GATE.
  - Do: confirm 16.1.1 to 16.2.1 are ticked. Update `docs/STATUS.md` to Phase 17 (Releases and builds).
  - Check: `grep -c "\[ \] \*\*16\.[1-2]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 16.3 "PHASE 16 GATE passed"`
