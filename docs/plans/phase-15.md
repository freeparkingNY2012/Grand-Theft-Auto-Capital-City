# Draft: Phase 15 — Saves

> Drafted by Planner-E. Ledger adopts this into `backlog/BACKLOG.md` when Phase 14 passes its gate.

## PHASE 15 — Saves

Goal: the player can save and load their session state (position, heading, active vehicle, wanted level, discovered districts, time of day, and settings) to `user://saves/`, with atomic writes, schema versioning, and a round-trip test.

### 15.1 — Save schema and serializer

- [ ] **15.1.1** Define the save format (`save_v1.json`) and atomic writer.
  - Do: create `game/scripts/save_system.gd` with `save_slot(slot_name, state_dict)` and `load_slot(slot_name)`. Write to a temp file and rename so a crash never corrupts an existing save. Include `schema_version = 1`, `timestamp_utc`, `player_pos` (UTM meters), `player_yaw`, `vehicle_id`, `wanted_level`, `time_of_day_s`, and `discovered_tiles`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/SaveTest.tscn out/preview/save_roundtrip.png 10` prints `PASS: SAVE ROUNDTRIP`.
  - Done when: `PASS: SAVE ROUNDTRIP` prints with position, vehicle, and wanted level matching before and after reload.
  - Log: `tools/log.sh DONE 15.1.1 "save_v1 schema and atomic round-trip"`

- [ ] **15.1.2** Corrupted or missing save handling.
  - Do: make `load_slot` return an explicit error dictionary (`{ok: false, reason: ...}`) on missing file, invalid JSON, or unsupported `schema_version` without crashing. Add negative cases to `SaveTest.tscn`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/SaveTest.tscn out/preview/save_negative.png 10` prints `PASS: SAVE NEGATIVE cases=3`.
  - Done when: all 3 negative cases pass.
  - Log: `tools/log.sh DONE 15.1.2 "save error handling verified"`

### 15.2 — Autosave and UI wiring

- [ ] **15.2.1** Autosave on district change and manual save/load from the pause menu.
  - Do: wire `save_system.gd` into the pause menu (Phase 12) for 3 manual slots + 1 autosave slot, and trigger autosave when the player crosses into a new tile/district.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/SaveMenuTest.tscn out/preview/save_menu.png 10` prints `PASS: SAVE MENU slots=4`.
  - Done when: `PASS: SAVE MENU slots=4` prints and the slot list renders in the capture.
  - Log: `tools/log.sh DONE 15.2.1 "autosave and pause menu save slots"`

### 15.3 — Gate

- [ ] **15.3** PHASE 15 GATE.
  - Do: confirm 15.1.1 to 15.2.1 are ticked. Update `docs/STATUS.md` to Phase 16 (Full region).
  - Check: `grep -c "\[ \] \*\*15\.[1-2]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 15.3 "PHASE 15 GATE passed"`
