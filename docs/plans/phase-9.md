# DRAFT — Phase 9: Lighting and atmosphere (Forward+)

Planner-B draft, written 2026-12-29 against `origin/main` at
`9993839b00c9bb0da57123c6592189ef83d99ec6`. This file is **not** in
`backlog/BACKLOG.md`. Ledger adopts it (copies it into the backlog) only when
the Phase 8 gate passes, and re-checks the step texts against what Phases 7
and 8 actually shipped before adopting. Until then nothing in here is work
anyone may start.

Layout follows the backlog: phase, subphases, steps, Check, Done when, Log.
Every Check is one command that prints `PASS …` or a count.

## PHASE 9 — Lighting and atmosphere (Forward+)

Goal: the streamed pilot looks like one place at any time of day — a physical
sky and a sun that follows the real angle for this latitude, filmic tone
mapping with readable exposure, haze and volumetric fog over the water,
screen-space contact and reflections, global illumination and reflection
probes in the streamed city, and TAA as the default anti-aliasing — all
judged on a real GPU in Forward+, with the cost recorded in numbers.

Where this comes from: the Phase 9 rows of `docs/TECHNIQUES.md` (GI, volumetric
fog, physical sky/sun, SSR/SSAO/SSIL, reflection probes, filmic tone mapping,
"TAA as default"), D-001 (Forward+ is the quality target; the sandbox runs
Compatibility for smoke tests), D-006 (the owner's GPU machine signs off
visuals), D-010 (GI: SDFGI first, VoxelGI fallback, decided on the GPU
machine — still Proposed).

Assumed decisions Ledger is asked to record at adoption (no D-number is
claimed here; Ledger assigns them):

- `game/render/` (planned in `docs/ARCHITECTURE.md`, not yet created) owns the
  look: one shared environment resource, the sun maths, and the test scene.
  `Main.tscn` and `PilotStreamed.tscn` each carry their own sky/environment
  copy today; after 9.2.1 there is one.
- A step marked `[GPU]` in its heading needs the owner's GPU machine (D-006)
  and must run Godot in Forward+. A Compatibility capture from the sandbox or
  CI (`tools/shot.sh` today forces `gl_compatibility`) proves plumbing only
  and never ticks a `[GPU]` step. Relay can list the GPU steps with:
  `grep "^- \[ \] \*\*9" docs/plans/phase-9.md | grep "\[GPU\]"` — on
  `main` after adoption, the same grep on the step headings in
  `backlog/BACKLOG.md`. The GPU steps in this
  draft are 9.1.3, 9.2.3, 9.3.2, 9.4.2, 9.5.2, 9.6.2, 9.6.3 and 9.7.2.
- Out of scope, said plainly: shadow cascades per tier and FSR upscaling are
  Phase 14 (`docs/TECHNIQUES.md`); this phase records GPU frame cost (9.6.3)
  but sets no quality tiers. Street-lamp lights are not assumed: Phase 8
  furniture may be props only, so 9.2.3/9.3.2 judge morning, noon and dusk —
  not a lit night scene.

### 9.1 — Baseline and the GI decision

- [ ] **9.1.1** Inventory today's light.
  - Do: audit what is in the tree now and write `docs/tech/LIGHTING.md`: the
    `ProceduralSkyMaterial` and `Environment` copies in `game/scenes/Main.tscn`
    (SSAO/SSIL on, `fog_density = 0.0015`) and
    `game/scenes/PilotStreamed.tscn` (its own copy, no fog/SSAO), the
    hand-set `Sun` transform in both scenes, `game/project.godot`
    (`forward_plus`, MSAA 0, screen-space AA 0, scaling mode 0), and
    `tools/shot.sh` forcing `gl_compatibility`. Add a target table: one row
    per Phase 9 technique in `docs/TECHNIQUES.md`, its target home in
    `game/render/`, and the proof its step needs. Record in the table whether
    Phase 8 lamps emit light or are props only (whatever Phase 8 shipped).
  - Check: `test -s docs/tech/LIGHTING.md && grep -q "gl_compatibility" docs/tech/LIGHTING.md && grep -q "PhysicalSkyMaterial" docs/tech/LIGHTING.md && echo "PASS: LIGHTING INVENTORY"`
  - Done when: it prints `PASS: LIGHTING INVENTORY` and the table names every
    Phase 9 row of `docs/TECHNIQUES.md`.
  - Log: `tools/log.sh DONE 9.1.1 "lighting inventory written"`

- [ ] **9.1.2** A Forward+ capture path that does not break the old one.
  - Do: teach `tools/shot.sh` an optional `RENDERING_METHOD` environment
    variable passed to Godot's `--rendering-method`, defaulting to
    `gl_compatibility` exactly as today, so every existing capture and CI
    step is unchanged. Create `game/scenes/tests/LightingTest.tscn` (plus
    `game/scripts/tests/lighting_test.gd`): a fixed block — two building
    boxes, a road ribbon, a terrain chunk from the existing fixtures, a
    water strip — shot_mode node, a sun and the shared look (initially a
    plain environment), printing `PASS: LIGHTING renderer=<name>` with the
    name taken from `RenderingServer.get_rendering_info`. Wire the test into
    `.github/workflows/ci.yml` the way `RoadsTest` is wired (D-027), as a
    plumbing check only.
  - Check: `grep -q "RENDERING_METHOD" tools/shot.sh && GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_path.png 10 && echo "PASS: CAPTURE PATH"`
  - Done when: it prints `PASS: CAPTURE PATH`, the default capture still
    writes `ready_check.png`, and `LightingTest` prints `renderer=gl_compatibility`
    on CI and would print the Forward+ renderer name under
    `RENDERING_METHOD=forward_plus`.
  - Log: `tools/log.sh DONE 9.1.2 "forward+ capture path added, default unchanged"`

- [ ] **9.1.3** GI spike: off, SDFGI, VoxelGI on the same block [GPU]
  - Do: extend `LightingTest` with a `--look=` user argument cycling three
    modes inside one run (allow a few frames to settle per mode): GI off,
    `sdfgi_enabled` on the environment, and a placed+baked `VoxelGI3D` node
    covering the block. Run it on the owner's GPU machine in Forward+
    (`RENDERING_METHOD=forward_plus`), not in the sandbox or CI. The scene
    prints each mode's frame times (mean of the frames it times per mode)
    and saves one PNG per mode itself (`tools/shot.sh` only saves the final
    frame, so the scene saves the other two). Look at all three and describe each in one
    sentence in the DONE line.
  - Check: `RENDERING_METHOD=forward_plus GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_gi.png 90` prints `PASS: GI SPIKE modes=3 renderer=forward_plus` (on the GPU machine; run on the exact commit, D-006/D-027)
  - Done when: the PASS line prints on the GPU machine with three frame
    numbers and three looked-at pictures described, one sentence each. A
    Compatibility/CI run of the same command does not tick this step.
  - Log: `tools/log.sh DONE 9.1.3 "GI spike on GPU: off <ms>, sdfgi <ms>, voxelgi <ms>, run <where>"`

- [ ] **9.1.4** Decide the GI approach.
  - Do: record the decision in `docs/DECISIONS.md` (ask Ledger for the next
    number; supersede or accept D-010 to match) using the 9.1.3 numbers and
    pictures: SDFGI is an environment toggle that follows the streamed
    scene, VoxelGI is placed nodes that must be baked and re-baked when the
    city around them changes — the decision must say how the chosen one
    survives pack streaming at 420 m/520 m (4.2.1), or why the pilot is
    exempt for now. Update the target table in `docs/tech/LIGHTING.md`.
  - Check: `grep -q "D-010" docs/DECISIONS.md && grep -qi "sdfgi" docs/tech/LIGHTING.md && echo "PASS: GI DECIDED"`
  - Done when: it prints `PASS: GI DECIDED` and the decision names the chosen
    approach with the 9.1.3 numbers behind it.
  - Log: `tools/log.sh DONE 9.1.4 "GI approach decided from the GPU spike"`

### 9.2 — One shared environment, physical sky, real sun

- [ ] **9.2.1** One shared look for both scenes.
  - Do: create `game/render/environment.tres` holding the single
    `Environment` (initially the values from the 9.1.1 target table, ending
    with a `PhysicalSkyMaterial` sky) and point both `Main.tscn` and
    `PilotStreamed.tscn` at that one resource; delete the duplicated
    sky/environment sub-resources from both scenes. `LightingTest` loads the
    resource and the two scenes' `WorldEnvironment` nodes and prints how
    many distinct environment resources the scenes share.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_env.png 10` prints `PASS: ENVIRONMENT shared=1 scenes=2`
  - Done when: it prints `PASS: ENVIRONMENT shared=1 scenes=2` and both
    scenes still capture (their existing PASS lines unchanged).
  - Log: `tools/log.sh DONE 9.2.1 "one shared environment resource"`

- [ ] **9.2.2** Sun angle from latitude, longitude and time (pure maths).
  - Do: create `game/render/sun.gd` with pure functions (no scene nodes, so
    they are testable headless): approximate solar elevation and azimuth for
    a latitude/longitude and a day-plus-time, and `apply_to(light)` setting
    the `DirectionalLight3D` rotation and sky mode so the light follows the
    physical sky's sun. Use the pilot centre as the place (from
    `config/pilot.yaml` bounds: lat 38.892, lon −77.026, computed in the
    step and written in a comment). `LightingTest` asserts two cases at
    solar noon for that latitude: a June solstice date (elevation about
    74.5°) and a December solstice date (about 27.7°), tolerance ±2°, and
    prints both.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_sun.png 10` prints `PASS: SUN elevation_jun=`
  - Done when: it prints `PASS: SUN` with both solstice elevations inside
    tolerance; no GPU needed for the arithmetic.
  - Log: `tools/log.sh DONE 9.2.2 "sun from lat/lon/time, solstice cases pass"`

- [ ] **9.2.3** Sky and sun at three times of day [GPU]
  - Do: run `LightingTest` (or `PilotStreamed`) on the owner's GPU machine
    in Forward+ at three local apparent times for the pilot — morning, noon
    and dusk; the step picks the clock times, writes them in the DONE line,
    and drives the sun with 9.2.2. Look at each picture: sky colour, sun
    direction and shadows must agree with the printed angles.
  - Check: `RENDERING_METHOD=forward_plus GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_sky.png 60` prints `PASS: SKY times=3 renderer=forward_plus` (on the GPU machine, exact commit)
  - Done when: the PASS line prints on the GPU machine and each of the three
    pictures is described in one sentence in the DONE line (step, file name,
    byte size and first 12 characters of its sha256, per the evidence rule).
  - Log: `tools/log.sh DONE 9.2.3 "sky at 3 times on GPU, sun agrees with 9.2.2 angles"`

### 9.3 — Tone mapping, exposure and glow

- [ ] **9.3.1** Filmic tone mapping and conservative glow in the shared look.
  - Do: set the shared environment's tone mapping to Filmic, with exposure
    and white values starting from the 9.1.1 target table, and enable glow
    (`glow_enabled`) with a bloom threshold/intensity kept conservative so a
    bright daytime sky does not bloom. `LightingTest` asserts the four
    values on the shared resource and prints them.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_tonemap.png 10` prints `PASS: TONEMAP mode=2`
  - Done when: it prints `PASS: TONEMAP mode=2` with the exposure, white and
    glow values in the same line.
  - Log: `tools/log.sh DONE 9.3.1 "filmic tonemap and glow in shared environment"`

- [ ] **9.3.2** Exposure and bloom judged at noon and dusk [GPU]
  - Do: on the owner's GPU machine in Forward+, capture the same view at
    noon and at dusk (sun from 9.2.2). Look for a clipped sky at noon and a
    unreadable dark scene or blooming sky at dusk; adjust exposure/glow in
    the shared resource at most twice, re-capturing after each change, and
    write the final values into `docs/tech/LIGHTING.md`.
  - Check: `RENDERING_METHOD=forward_plus GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_exposure.png 60` prints `PASS: EXPOSURE times=2 renderer=forward_plus` (on the GPU machine, exact commit)
  - Done when: the PASS line prints on the GPU machine, both pictures are
    described in one sentence each in the DONE line, and the final values
    are in `docs/tech/LIGHTING.md`.
  - Log: `tools/log.sh DONE 9.3.2 "exposure and bloom signed off at noon and dusk on GPU"`

### 9.4 — Fog and volumetric atmosphere

- [ ] **9.4.1** Depth fog and volumetric settings in the shared look.
  - Do: in the shared environment enable fog with a density value (start
    from `Main.tscn`'s current `0.0015` and record the change of mind in
    `docs/tech/LIGHTING.md`), a fog colour tied to the sky horizon, and
    volumetric fog (`volumetric_fog_enabled`, density/length/anisotropy at
    the target-table starting values). Verify every property name against
    Godot 4.4.1 in the test run; a property that does not exist on 4.4.1 is
    dropped and the drop is recorded in `docs/tech/LIGHTING.md`, not faked.
    `LightingTest` asserts the values and prints them.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_fog.png 10` prints `PASS: FOG volumetric=1 density=`
  - Done when: it prints `PASS: FOG volumetric=1` with the density in the
    same line; Compatibility CI must still run the scene without errors.
  - Log: `tools/log.sh DONE 9.4.1 "fog and volumetric fog settings in shared environment"`

- [ ] **9.4.2** Volumetric fog over the water, judged [GPU]
  - Do: on the owner's GPU machine in Forward+, capture `PilotStreamed`
    looking toward the water at the pilot's south/west edge (the water
    polygons from 5.4.3) with the sun low. Look for real haze over the
    water and any sun shafting; tune volumetric density at most twice and
    record the final values in `docs/tech/LIGHTING.md`. Add a
    `PASS: VOLUMETRIC FOG` summary line to `PilotStreamed`'s existing
    output (renderer, density) so the run prints its own settings.
  - Check: `RENDERING_METHOD=forward_plus GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/lighting_volfog.png 60` prints `PASS: VOLUMETRIC FOG renderer=forward_plus` (on the GPU machine, exact commit)
  - Done when: the PASS line prints on the GPU machine and the picture is
    described in one sentence in the DONE line, including if the verdict is
    "no visible shafts at these settings".
  - Log: `tools/log.sh DONE 9.4.2 "volumetric fog over water judged on GPU"`

### 9.5 — Screen-space effects: SSAO, SSIL, SSR

- [ ] **9.5.1** SSAO, SSIL and SSR on in the shared look, conservatively.
  - Do: enable `ssao_enabled`, `ssil_enabled` and `ssr_enabled` on the
    shared environment at conservative starting strengths from the 9.1.1
    target table (today only `Main.tscn` has SSAO/SSIL and nothing has
    SSR). `LightingTest` asserts all three flags and prints them; the
    Compatibility CI run must still pass the scene (the effects are inert
    there, and the step says so).
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_ss.png 10` prints `PASS: SS EFFECTS ssao=1 ssil=1 ssr=1`
  - Done when: it prints `PASS: SS EFFECTS ssao=1 ssil=1 ssr=1`.
  - Log: `tools/log.sh DONE 9.5.1 "ssao ssil ssr enabled in shared environment"`

- [ ] **9.5.2** Keep-or-drop review for each screen-space effect [GPU]
  - Do: on the owner's GPU machine in Forward+, capture the pilot street
    view with all three effects on, then with each effect off in turn.
    Judge: contact shadows at building bases and kerbs (SSAO/SSIL) and
    reflections on the water and any glassy facade Phase 7 produced (SSR);
    if Phase 7 shipped no glass, SSR is judged on water/roads only and the
    DONE line says so. For each effect record keep or drop with its reason
    in `docs/tech/LIGHTING.md`; a dropped effect is set back to 0 in the
    shared resource, not left on.
  - Check: `RENDERING_METHOD=forward_plus GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_ss_review.png 60` prints `PASS: SS REVIEW effects=3 kept=` (on the GPU machine, exact commit; the kept count is whatever the review decided)
  - Done when: the PASS line prints on the GPU machine, the three pictures
    are described one sentence each, and `docs/tech/LIGHTING.md` records
    keep/drop per effect with reasons.
  - Log: `tools/log.sh DONE 9.5.2 "ssao ssil ssr reviewed on GPU, kept <n> of 3"`

### 9.6 — GI and reflection probes in the streamed city

- [ ] **9.6.1** Wire the chosen GI and the probes into `PilotStreamed`.
  - Do: apply the 9.1.4 decision to the streamed scene: SDFGI via the shared
    environment, or `VoxelGI3D` nodes placed at the named pilot districts
    (the `must_contain` points in `config/pilot.yaml`: Lincoln Memorial,
    Capitol, White House, Union Station) with the bake/update approach the
    decision recorded. Place `ReflectionProbe` nodes at those same points
    (realtime update for the pilot), sized to cover a street block, and
    `PilotStreamed` prints a `PASS: PROBES` line (probe count, GI mode)
    with its existing PASS lines. No streaming of probes in this step — the pilot is the scope, and the
    limit is written in `docs/tech/LIGHTING.md`.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/lighting_probes.png 60` prints `PASS: PROBES probes=` with a count above zero
  - Done when: it prints `PASS: PROBES` with the probe count and the GI mode
    in the same line, and the existing `PASS: ROADS/BUILDINGS/TERRAIN/WATER`
    lines still print.
  - Log: `tools/log.sh DONE 9.6.1 "GI and reflection probes wired into PilotStreamed"`

- [ ] **9.6.2** GI and probe reflections judged in the streamed pilot [GPU]
  - Do: on the owner's GPU machine in Forward+, capture `PilotStreamed` at
    the same view as the 9.1.3 off-mode block (a street with buildings on
    both sides), printing a `PASS: GI CITY` line with the renderer name
    and probe count. Look for light bouncing off the street onto walls and for
    probe reflections on water/facades; describe the picture in one
    sentence, and say plainly if the difference is not visible.
  - Check: `RENDERING_METHOD=forward_plus GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/lighting_gi_city.png 60` prints `PASS: GI CITY renderer=forward_plus probes=` (on the GPU machine, exact commit)
  - Done when: the PASS line prints on the GPU machine and the picture is
    described in one sentence in the DONE line.
  - Log: `tools/log.sh DONE 9.6.2 "GI in streamed pilot judged on GPU"`

- [ ] **9.6.3** Record the GPU frame cost of the full look [GPU]
  - Do: on the owner's GPU machine in Forward+, run `PilotStreamed` for at
    least 300 frames at the `docs/PERFORMANCE.md` viewport size (1280×720)
    with the full Phase 9 look on, and write the numbers (frames, mean, p95,
    worst, draw calls and triangles if the counters are readable) to
    `reports/frames_gpu.txt`, headed with where and on what it ran. This is
    a cost record for Phase 14's bench, not tier tuning. Reuse
    `PilotStreamed`'s existing frame-time collection (the 4.5.1 pattern):
    under the GPU run it also writes `reports/frames_gpu.txt` and prints a
    `PASS: FRAME p95_ms=<n>` line. `FrameProbe` itself is unchanged.
  - Check: `RENDERING_METHOD=forward_plus GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/lighting_frame.png 300` prints `PASS: FRAME` (on the GPU machine, exact commit)
  - Done when: it prints `PASS: FRAME` with the p95 in the same line,
    `reports/frames_gpu.txt` holds the numbers, and either the p95 is under
    the `docs/PERFORMANCE.md` medium frame target (16.7 ms) or the step
    logs `BLOCKED` with the measured value — the gate does not pass on a
    hope. Sandbox/CI frame numbers never tick this step.
  - Log: `tools/log.sh DONE 9.6.3 "GPU frame cost recorded: p95 <ms> over <n> frames"`

### 9.7 — Anti-aliasing

- [ ] **9.7.1** TAA on, MSAA off, as project settings.
  - Do: in `game/project.godot` keep `msaa_3d` at 0, enable TAA
    (`use_taa`), and leave screen-space AA (FXAA) at 0 unless 9.7.2 says
    otherwise. Verify the exact 4.4.1 property names by running the scene
    (a wrong name is a silent no-op in a settings file, so the test must
    read the values back through `ProjectSettings`, not trust the file).
    `LightingTest` prints the three values it read back.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/LightingTest.tscn out/preview/lighting_aa.png 10` prints `PASS: AA msaa=0 taa=1`
  - Done when: it prints `PASS: AA msaa=0 taa=1` read back through
    `ProjectSettings` in the running scene.
  - Log: `tools/log.sh DONE 9.7.1 "taa on, msaa off, read back from project settings"`

- [ ] **9.7.2** TAA picture check [GPU]
  - Do: on the owner's GPU machine in Forward+, capture a close view in
    `PilotStreamed` (kerb/building edges, railing or road markings from
    Phase 6), printing a `PASS: TAA` line with the renderer name. Look at
    the edges and describe aliasing and any ghosting in
    one sentence; a still frame cannot judge motion ghosting, and the DONE
    line says that plainly if only stills were taken. If TAA smears
    visibly even in stills, record FXAA as the fallback in
    `docs/tech/LIGHTING.md` for Ledger to decide — do not quietly switch.
  - Check: `RENDERING_METHOD=forward_plus GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/lighting_taa.png 60` prints `PASS: TAA renderer=forward_plus` (on the GPU machine, exact commit)
  - Done when: the PASS line prints on the GPU machine and the picture is
    described in one sentence in the DONE line.
  - Log: `tools/log.sh DONE 9.7.2 "taa picture checked on GPU"`

### 9.8 — Look, publish, gate

- [ ] **9.8.1** Publish the lighting preview.
  - Do: add the `LightingTest` capture to `tools/preview_scenes.txt` if it
    is not listed, then publish a preview release following
    `docs/RELEASES.md` (next `preview-NNNN` tag on `main`, never reused).
    Write in the release notes that the preview workflow renders in
    Compatibility, so the release pictures prove plumbing; the Forward+
    look itself is the GPU captures described in the 9.x DONE lines.
  - Check: `LATEST=$(git tag -l 'preview-*' | sort | tail -1); test -n "$LATEST" && gh release view "$LATEST" --json isPrerelease --jq .isPrerelease | grep -q true && echo "PASS: PREVIEW RELEASED $LATEST"`
  - Done when: it prints `PASS: PREVIEW RELEASED` with a tag that did not
    exist before this step, and the release body carries the Compatibility
    warning above.
  - Log: `tools/log.sh DONE 9.8.1 "lighting preview released: <link>"`

- [ ] **9.8** PHASE 9 GATE.
  - Do: confirm 9.1.1 to 9.8.1 are ticked, and that every `[GPU]` step's
    DONE line names the GPU machine and the exact commit it ran on (a
    Compatibility run never ticks one). Update `docs/STATUS.md` to Phase 10.
  - Check: `grep -c "\[ \] \*\*9\.[1-7]" backlog/BACKLOG.md` prints `0` (the pattern stops at `9.7` so it cannot count this gate's own line or the 9.8.1 publish line above it; the 5.5 gate had to be restated for exactly that reason)
  - Done when: it prints `0` and 9.8.1 above is ticked.
  - Log: `tools/log.sh DONE 9.8 "PHASE 9 GATE passed"`

---
