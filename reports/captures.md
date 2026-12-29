# Captures, decoded and described

The ci workflow posts every rendered frame into its pull request as base64 chunks
(`tools/data/post_png.py`). Until this file, no session had written down what any
of those pictures actually shows: STATUS kept saying "the PNG is not opened here",
and the first capture descriptions are in the PR comments of 2026-12-29 evening.

This is the description record. One entry per decoded frame: where it came from,
its size and sha256 (so a later run can be compared against it byte for byte),
and what is visible in it. It is not a rendering record — every frame here was
rendered by Godot's `gl_compatibility` renderer under xvfb with llvmpipe, which
is software rendering, not a GPU frame rate (D-017).

Decode command used (sandbox-safe: PR comments are the only channel, issue #3):

    python3 tools/data/get_png.py --pr <n> --label <name>.png --run <run> --out out/preview/<name>.png

## 2026-12-29

### `terrain_tile.png` — main's head, no terrain in the picture

- Source: ci run 52638044451, PR #153 head (branch content = `main` 9993839 plus plan drafts).
- 42,993 B, sha256 `b117145de51a`. Same bytes from ci run 52638226800 on PR #150's head.
- **Visible:** a near-black frame with the green text block `PASS TERRAIN CHUNK /
  vertices=81 / triangles=128 / draw_calls=1 / grid 9 @ 16 m posts, 128 m chunk /
  heights 5.6 .. 23.7 m / built on worker thread 5 / PASS TERRAIN TILES (DTM1 fixture)`.
- **Not visible:** any terrain surface, ground plane, horizon or sky. The scene's
  camera does not look at the mesh on `main`, so this frame is evidence for the
  printed numbers and for nothing visual.

### `terrain_tile.png` and `terrain_material.png` — PR #137's head, terrain and shading visible

- Source: ci run 52637654728, PR #137 head (`5.3.3: TerrainTest camera above highest ground + Main Sun`).
- 66,404 B, sha256 `254879c293b4` — **both file names are byte-identical**, because the
  "Terrain chunk prototype (5.1.6) + DTM1 tile mesh (5.3.2)" step and the
  "Terrain material (5.3.3)" step render the same `TerrainTest.tscn` with the same camera.
- **Visible:** two green-grey terrain slabs against a dark background. The upper
  one is flat and enters from the left edge at mid-height; the larger one fills the
  lower right, has a soft luminance gradient across it (light from the upper left)
  and a ragged far edge. The same green PASS text sits over the top left.
- **Reading:** the camera-above-highest-ground change is what puts terrain on
  screen. This is the only head where the shaded-ground half of 5.3.3's Done-when
  can be checked, and it passes by eye.
- **Caveat for the check:** because the two steps' pictures are byte-identical, the
  "terrain material" step's picture cannot prove anything the "terrain chunk" step
  did not already prove. See the Ledger finding in issue #154.

### `roads.png` — main's head, roads as hairlines over sky, no ground

- Source: ci run 52638044451, PR #153 head. 319,002 B, sha256 `0dbf382d392f`.
- Also byte-identical to PR #142's `roads.png` (ci run 52637297003) and to PR #153's
  `roads_on_ground.png` from the same run — one deterministic frame of one scene.
- **Visible:** dark brown label band across the top carrying
  `PASS ROADS + TERRAIN / packs built: 2 / roads: 2 / vertices: 12 / terrain tiles: 26 /
  road samples: 12`. Below it, a flat blue field. Two thin near-black polylines cross
  it: one steep, from the bottom edge up to a bend just left of centre; one shallow,
  left edge to right of centre. One small salmon/tan triangle sits right of centre.
- **Not visible:** any terrain surface, road width (the lines are about one pixel),
  markings, kerbs, junction fill.

### `roads.png` — PR #150's head, a loading screen

- Source: ci run 52638226800, PR #150 head `61d6583`. 299,149 B, sha256 `a0570c95cb85`.
  Same picture in the earlier run 52637601247.
- **Visible:** the brown label band with white text `loading packs...` and one flat
  blue field filling the rest of the 1280x720 frame.
- **Reading:** the 60-frame shot lands before `pilot_streamed.gd` finishes building,
  so the picture cannot show 6.3.1/6.3.2/6.4.1/6.7.1 geometry. The step still passes
  because it greps `PASS:` lines out of the log, not out of the frame.

### `roads_on_ground.png` — PR #137's head, roads on a continuous ground plane

- Source: ci run 52637654728, PR #137 head. 122,003 B, sha256 `3fc6efeab87e`.
- **Visible:** a continuous sage-green ground plane fills most of the frame, with a
  blue sky strip at the right edge and a small darker blue patch near it (consistent
  with the water polygon); the dark label band and green PASS text sit at the top.
  Two near-black polylines cross the ground: one steep, from the bottom edge to a
  bend left of centre; one shallow, left edge to right of centre. Both hairlines.
- **Reading:** the only capture so far in which roads visibly lie on ground. Still
  no road width, markings, kerbs, junctions or buildings.

### `water.png`, `roads.png`, `roads_on_ground.png` — three names, one picture

- Sources: PR #138 ci run 52638702312 (`water.png`, `roads_on_ground.png`) and PR #153
  ci run 52638044451 (`roads.png`, a head with no code change).
- All three: 319,002 B, sha256 `0dbf382d392f` — byte-identical across two pull requests.
- Cause, in `ci.yml` rather than in any lane's code: lines 150, 162 and 190 are the same
  command with three different output names —
  `tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/<name>.png 60`. Same scene,
  same 60th frame, deterministic renderer, so one PNG comes out under three names.
- Consequence: the water step cannot show the water (5.4.3), the second roads step cannot
  show the terrain under the roads (5.3.4), and `tools/check_capture_hashes.py` permits it
  because it only compares captures across different scene files.

## What this record says about the phase 6 evidence

The 6.2.x/6.3.x/6.4.x steps are being ticked on `PASS:` lines, which is legitimate
for their Done-when text. No capture produced so far shows road width, markings,
junctions or sidewalks; a picture that proves those needs a tighter camera and a
shot taken after the build finishes, not a 60-frame timer.
