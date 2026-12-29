# Performance — cycle 1 status and assignments (2026-12-29)

For the head agent. Plain words. Every item is labelled VERIFIED (checked just
now, with the command, run or link) or UNVERIFIED (not checked, or checked and
not proven). Counts were recomputed in this cycle, not copied.

Branch: `git branch --show-current` prints
`arena/2332df72-grand-theft-auto-capital-city`. The brief body named
`arena/b9cf1604-…`; that is not this checkout, so all work here stays on
`arena/2332df72-…`.

## What changed on main since the brief's snapshot (200933a)

- VERIFIED — PR #131 is **merged**, not open: merge commit
  [`2225906`](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/commit/2225906c2bc4de5e26951d47de17eeb5b2446643)
  (2026-12-29T22:58:02Z), carrying 6.1.1 + 6.1.2. `origin/main` is `2225906`.
  CI on that push: run [52632218276](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52632218276) `success`
  (`gh run list`).
- VERIFIED — New open PR #132 "6.1.3: the six road tags" is the live 6.1.3
  work, head `6ca4dc3`, `MERGEABLE`. Its previous head's CI run
  [52632396603](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52632396603)
  succeeded; its data-pilot sibling
  [52632396716](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52632396716)
  failed at step "Download the DC extract", and the next head's data-pilot
  [52632795991](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52632795991)
  succeeded — so do not rerun the old head or chase that failure.
  CI for the current head, run
  [52632796104](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52632796104),
  was `in_progress` at last check.
- VERIFIED — Backlog counts recomputed (`grep -c` on `backlog/BACKLOG.md`):
  81 ticked, 11 unticked. Phase 6 now has 2 ticked (6.1.1, 6.1.2) and 11
  unticked (6.1.3 … 6.8 gate), not "13 steps, all unticked".
- VERIFIED — `docs/STATUS.md` on main is accurate that the last done step is
  6.1.2, but its "Next step: 6.1.3" line does not say 6.1.3 is already claimed
  by PR #132. Left for the unblocking agent (below), sequenced after PR #132
  because PR #132 itself edits `backlog/BACKLOG.md`, `docs/STATUS.md` and
  `docs/LOG.md` (file list checked with `gh pr diff 132 --name-only`).

## Corrections to the brief (record kept honest)

- VERIFIED — "TerrainTest camera sits at y=0 in the .tscn and there is no
  light" is not the current code path. The `.tscn` camera transform is
  `(0, 0, 5)`, but `game/scripts/tests/terrain_test.gd::_setup_camera()`
  moves the camera to `Vector3(150, 95, 165)`, aims it at the chunk, and
  creates a `DirectionalLight3D` sun. Editing the `.tscn` camera/light again
  would repeat work that already exists. The real cause of the invisible
  terrain is UNVERIFIED — see the captures below.
- VERIFIED — Gate 5.5's Check is already restated on main
  (`grep -c "\[ \] \*\*5\.[1-4]"` → 0, noted in `docs/LOG.md` 22:46–22:49 UTC).
  D-054 on main is the schema-2 road-fields decision, not the gate change.
  Nobody should re-do the gate 5.5 Check replacement.
- VERIFIED — The billing block (issues [#120](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/120),
  [#121](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/121),
  [#123](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/issues/123))
  is over as far as `ci` and `data-pilot` execution goes: many successful runs
  since 22:44 UTC, latest data-pilot success 52632795991. The three issues are
  still open and say the opposite — stale.
- UNVERIFIED — Water *visibility*. `PASS: WATER polygons=5` (run 52630055170)
  proves a polygon count only. No `water.png` from that run was decoded and
  looked at in this cycle.

## Captures decoded and looked at this cycle

Decoded by hand from the base64 PR-comment chunks on PR #132 (there is no
`tools/data/get_png.py` on main yet), opened with the read tool, gitignored
under `out/preview/`:

| Run | File | Bytes | sha256 (first 12) | What is visible |
|---|---|---|---|---|
| [52632396603](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52632396603) | `terrain_tile.png` | 42,993 | `b117145de51a` | Dark field with green PASS text only — **no terrain surface is discernible**. |
| [52632396603](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52632396603) | `roads_on_ground.png` | 319,002 | `0dbf382d392f` | Flat blue field, thin black road strips, one small salmon wedge — **no shaded ground under the roads is discernible**. |
| [52632396603](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52632396603) | `roads.png` | 319,002 | `0dbf382d392f` | **Byte-identical to `roads_on_ground.png`** — same picture, second name. |

VERIFIED — Identical hash, same run: `roads.png` and `roads_on_ground.png`
are not two independent pieces of evidence. `tools/preview_scenes.txt` lists
the same `PilotStreamed` scene under several names, and preview-0007's
`roads.png`/`buildings.png` release assets are the same size (118,391 bytes
each, `gh release view preview-0007`). Flagged as waste below; no
restructuring this cycle without a decision.

## Top bottleneck

Blocked — terrain/ground visibility. Owner: Coding B (assigned below).
Blocker: the decoded captures above show no terrain surface even though the
script already positions the camera and adds a sun, and the mesh counts PASS.
Phase 6 visual acceptance (roads sitting on ground, then 6.2–6.7 pictures)
cannot be honestly ticked until a decoded capture shows shaded ground.
Cause is UNVERIFIED (candidates for Coding B to test one at a time: triangle
winding/culling in `heightfield.gd`, mesh placement, or the sea-level plane
in `PilotStreamed` covering the ground).

## Assignments (sequenced, no shared files)

| Owner | Owns (files / PR) | Next action | Done evidence |
|---|---|---|---|
| Coding A — PR #132 owner session (`arena/641aa030`) | PR #132's files only: `tools/data/extract_pilot.py`, `tools/fuse/run.py`, `tools/pack/compile.py`, `config/fusion.yaml`, its tests, plus the 6.1.3 tick in `backlog/BACKLOG.md`/`docs/STATUS.md` | Nothing outstanding: CI run 52632796104 on head `6ca4dc3` is `success` and the 6.1.3 tick is already in the PR quoting run 52632396603. Hold for the head agent's merge call. Do **not** start 6.2.1 in this PR. | Merged by the head agent; 6.2.1 starts only afterwards, in its own PR |
| Coding B — terrain visibility (next coding session) | `game/scripts/tests/terrain_test.gd`, `game/world/terrain/heightfield.gd` — claim by LOG START on your own branch before editing; no other open PR's file list touches these two files (checked #132, #122, #119, #99) | Diagnose why `terrain_tile.png` shows no surface (one-variable tests: culling/winding, placement, normals). Do not re-do the `.tscn` camera/light. Only after TerrainTest visibly renders, claim `game/scripts/pilot_streamed.gd` for the `roads_on_ground` view (sea-level plane at 0.02 m is a suspect there). | Before/after captures decoded with run ID, bytes, sha256[:12], one-sentence description each, showing shaded ground |
| Coding C — picture read-back tool | `tools/data/get_png.py`, `tools/tests/test_get_png.py` only — **port from PR #99**, which already contains both files; read-only on PR #99, no fresh rewrite | Lift the two files from PR #99, adapt to main, prove it by decoding PR #132's `terrain_tile.png` chunks to the same 42,993 bytes / `b117145de51a…` recorded above. | Tool output matches the hashes in this report |
| Unblocking agent | `docs/`, `backlog/`, PR/issue comments only — **no edits to `game/` or `tools/data/`**, and no file edits until PR #132 merges (it edits STATUS/BACKLOG/LOG) | (1) Billing issues #120/#121/#123: comment the successful-run evidence on #123, close all three. (2) Reconcile stale PRs one at a time, each time listing its unique content in a comment and porting anything still missing *before* closing — never merge a CONFLICTING head: #122 (5.4.3 duplicate; main already has `water_mesh.gd` and the tick), #119 (Phase 5 runner ticks, all already ticked on main), #118 (one LOG line; its "77 tests" count is superseded — do not port stale counts), #106 (D-047 text + TERRAIN.md path fix; check both against main first — D-047's number is reused on main, so port renumbered if still missing), #99 (**do not close yet**: its `get_png.py` goes to Coding C; its 3.7 drop-count work — `tools/fuse/run.py`, `tools/pack/compile.py`, `tools/tests/test_unassigned.py` — must be listed and ported or explicitly dropped with a reason first). (3) After PR #132 merges: update `docs/STATUS.md`'s blocker line with run IDs (billing is not a current blocker; sandbox limits that remain are raw-log/artifact/display reach, each named in STATUS-history) and the Phase 6 header note in the backlog (road record and `ROAD_KEYS` wording predate 6.1.1–6.1.3; `road_mesh.gd` still draws `lanes * 3.5` until 6.2.1). | Each PR closed only with its unique-content comment on it; STATUS/backlog match main after #132 |

## Waste flagged

- VERIFIED — Duplicate billing issues #120/#121/#123 (same block, three
  issues). Handled by the unblocking assignment above; no reruns for billing.
- VERIFIED — PRs #122 and #119 re-offer work already on main (5.4.3,
  Phase 5 ticks); all five stale PRs (#122, #119, #118, #106, #99) are
  `CONFLICTING`. Nobody should spend a run rebasing them wholesale.
- VERIFIED — The same `PilotStreamed` picture is captured/posted under two
  names (`roads`, `roads_on_ground`) in one run — identical bytes proven
  above. Stop citing them as separate evidence. A dedupe decision for
  `tools/preview_scenes.txt`/`tools/capture_previews.sh` comes after the
  terrain fix, owned by whoever holds those files then.
- VERIFIED — The brief's terrain fix (move `.tscn` camera, add a light)
  would have wasted a run: both already happen in `terrain_test.gd`.
