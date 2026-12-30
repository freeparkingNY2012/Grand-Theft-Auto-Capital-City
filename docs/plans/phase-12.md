# Phase 12 — Menus, map and HUD (DRAFT)

Status: **draft by Planner-C.** Not in `backlog/BACKLOG.md` yet. Ledger adopts it into the backlog when the Phase 11 gate passes. Until then nothing here is claimed or started.

Depends on: Phase 10 (the vehicle's speed), Phase 11 (wanted stars from `game/world/police/wanted_level.gd`, traffic graph from `game/world/traffic/traffic_graph.gd` for routes), Phase 1 (`config/pilot.yaml` bounds for the map).

Conventions used by the Checks (same as Phases 2 to 11):
- Each test scene prints one line on success: `PASS: <NAME> <key>=<value> ...`. On failure it prints `FAIL: <NAME> ...`.
- Checks run the scene with `tools/shot.sh` and count the PASS line with `grep -c`. A Check prints `1` on success.
- The gate counts unticked steps for subphases 12.1 to 12.3 only, so it cannot count its own line `12.4`.
- MANUAL steps (12.4.1, 12.4.2) do not print PASS or a count; they follow the backlog's MANUAL convention and are listed as such in the draft.

Goal: the player can read their speed, wanted level and position on screen, open a map and set a route, and move through a main menu, a pause menu and settings. Every screen works with keyboard and gamepad.

Note on Godot: Forward+ is not available in the sandbox (`docs/SANDBOX.md`), so UI Checks use the `gl_compatibility` renderer through `tools/shot.sh`, the same as the other test scenes.

---

## PHASE 12 — Menus, map and HUD

### 12.1 — HUD

- [ ] **12.1.1** Speed readout bound to the vehicle.
  - Do: create `game/ui/hud/hud.tscn` and `game/ui/hud/hud.gd`. The speed label reads the Phase 10 vehicle's speed in km/h, rounded, updated every frame. Create `game/scenes/tests/HudTest.tscn` that drives a fixture vehicle at three known speeds and records the labels.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/HudTest.tscn out/preview/hud_speed.png 60 | grep -c "PASS: HUD SPEED readings=3 mismatches=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 12.1.1 "HUD speed bound to vehicle"`

- [ ] **12.1.2** Wanted stars on the HUD.
  - Do: the HUD shows 0 to 5 stars from `wanted_level.gd` (11.3.1). Stars hide at 0. The test drives the level 0 to 5 and back.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/HudTest.tscn out/preview/hud_stars.png 60 | grep -c "PASS: HUD STARS shown=0,1,2,3,4,5,0 mismatches=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 12.1.2 "wanted stars on HUD"`

- [ ] **12.1.3** Minimap, north up, inside the keep-near radius.
  - Do: `game/ui/hud/minimap.gd` draws pack roads within a set radius (default 300 m) around the player, using the floating-origin position (`game/world/streaming/floating_origin.gd`), so it never reads world coordinates that have been shifted. Player arrow in the centre.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/HudTest.tscn out/preview/minimap.png 60 | grep -c "PASS: MINIMAP roads=[1-9]"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 12.1.3 "minimap draws roads"`

### 12.2 — Map and route

- [ ] **12.2.1** Full map from the pilot pack.
  - Do: `game/ui/map/full_map.gd`. Shows the `config/pilot.yaml` box with roads, water, and the player marker. Zoom in and out with two steps (1 km and 4 km) and pan with the stick or mouse. Create `game/scenes/tests/MapTest.tscn`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/MapTest.tscn out/preview/map_full.png 30 | grep -c "PASS: MAP markers=1 zoom_steps=2"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 12.2.1 "full map from pilot pack"`

- [ ] **12.2.2** Set a waypoint and draw the route on the traffic graph.
  - Do: clicking a point on the map (or the waypoint key) sets a waypoint. Route is the shortest path on the traffic graph (11.1.1), by drive time, one-way rules respected. Draw the route as a line on the map and as a ribbon on the minimap.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/MapTest.tscn out/preview/map_route.png 30 | grep -c "PASS: ROUTE nodes=[1-9][0-9]* oneway_violations=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 12.2.2 "waypoint route on the graph"`

### 12.3 — Menus and input

- [ ] **12.3.1** Main menu.
  - Do: `game/ui/menu/main_menu.tscn`. Items: New Game, Continue (greyed out until Phase 15 saves exist), Settings, Quit. Focus moves with the keyboard arrows and the gamepad d-pad.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/MenuTest.tscn out/preview/main_menu.png 30 | grep -c "PASS: MENU items=4 focus_cycle=ok"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 12.3.1 "main menu"`

- [ ] **12.3.2** Pause menu stops the world.
  - Do: Escape (or gamepad Start) opens pause; Resume and Quit to menu. While paused, traffic, police and the vehicle do not tick.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/MenuTest.tscn out/preview/pause.png 120 | grep -c "PASS: PAUSE world_ticks_while_paused=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 12.3.2 "pause stops the world"`

- [ ] **12.3.3** Settings saved to the user folder.
  - Do: Settings holds master volume, mouse sensitivity, and the quality tier (the value is stored here and applied in Phase 14). Saved to `user://settings.cfg`. A test writes, reloads, and compares.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/MenuTest.tscn out/preview/settings.png 30 | grep -c "PASS: SETTINGS roundtrip=ok"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 12.3.3 "settings saved and reloaded"`

- [ ] **12.3.4** Every needed action is mapped on keyboard and gamepad.
  - Do: define the actions in `project.godot` (throttle, brake, steer left/right, handbrake, horn, camera, pause, map, waypoint). Each has one keyboard and one gamepad binding. Settings may rebind them.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/MenuTest.tscn out/preview/input.png 10 | grep -c "PASS: INPUT actions=9 missing=0 gamepad=9"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 12.3.4 "input map complete"`

### 12.4 — Look and publish

- [ ] **12.4.1** Look at the screens.
  - Do: open the captures `hud_speed`, `hud_stars`, `minimap`, `map_full`, `map_route`, `main_menu`, `pause`. Each must show its element; a black or empty capture is a failure. Add the captures to `tools/preview_scenes.txt`.
  - Check: MANUAL — one sentence per picture on the PR, with the run ID and byte size of each file.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 12.4.1 "HUD and menu pictures checked"`

- [ ] **12.4.2** Publish the HUD and menu preview.
  - Do: publish the next `preview-NNNN` per `docs/RELEASES.md`.
  - Check: MANUAL — the release exists on GitHub with the PNGs attached, or the log says `preview pending` with the exact blocker.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 12.4.2 "HUD and menu preview released: <link>"`

### 12.5 — Gate

- [ ] **12.5** PHASE 12 GATE.
  - Do: confirm 12.1.1 to 12.4.2 are ticked. Update `docs/STATUS.md` to Phase 13 (audio).
  - Check: `grep -c "\[ \] \*\*12\.[1-4]" backlog/BACKLOG.md` prints `0` (the pattern stops at `12.4`, so it cannot count this gate's own line `12.5`).
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 12.5 "PHASE 12 GATE passed"`

---

## Decisions this draft asks Ledger to record on adoption

- Minimap radius default (300 m) and map zoom steps (1 km, 4 km).
- Which gamepad layout is the default (the Xbox-style mapping in Godot's defaults is assumed).
- Settings keys in `user://settings.cfg` are a contract for Phase 14 (quality tier) and Phase 15 (saves).
