# DRAFT — Phase 10: Vehicles

Planner-B draft, written 2026-12-29 against `origin/main` at
`9993839b00c9bb0da57123c6592189ef83d99ec6`. This file is **not** in
`backlog/BACKLOG.md`. Ledger adopts it only when the Phase 9 gate passes.
Nothing in here is work anyone may start until then.

Layout follows the backlog: phase, subphases, steps, Check, Done when, Log.
Every Check is one command that prints `PASS …` or a count.

## PHASE 10 — Vehicles

Goal: you can drive in the streamed pilot — procedural cars (sedan, van,
truck) built in code like the buildings and roads are, driven with an arcade
vehicle body on the real terrain, a chase camera, traffic-free streets with a
few parked cars you can get into, and a minimal on-foot capsule just enough
to walk up to a car and get in. Every driving claim is a scripted test that
prints its measured numbers, not a picture alone.

Where this comes from: `docs/VISION.md` ("You drive, walk and look around"),
the Phase 10 line in the backlog's PHASES 7–17 list, and
`docs/ARCHITECTURE.md`, which reserves `game/play/` for "vehicles, traffic,
UI, audio (planned, not yet created)". Checked on `main` when this draft was
written: `game/play/` does not exist, `game/project.godot` has no `[input]`
section, and no `CollisionShape`, `StaticBody` or vehicle node exists
anywhere under `game/` — this phase introduces the project's first collision
and first input actions, so its steps say so where they land.

Assumed decisions Ledger is asked to record at adoption (no D-number is
claimed here; Ledger assigns them):

- **Built-in physics vehicle first.** `VehicleBody3D`/`VehicleWheel3D` with
  per-class tuning constants, judged by the scripted drive test (10.2.3).
  The fallback trigger is written in 10.1.1: if the built-in body cannot meet
  the spec numbers after tuning, the step records that with measurements and
  Ledger decides on a custom integrator — the test numbers are not quietly
  lowered to make it pass.
- **No pack schema change.** Vehicles are procedural (`PROC`, seeded in the
  game), not data. OSM does not reliably say where parked cars are, and a
  schema bump for them would invalidate every pack; if Ledger disagrees,
  that is a decision to record before 10.5, not during it.
- **Bodies are built in code, not imported models.** There is no model
  pipeline, no licence row in `docs/ASSETS.md` for a car model, and no
  download channel in the sandbox (`docs/SANDBOX.md`). The builder follows
  the `building_mesh.gd` pattern (pure arrays, seeded variation). Any
  borrowed model later needs its `docs/ASSETS.md` row before first use.
- **Minimal on-foot capsule is in this phase (10.4), flagged.** No phase in
  the 7–17 list owns walking, yet driving needs a way to get in and out.
  10.4 is deliberately tiny (walk, enter, exit — no jump, no animation, no
  pedestrians). If Ledger or the owner cuts it at adoption, 10.4 is deleted
  and the gate still works with spawn-in-the-car; the rest of the phase does
  not depend on it except 10.5's "get into a parked car".
- **Out of scope:** traffic AI and police (Phase 11), HUD/speedometer/menus/
  map (Phase 12), engine sound (Phase 13), damage and deformation (no phase
  claims them; out unless Ledger adds one), multiplayer (a non-goal in
  `docs/VISION.md`), and collision for every streamed building (10.3.2 says
  what is in instead).

No step in this phase is marked `[GPU]`: driving physics and the procedural
bodies run headless on the CI runner like the Phase 6 road tests, and the
pictures are Compatibility captures. How a car *feels* to a human at a
keyboard is judged by the owner playing the preview — the scripted numbers
are the gate, the feel is reported in the release notes, never claimed as
measured.

### 10.1 — The vehicle contract and the bodies

- [ ] **10.1.1** Write the vehicle spec.
  - Do: create `docs/tech/VEHICLES.md`: the three classes (`sedan`, `van`,
    `truck`) with a dimensions table (length, width, height, wheelbase,
    wheel radius, mass range — the numbers 10.1.2 and 10.2.2 must hit), the
    procedural-materials rule (seeded paint colour per vehicle, dark glass/
    trim, tyre colour; no textures), the input action names 10.2.1 creates,
    the `VehicleBody3D` choice and its fallback trigger (above), the
    out-of-scope list, and the integration points: spawn on a road record in
    `PilotStreamed`, ground height from `Heightfield.sample_height`
    (`game/world/terrain/heightfield.gd`), streamer centre moving to the
    vehicle (10.3.4), floating origin (`game/world/streaming/floating_origin.gd`).
  - Check: `test -s docs/tech/VEHICLES.md && grep -q "VehicleBody3D" docs/tech/VEHICLES.md && grep -q "sample_height" docs/tech/VEHICLES.md && echo "PASS: VEHICLE SPEC"`
  - Done when: it prints `PASS: VEHICLE SPEC` and the table has one row per
    class with all six dimensions.
  - Log: `tools/log.sh DONE 10.1.1 "vehicle spec written"`

- [ ] **10.1.2** Procedural vehicle bodies.
  - Do: create `game/play/vehicles/vehicle_mesh.gd` following
    `building_mesh.gd`'s pattern: a pure `build_arrays(class_id, seed)`
    returning body+cabin arrays (box body, smaller cabin box, bumper and
    trim boxes; flat colours, glass-dark cabin top), with the dimensions
    read from the 10.1.1 table, and a `wheel_transforms(class_id)` helper
    giving the four wheel positions/radii. Wheels are separate meshes owned
    by the vehicle scene (10.1.3) so they can steer and spin; this step
    builds the body only. A test scene `game/scenes/tests/VehicleTest.tscn`
    (script `game/scripts/tests/vehicle_test.gd`, the `RoadsTest` pattern)
    builds all three classes and prints their sizes.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_body.png 10` prints `PASS: VEHICLE BODY classes=3 triangles=`
  - Done when: it prints `PASS: VEHICLE BODY classes=3` with a triangle
    total, and the picture shows three recognisable vehicle shapes.
  - Log: `tools/log.sh DONE 10.1.2 "procedural bodies for 3 classes"`

- [ ] **10.1.3** The vehicle scene: a drivable physics body per class.
  - Do: create `game/play/vehicles/vehicle.tscn` + `vehicle.gd`: root
    `VehicleBody3D`, one `CollisionShape3D` box sized to the class, a
    `MeshInstance3D` body from 10.1.2, and four `VehicleWheel3D` nodes (the
    front pair `use_as_steering`) each with a tyre `MeshInstance3D` child —
    a short cylinder/prism built in code, no imported mesh. A `setup(class_id,
    seed)` entry point applies the class table. `VehicleTest` instantiates
    one vehicle per class over a flat test ground (a `StaticBody3D` box in
    the test scene; the first collision shape in the project) and prints
    wheel counts and masses; wire the test into `.github/workflows/ci.yml`
    the way `RoadsTest` is wired (D-027).
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_scene.png 10` prints `PASS: VEHICLE SCENE wheels=4 classes=3`
  - Done when: it prints `PASS: VEHICLE SCENE wheels=4 classes=3` with each
    class's mass in the same line, matching the 10.1.1 table ranges.
  - Log: `tools/log.sh DONE 10.1.3 "vehicle scene per class, wheels=4"`

### 10.2 — Inputs and driving behaviour

- [ ] **10.2.1** Input actions for driving and getting in.
  - Do: add an `[input]` section to `game/project.godot` with six actions —
    `vehicle_accelerate` (W, Up), `vehicle_brake` (S, Down; brake, then
    reverse from standstill, decided in `vehicle.gd`), `vehicle_steer_left`
    (A, Left), `vehicle_steer_right` (D, Right), `vehicle_handbrake`
    (Space), `vehicle_enter_exit` (E) — writing the Godot 4.4 serialization
    correctly (verify by running the scene, not by eyeballing the file).
    `VehicleTest` asserts all six actions exist in `InputMap` and prints
    them. No other code reads these actions yet.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_inputs.png 10` prints `PASS: INPUTS actions=6`
  - Done when: it prints `PASS: INPUTS actions=6`, read back from `InputMap`
    in the running scene.
  - Log: `tools/log.sh DONE 10.2.1 "six vehicle input actions in project.godot"`

- [ ] **10.2.2** Per-class tuning table, guarded by a Python test.
  - Do: put the driving constants in one table in `vehicle.gd` (engine
    force, brake force, max steering angle, wheel friction, mass per class;
    the game's copy is the only copy — precedent: the road width table,
    step 6.2.1). Create `tools/tests/test_vehicle_table.py` that parses the
    table out of the `.gd` file (the game cannot be executed in the sandbox)
    and asserts: three classes present, every class has every constant, and
    each value sits inside the range the 10.1.1 spec table allows.
  - Check: `python3 -m unittest tools/tests/test_vehicle_table.py && echo "PASS: VEHICLE TABLE"`
  - Done when: it prints `PASS: VEHICLE TABLE` and the suite says `OK`.
  - Log: `tools/log.sh DONE 10.2.2 "tuning table in vehicle.gd, python guard test"`

- [ ] **10.2.3** Scripted drive: throttle, steer, brake, reverse — measured.
  - Do: extend `VehicleTest` into a physics harness: spawn the sedan on the
    flat test ground, then drive it with scripted inputs
    (`Input.action_press`/`action_release`, counted in `_physics_process`
    ticks, not wall-clock seconds): full throttle, a held steer, full
    brake, then reverse. Assert against the 10.1.1 spec numbers (working
    minimums until the spec fixes its own: top speed above 8 m/s, distance
    above 30 m in the throttle run, heading change above 20° in the steer
    run, stopped under 0.1 m/s after braking, reverse faster than −2 m/s).
    Print every measured value. Apply the readings in `vehicle.gd`'s
    `_physics_process` (`engine_force`, `brake`, `steering`) — this is the
    step that makes the car move. If the built-in body cannot reach the
    spec numbers after tuning the 10.2.2 table, record the measured values
    and the fallback decision for Ledger (see the phase notes); do not
    lower the spec to pass.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_drive.png 600` prints `PASS: VEHICLE DRIVE top_speed_mps=`
  - Done when: it prints `PASS: VEHICLE DRIVE` with top speed, distance,
    heading change, stopping speed and reverse speed all in the line, on
    the runner (D-027) if the sandbox has no Godot.
  - Log: `tools/log.sh DONE 10.2.3 "scripted drive measured: top <m/s>, stop <m/s>"`

- [ ] **10.2.4** Wheels steer and spin; the body leans a little.
  - Do: in `vehicle.gd`, set each front `VehicleWheel3D`'s steering from the
    steer input and the class max angle, accumulate wheel spin from
    travelled distance ÷ wheel radius onto the tyre meshes, and add a
    capped body lean (pitch under acceleration/braking, roll under
    steering, at most 2° each way — subtle by construction). `VehicleTest`
    drives a scripted turn and prints the front-wheel angle reached and the
    accumulated spin in revolutions against the distance travelled.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_wheels.png 600` prints `PASS: WHEELS steer_deg=`
  - Done when: it prints `PASS: WHEELS` with the steer angle and spin
    revolutions, and the spin matches distance ÷ (2π × radius) within 10%.
  - Log: `tools/log.sh DONE 10.2.4 "wheels steer and spin from the drive inputs"`

### 10.3 — Ground, collision, camera and the streamed pilot

- [ ] **10.3.1** Streamed terrain gets a collision shape a car can drive on.
  - Do: when `PilotStreamed` adds a terrain tile mesh on the main thread
    (after its worker finishes, the 5.3.4 pattern), also add a `StaticBody3D`
    with a concave trimesh `CollisionShape3D` built from the same arrays
    (`game/world/terrain/heightfield.gd` `build_arrays_from_dtm`), one per
    tile, and print the tile/shape counts with the existing terrain line.
    Time the shape building: if one tile's shape costs a frame over the
    `docs/PERFORMANCE.md` 50 ms ceiling, log `BLOCKED` with the measured
    number instead of shipping the hitch. `VehicleTest` gains a DTM fixture
    tile (from `tools/make_test_terrain.py`) with the same treatment and
    drops a vehicle on it.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_terrain.png 120` prints `PASS: TERRAIN COLLISION tiles=1 shapes=1`
  - Done when: it prints `PASS: TERRAIN COLLISION tiles=1 shapes=1`, the
    dropped vehicle rests at the sampled tile height ±0.2 m, and any frame
    cost over 50 ms is recorded as `BLOCKED` with its number.
  - Log: `tools/log.sh DONE 10.3.1 "terrain collision per tile, car rests on the tile"`

- [ ] **10.3.2** Walls stop the car; buildings in the streamed pilot do not (yet).
  - Do: in `VehicleTest`, place a wall box and one building-shaped box
    (extruded footprint like `building_mesh.gd`) ahead of the car on the
    flat ground, drive at full throttle into each in turn, and assert the
    car stops (speed under 0.5 m/s after contact), does not pass the
    obstacle face, and does not tunnel through at the top speed the drive
    test reached (physics ticks are fixed; if tunnelling appears, that is
    the finding — record it, do not raise the tick rate silently). Write
    the deferred half in `docs/tech/VEHICLES.md`: streamed buildings get no
    collision in this phase (a concave shape per footprint × thousands of
    buildings is a Phase 14 budget question), so in the pilot a car can
    clip a building until collision for buildings is planned with numbers.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_collision.png 600` prints `PASS: COLLISION stopped=1 penetrations=0`
  - Done when: it prints `PASS: COLLISION stopped=1 penetrations=0` for both
    obstacles, and the deferred-buildings note is in `docs/tech/VEHICLES.md`.
  - Log: `tools/log.sh DONE 10.3.2 "obstacles stop the car, no tunnelling at drive speed"`

- [ ] **10.3.3** Chase camera behind the car.
  - Do: add a chase rig to the vehicle scene (or to `PilotStreamed` driving
    mode): a `SpringArm3D` + `Camera3D` behind the car at a class-independent
    distance/height from the 10.1.1 table, smoothed toward the car's heading
    and looking slightly ahead of it; test scenes that set their own camera
    must not fight it (the rig is only current in driving scenes — say how
    in the step's log). `VehicleTest` drives a scripted turn and asserts the
    camera ends up behind the car relative to its heading.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_camera.png 600` prints `PASS: CAMERA behind=1 distance_m=`
  - Done when: it prints `PASS: CAMERA behind=1` with the measured camera
    distance, after a turn, not only in a straight line.
  - Log: `tools/log.sh DONE 10.3.3 "chase camera follows heading after a turn"`

- [ ] **10.3.4** The streamer follows the car, not the pilot centre.
  - Do: `PilotStreamed` today centres keep-near and the floating origin on
    the pilot centre once at load (`game/scripts/pilot_streamed.gd`).
    Change the centre to the vehicle's position (converted with the same
    millimetre conventions the loader already uses) and re-run keep-near
    when the car crosses a pack boundary, letting `FloatingOrigin` shift
    past its 1 km threshold exactly as the camera path does today. Prove it
    in `VehicleTest` with the synthetic pilot packs: teleport-drive the car
    across a pack boundary and assert the loaded set changes and no pack is
    loaded twice. The static `PilotStreamed` captures must still print
    their PASS lines when no car is being driven (the centre defaults to
    the pilot centre until a vehicle exists).
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_stream.png 300` prints `PASS: STREAM FOLLOW centre_moves=1 loaded=`
  - Done when: it prints `PASS: STREAM FOLLOW centre_moves=1` with the loaded
    count before and after, and the existing `PilotStreamed` PASS lines are
    unchanged.
  - Log: `tools/log.sh DONE 10.3.4 "streamer centres on the vehicle across pack boundaries"`

- [ ] **10.3.5** Spawn on a pilot road and drive a route.
  - Do: in `PilotStreamed`, spawn the sedan on the nearest point of a pilot
    road record's centreline, seated at `Heightfield.sample_height`, with
    the chase camera live. Drive it with a test harness (labelled in code
    and in the log as a test driver, **not** traffic AI — that is Phase 11):
    steer toward successive centreline waypoints for a fixed distance, and
    print distance driven, waypoints reached, the largest sideways distance
    from the centreline sampled once a second, and the worst frame time
    over the run (the `frames_sandbox.txt` pattern from 4.5.1, recorded
    here, not a bench — that is Phase 14).
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/pilot_drive.png 900` prints `PASS: PILOT DRIVE distance_m=`
  - Done when: it prints `PASS: PILOT DRIVE` with distance and waypoints in
    the line, the sideways distance is recorded whatever it is, and the
    worst frame is either under 50 ms or the step logs `BLOCKED` with the
    measured value (the 6.7.2 precedent).
  - Log: `tools/log.sh DONE 10.3.5 "pilot route driven: <m> m, worst frame <ms>"`

### 10.4 — On foot, just enough to get in and out

- [ ] **10.4.1** A walking capsule.
  - Do: create `game/play/avatar.gd`: a `CharacterBody3D` capsule with a
    plain box/capsule mesh, walking under gravity on the test ground and —
    via the 10.3.1 shapes — on streamed terrain, reading
    `vehicle_accelerate`/`vehicle_brake`/`vehicle_steer_left`/
    `vehicle_steer_right` as forward/back/left/right relative to the camera
    yaw (only one mode — driving or on foot — reads inputs at a time, so
    the same keys serve both; no new actions). No jump, no animation, no
    sprint: walking speed from a constant in the file. `VehicleTest` walks it a scripted distance on
    the flat ground and prints the measured distance. (See the phase notes:
    10.4 is the flagged, deletable subphase if Ledger cuts on-foot play.)
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_avatar.png 300` prints `PASS: ON FOOT distance_m=`
  - Done when: it prints `PASS: ON FOOT` with a measured distance above
    5 m in the scripted walk, on flat ground and on the fixture tile.
  - Log: `tools/log.sh DONE 10.4.1 "walking capsule, distance measured"`

- [ ] **10.4.2** Enter and exit with `vehicle_enter_exit`.
  - Do: when the avatar is within 3 m of a vehicle door point, pressing
    `vehicle_enter_exit` hides the avatar, enables the vehicle's input, and
    frees the chase camera onto the car; pressing it again while driving
    sets the handbrake, disables vehicle input, and places the avatar
    beside the car (offset from the door point, seated on the ground with
    `sample_height`/the physics ground). `VehicleTest` scripts both
    transitions and asserts: two transitions counted, the exited car stays
    stopped for a second of physics ticks, and the avatar ends beside —
    not inside — the car.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/VehicleTest.tscn out/preview/vehicle_enter_exit.png 300` prints `PASS: ENTER EXIT transitions=2`
  - Done when: it prints `PASS: ENTER EXIT transitions=2` with the exited
    car's speed (0) in the same line.
  - Log: `tools/log.sh DONE 10.4.2 "enter/exit transitions=2, exited car stays stopped"`

### 10.5 — Parked vehicles in the pilot

- [ ] **10.5.1** A row of parked cars you can get into.
  - Do: in `PilotStreamed` (guards: only in driving mode, never in the
    static captures), spawn six parked vehicles along one pilot road's edge
    — offset from the centreline by half the road width (`RoadMesh.width_m_for`,
    step 6.2.1) plus the car's half width, aligned to the road direction,
    class and paint seeded from the road's `osm_id` so the row is the same
    every run. Frozen vehicle bodies (brake on, `freeze`) for the parked
    ones; the player can enter one via 10.4.2. If Phase 8 shipped parked
    cars as instanced props, write in `docs/tech/VEHICLES.md` how the two
    systems coexist (instanced far detail vs these six near, drivable
    bodies) — do not build a second parked-car system blind.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/pilot_parked.png 300` prints `PASS: PARKED count=6 classes=`
  - Done when: it prints `PASS: PARKED count=6` with the classes present,
    the row sits along the road edge in the picture, and the static
    captures (no driving mode) still pass unchanged.
  - Log: `tools/log.sh DONE 10.5.1 "six parked vehicles along a pilot road, seeded"`

### 10.6 — Look, publish, gate

- [ ] **10.6.1** Publish the vehicle preview.
  - Do: add the vehicle captures to `tools/preview_scenes.txt` if they are
    not listed (`VehicleTest` as `vehicle_test`, `PilotStreamed` driving
    mode as `pilot_drive` — two names for one scene where needed, the
    `roads`/`buildings` precedent in that file), then publish a preview
    release following `docs/RELEASES.md` (next `preview-NNNN` tag on
    `main`, never reused). The release notes say plainly what the pictures
    cannot show: how driving built from a keyboard actually feels — that
    judgement is the owner's, from playing the bundle.
  - Check: `LATEST=$(git tag -l 'preview-*' | sort | tail -1); test -n "$LATEST" && gh release view "$LATEST" --json isPrerelease --jq .isPrerelease | grep -q true && echo "PASS: PREVIEW RELEASED $LATEST"`
  - Done when: it prints `PASS: PREVIEW RELEASED` with a tag that did not
    exist before this step, and the release body carries the feel-is-
    unmeasured warning above.
  - Log: `tools/log.sh DONE 10.6.1 "vehicle preview released: <link>"`

- [ ] **10.6** PHASE 10 GATE.
  - Do: confirm 10.1.1 to 10.6.1 are ticked (or 10.4 deleted whole by a
    recorded Ledger decision, in which case confirm that instead and say
    so in `docs/STATUS.md`). Update `docs/STATUS.md` to Phase 11 (traffic
    and police).
  - Check: `grep -c "\[ \] \*\*10\.[1-5]" backlog/BACKLOG.md` prints `0` (the pattern stops at `10.5` so it cannot count this gate's own line or the 10.6.1 publish line above it)
  - Done when: it prints `0` and 10.6.1 above is ticked.
  - Log: `tools/log.sh DONE 10.6 "PHASE 10 GATE passed"`

---
