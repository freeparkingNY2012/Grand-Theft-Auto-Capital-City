# Continues — what to do next, and what is blocked

Written 2026-12-29 by the agent session on branch
`arena/9ad21b02-grand-theft-auto-capital-city` (PR #13, open, not merged).
This file exists because `docs/STATUS.md` stays on Phase 3 while its gate
waits, and the owner needs a plain-language handover. It does not replace
`docs/STATUS.md` or `backlog/BACKLOG.md`; where they differ, the backlog
checkboxes and `docs/LOG.md` are the truth.

## Where things stand

- Tick done in this branch's backlog: Phase 0 complete; Phase 1 through
  1.4.3 except 1.2.2 and the 1.5 gate; Phase 2 through 2.5.1 except 2.5.2,
  2.6.1 and the 2.7 gate; Phase 3 steps 3.1.1, 3.1.2, 3.2.2.
- Everything else is written but blocked on two environment issues in the
  sandbox this was built in: no Godot binary and no `xvfb-run` (download
  host unreachable), and no OSM/geofabrik download (same network block).
  On a normal machine the blocked steps should pass with
  `tools/get_godot.sh` and the D-012 runner data pipeline
  (`tools/check_pilot.py`, `tools/data/extract_pilot.py`).

## Blocked steps and how to unblock them

| Step | Written | Blocker | Unblock |
|---|---|---|---|
| 1.2.2 | download script in `config/sources.yaml` | curl (35) SSL_ERROR_SYSCALL to Geofabrik | run on a machine with network access: `tools/get_godot.sh` does not apply; download per `config/sources.yaml`, or let the D-012 runner fetch it |
| 2.5.2 | `game/scenes/tests/ReaderTest.tscn`, `reader_test.gd`, `tools/pack/write_test_pack.py` | no Godot/xvfb-run in sandbox | `tools/get_godot.sh`, then run the step's Check command |
| 2.6.1 | `tools/parity.sh` | same | same; prints `PARITY OK` only when Godot's sha matches Python's |
| 3.2.1 | `tools/fuse/run.py` | no `data/clean/*.geojson` in sandbox | run extract (1.3.2/1.3.3) first, then `python3 tools/fuse/run.py --pilot` |
| 3.3.1 | `_procedural_height` in `tools/fuse/run.py` | same (`--twice` check needs clean data) | same, with `--twice` |
| 3.4.1 | `tools/pack/compile.py`, `tools/pack/verify.py` | no `data/fused/*.json` in sandbox | run 3.2.1 first, then `python3 tools/pack/compile.py --pilot` |
| 3.4.2 | manifest skip in `tools/pack/compile.py` | same | same; second compile prints `0 rebuilt` |
| 3.5.1 | `tools/pack/preview.py` | no packs in `out/packs/pilot` | compile (3.4.1) first, then the step's Check |
| 3.5.2 | — | no real picture exists yet | after 3.5.1's real PNG exists: look, then publish preview |
| 4.1.1 | `game/world/streaming/pack_index.gd`, `PackIndexTest` | no Godot in sandbox | `tools/get_godot.sh`, then the Check |
| 4.2.1 | `game/world/streaming/keep_near.gd`, `KeepNearTest` | same | same |
| 4.3.1 | `game/world/streaming/floating_origin.gd`, `OriginTest` | same | same |
| 4.4.1 | `game/world/roads/road_mesh.gd`, `PilotStreamed` scene | no Godot, no packs | install Godot + compile packs (3.4.1), then the Check |
| 4.4.2 | `game/world/buildings/building_mesh.gd` | same | same |

## First run on a normal machine

```sh
tools/get_godot.sh            # installs tools/bin/godot (Godot 4.4.x)
tools/doctor.sh               # expect all OK
python3 tools/data/extract_pilot.py   # needs the OSM extract (step 1.2.2 data)
python3 tools/fuse/run.py --pilot --twice
python3 tools/pack/compile.py --pilot
python3 tools/pack/verify.py out/packs/pilot
python3 tools/pack/preview.py out/preview/pilot_packs.png
python3 -m unittest discover -s tools/tests    # all unit tests
GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/ReaderTest.tscn out/preview/reader.png 5
GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/buildings.png 60
```

## Known limits (honest list)

- GDScript files were written without a Godot binary available to parse
  them; syntax is unverified until first run (`--check-only` is not wired
  in the project, but `tools/shot.sh` will surface parse errors).
- Building roofs fan-triangulate from the first vertex: exact for convex
  footprints, approximate for concave ones.
- `keep_near.gd` decides by pack centre distance; `pack_index.gd`
  expands the cell rectangle by the radius, so a pack can load slightly
  earlier than its true edge distance.
- Procedural heights for buildings without levels use a seeded random in
  [3.0, 15.0] m (`"<pack_id>:<osm id>"` seed); visually arbitrary until
  Phase 7 refines buildings.
- `PilotStreamed` loads every pack in the pilot grid near the launch
  point once at startup; it does not yet move with a roaming camera
  (that is what `keep_near.gd` + `floating_origin.gd` are for, in the
  follow-up streaming loop).

## Next steps in order

1. On a machine with Godot and network: run the first-run block above.
2. Tick the blocked steps as their Checks pass, in backlog order,
   starting with 1.2.2 (data) and 2.5.2/2.6.1 (Godot parity).
3. Then the Phase 1 gate (1.5), Phase 2 gate (2.7), Phase 3 steps
   3.2.1→3.5.2 and its gate (3.6), and the Phase 4 gate (4.6) once
   4.5.1's frame check and 4.6.1's preview exist — those two are not
   written yet because they need a running scene (frame times) and a
   release workflow run.
