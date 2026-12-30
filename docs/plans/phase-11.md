# Phase 11 — Traffic and police (DRAFT)

Status: **draft by Planner-C.** Not in `backlog/BACKLOG.md` yet. Ledger adopts it into the backlog when the Phase 10 gate (Vehicles) passes. Until then nothing here is claimed or started.

Depends on: Phase 6 (road tags and junctions, `docs/tech/DCP2.md`), Phase 10 (a drivable vehicle scene; its scene path and speed property are not yet decided, so every step that names one says "the Phase 10 vehicle" and Ledger fills the name on adoption).

Conventions used by the Checks (same as Phases 2 to 6):
- Each test scene prints one line on success: `PASS: <NAME> <key>=<value> ...`. On failure it prints `FAIL: <NAME> ...`.
- Checks run the scene with `tools/shot.sh` and count the PASS line with `grep -c`. A Check prints `1` on success.
- The gate's Check counts unticked steps only for subphases 11.1 to 11.4, so it cannot count its own line `11.5`.
- MANUAL steps (11.4.2) do not print PASS or a count; they follow the backlog's existing MANUAL convention and are listed as such in the draft.

Goal: cars on the road move along the lanes, obey one-way streets and signals, and a wanted level brings police cars that chase and give up. Everything stays inside the frame budget in `docs/PERFORMANCE.md`.

---

## PHASE 11 — Traffic and police

### 11.1 — The drivable graph

- [ ] **11.1.1** Build a lane graph from the road records.
  - Do: create `game/world/traffic/traffic_graph.gd`. A pure static function `build(roads: Array) -> Dictionary` turns each road into directed lane edges (both ways unless `oneway` is set), with nodes at road ends and junctions (from 6.3.1). Each edge stores length in metres and `maxspeed_kmh` (default by `highway` class when the tag is missing). Create `game/scenes/tests/TrafficTest.tscn` with a script that builds the graph for the pilot pack.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/TrafficTest.tscn out/preview/traffic_graph.png 10 | grep -c "PASS: TRAFFIC GRAPH nodes="` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 11.1.1 "traffic graph built from roads"`

- [ ] **11.1.2** One-way streets and speeds are respected by the graph.
  - Do: extend `TrafficTest` with a fixture of one one-way road and one two-way road. Assert no edge goes against `oneway`, and every edge speed is above 0 and at most 130 km/h.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/TrafficTest.tscn out/preview/traffic_oneway.png 10 | grep -c "PASS: TRAFFIC ONEWAY violations=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 11.1.2 "one-way and speed rules hold in the graph"`

### 11.2 — Traffic cars and signals

- [ ] **11.2.1** Spawn traffic cars near the player, under a cap.
  - Do: create `game/world/traffic/traffic_spawner.gd`. Spawn cars on graph edges inside the keep-near radius (`game/world/streaming/keep_near.gd`), never in view of the camera, and despawn them outside it. The cap is per quality tier from `docs/PERFORMANCE.md` (the `low` tier value is the starting cap; Phase 14 raises it).
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/TrafficTest.tscn out/preview/traffic_spawn.png 300 | grep -c "PASS: TRAFFIC SPAWN cars="` prints `1`.
  - Done when: the command prints `1` and the printed count is above zero and at most the cap.
  - Log: `tools/log.sh DONE 11.2.1 "traffic spawns under the cap"`

- [ ] **11.2.2** Cars follow their lane and keep a gap.
  - Do: `game/world/traffic/traffic_car.gd` follows the edge polyline, slows for the car in front (minimum gap 8 m, time gap 1.5 s), and never leaves the lane. Log every pair of cars closer than 2 m.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/TrafficTest.tscn out/preview/traffic_follow.png 600 | grep -c "PASS: TRAFFIC FOLLOW overlaps=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 11.2.2 "lane following, no overlaps"`

- [ ] **11.2.3** Traffic signals at junctions.
  - Do: `game/world/traffic/traffic_signal.gd`. Each junction with 3 or more arms gets a fixed two-phase cycle (green 20 s, amber 3 s, all-red 1 s). Cars stop on red and do not enter the junction. The cycle is deterministic from the junction id, so two runs match.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/TrafficTest.tscn out/preview/traffic_signal.png 900 | grep -c "PASS: TRAFFIC SIGNALS cycles=.* red_violations=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 11.2.3 "signals cycle, no red-light entries"`

### 11.3 — Wanted level and police

- [ ] **11.3.1** Wanted level state machine, 0 to 5 stars.
  - Do: create `game/world/police/wanted_level.gd`, a pure class with `add_crime(severity)`, `tick(delta, seen_by_police)`, and `stars`. Stars rise on crime, and decay only while not seen for 30 s. Write `game/scenes/tests/PoliceTest.tscn` with a table of at least 12 cases.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/PoliceTest.tscn out/preview/wanted.png 10 | grep -c "PASS: WANTED cases=12 failed=0"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 11.3.1 "wanted state machine"`

- [ ] **11.3.2** Crimes come from the world, not from a button.
  - Do: ramming a traffic car or a police car adds 1 star; a crash above 30 km/h adds 2. Each crime event is recorded with its source. The rules live in `config/police.yaml` (create it) so they can change without code.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/PoliceTest.tscn out/preview/crime.png 60 | grep -c "PASS: CRIME events=.* from_config=1"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 11.3.2 "crime events from config"`

- [ ] **11.3.3** Police cars spawn and chase at the wanted level.
  - Do: `game/world/police/police_unit.gd`. At 1 star one unit, at 3 stars up to four, at 5 stars roadblocks at the next signal. Units drive the graph at up to 1.2 times the local speed limit and lose the player after 20 s out of sight.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/PoliceTest.tscn out/preview/police_chase.png 600 | grep -c "PASS: POLICE SPAWN units_at_3=4"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 11.3.3 "police spawn and chase"`

- [ ] **11.3.4** Police give up and the level decays.
  - Do: after the 20 s lost timer ends, units return to traffic and the wanted level drops one star per 30 s unseen. Count that the level reaches 0.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/PoliceTest.tscn out/preview/police_decay.png 1800 | grep -c "PASS: POLICE DECAY reached_zero=1"` prints `1`.
  - Done when: the command prints `1`.
  - Log: `tools/log.sh DONE 11.3.4 "police give up, wanted decays"`

### 11.4 — Budget and look

- [ ] **11.4.1** Hold the frame budget with traffic and police running.
  - Do: run the pilot with traffic at the `low` cap and a 3-star chase, and time 300 frames. Add the p95 print in a traffic-specific scene, `game/scenes/tests/TrafficFrame.tscn`. Do not rely on `game/scripts/frame_probe.gd`: it prints `FRAME PROBE worst=... over50=N frames=N` and no p95 (found by Planner-D on PR #153). Record the p95 in `docs/LOG.md`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/TrafficFrame.tscn out/preview/traffic_frame.png 300 | grep -c "PASS: TRAFFIC FRAME p95_ms="` prints `1`.
  - Done when: the command prints `1`. If the p95 is over the 33 ms `low` budget, the step is `BLOCKED` with the measured value, not ticked.
  - Log: `tools/log.sh DONE 11.4.1 "traffic and police inside budget: <p95> ms"`

- [ ] **11.4.2** Publish the traffic preview.
  - Do: add `traffic_graph`, `traffic_signal`, and `wanted` captures to `tools/preview_scenes.txt`, then publish the next `preview-NNNN` per `docs/RELEASES.md`.
  - Check: MANUAL — the release exists on GitHub with those PNGs, or the log says `preview pending` with the exact blocker.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 11.4.2 "traffic preview released: <link>"`

### 11.5 — Gate

- [ ] **11.5** PHASE 11 GATE.
  - Do: confirm 11.1.1 to 11.4.2 are ticked. Update `docs/STATUS.md` to Phase 12 (menus, map and HUD).
  - Check: `grep -c "\[ \] \*\*11\.[1-4]" backlog/BACKLOG.md` prints `0` (the pattern stops at `11.4`, so it cannot count this gate's own line `11.5`; same rule as the 6.8 gate).
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 11.5 "PHASE 11 GATE passed"`

---

## Decisions this draft asks Ledger to record on adoption

- Traffic cap per tier (starting value for `low`) and the crime severities in `config/police.yaml`. These are tuning numbers; record them as the defaults, not as final.
- The Phase 10 vehicle scene path and speed property, once Phase 10 is adopted.
