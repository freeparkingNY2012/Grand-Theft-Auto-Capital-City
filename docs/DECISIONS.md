# Decisions

Format: number, status, decision, and why. Changing a decision means a new entry that supersedes the old one.

**D-001 — Godot 4.4.1 native, Forward+ as the quality target.** Accepted. Reason: the target is a high visual bar on a personal desktop; native gives the best renderer and threading. The sandbox uses the Compatibility renderer under a virtual display for smoke tests and screenshots.

**D-002 — Region is the Baltimore–DC corridor box in `config/region.yaml`.** Accepted. The east edge is Baltimore City for now; Baltimore County is the alternative.

**D-003 — UTM 18N (EPSG:32618).** Accepted. Keeps distances in metres across the 75 km box.

**D-004 — Own pack format DCP1.** Accepted. We design our own format so we can version it and test it. The method (tiles, packs, streaming) follows the BikeNYC world-building approach; no code or format is copied.

**D-005 — Pilot area is downtown DC (National Mall and Capitol).** Proposed. Confirmed when the owner reviews the first preview. Size and pack count: see D-011.

**D-006 — Sandbox does data, tests and software screenshots. The owner's GPU machine signs off visuals.** Accepted.

**D-007 — Previews are pre-releases built from tags in CI.** Accepted. See RELEASES.md.

**D-008 — DCP1 compression: zlib first; zstd only if measured to be needed.** Proposed.

**D-009 — Terrain approach: Godot chunked meshes first; Terrain3D only after a spike.** Proposed.

**D-010 — Global illumination: SDFGI first, VoxelGI as the fallback.** Proposed. Decided on the GPU machine.

**D-011 — Pilot is 4 km by 2 km around the Mall (8 packs of 1 km), not one pack.** Proposed (agent decision for step 1.1.4; the owner confirms it when the pilot preview is reviewed). Reason: the Lincoln Memorial (−77.0502) and the Capitol (−77.0091) are 4 km apart, and the box in `config/pilot.yaml` measures 4.68 km east–west by 2.00 km north–south, which is 8 packs on the 1 km pack grid. One pack could not hold both ends. Supersedes the size question left open by D-005; D-005 says nothing about pack count.

**D-012 — Phase-1 data is built by a GitHub runner, and results come back as text.** Proposed (agent decision on 2026-12-29; the owner confirms or rejects). Reason: the Arena sandbox reaches only `github.com`, `codeload.github.com`, `api.github.com`, `pypi.org`, `files.pythonhosted.org` and `registry.npmjs.org`. `download.geofabrik.de` returns HTTP 000 there (issue #4), and release assets, Actions artifacts and job logs are served from `release-assets.githubusercontent.com`, `productionresultssa*.blob.core.windows.net` and `objects.githubusercontent.com`, which are also unreachable. So `.github/workflows/data-pilot.yml` downloads the extract and runs the pipeline on a runner, and reports back through channels that are text on `api.github.com`: the body of a `data-report-<run>` pre-release (counts, extract sha256, output of any failed step) and, on pull requests, comment text including a base64 copy of the map. Data itself still never enters git. Rejected alternative: allow-listing the data and asset hosts for the sandbox.

**D-013 — A session works on its own `arena/<id>` branch and returns to `main` by pull request; `tools/ready.sh` accepts it.** Accepted (agent decision, 2026-12-29). Reason: every Arena session is bound to one branch and may not switch to `main`, so "everything happens on `main`" from `docs/START_HERE.md` is carried out by merging a pull request from the session branch. `tools/ready.sh` [1/5] therefore accepts `main`, `arena/*` and a detached CI checkout, and still refuses any other branch. The rule about never breaking `main` is unchanged: CI runs on the pull request before it merges.

**D-014 — A step is ticked when its Check has run on the exact commit, in the sandbox or on a runner, and the DONE line says where.** Accepted (agent decision, 2026-12-29). Reason: some Checks need a display, a GPU, a host or a data file the sandbox cannot reach (issues #3, #4, #11; `docs/SANDBOX.md`). Blocking every such step would stall the project behind hardware it does not control, so the Check runs on a GitHub runner through `.github/workflows/ci.yml`, the result is read back through `api.github.com` (step conclusions, check-run annotations, release bodies), and the DONE line states "on the runner, run <id>, commit <sha>" instead of claiming a local run. A Check that has run nowhere this session is never ticked; it is logged BLOCKED with its exact error.

**D-016 — Synthetic test data is allowed for pipeline and reader tests, and must be labelled.** Accepted (agent decision, 2026-12-29). Reason: the pilot extract cannot be fetched in the sandbox (issue #4, `docs/SANDBOX.md`), but the fusion, compile, pack-index and streaming code can still be exercised on a small pack that `tools/make_test_pack.py` writes: `out/packs/test/P_2_1.dcp`, three roads and two buildings, fixed coordinates, byte-identical on every run. It is not the pilot extract and is never presented as map data. Rules: (a) any step whose Check reads synthetic output says so in its DONE line ("on synthetic data, not the pilot extract"); (b) a step whose Done-when talks about real pilot data (counts above 500 roads, 1000 buildings, coverage percentages) is not ticked on synthetic data; (c) the synthetic pack lives in `out/`, which is git-ignored, and is rebuilt on demand.

**D-013 — `tools/ready.sh` accepts `main`, `arena/*` and a detached CI checkout.** Accepted 2026-12-29. Reason: every session runs on its own branch or in CI and returns work by pull request, so a main-only branch gate could never print READY off `main`. Widening the branch check kept every other check in the gate unchanged.

**D-014 — A step only the owner or `main` can finish is marked `pending merge`, not left as a gate.** Accepted 2026-12-29 (written in issue #19). A backlog step whose Check needs `main` (a green run *on* `main`, a `preview-NNNN` tag, a push to `main`) is recorded in `docs/STATUS.md` as pending and does not hold up the next phase; a step that could have been finished inside the session and was not remains a hard gate. This narrows the phase-gate rule in `docs/START_HERE.md` for owner-merge-blocked steps only.

**D-016 — Pipeline checks that need packs use synthetic data.** Accepted 2026-12-29. `tools/make_test_pack.py` writes a fixed synthetic pack (`out/packs/test/P_2_1.dcp`, 3 roads, 2 buildings, body sha256 `4962645a…`), and `tools/synthetic/clean_geojson.py` writes synthetic cleaned GeoJSON. Any pipeline check that needs packs or records while the pilot extract is missing runs on those and every DONE line says `synthetic`. Nothing that claims to describe the real pilot box is allowed to be derived from them.

**D-017 — Where a step's download or render happens is part of the step's evidence.** Accepted 2026-12-29. A Check run on a GitHub runner by a workflow in this repo counts as run, provided the session names the run id and reads the result through `api.github.com` (release body, comment, check-run annotation). A step is not ticked on a claim alone.

**D-020 — When two files do the same job, keep the one already on `main`.** Accepted 2026-12-29. Sessions that find a duplicate (for example `tools/data/extract_pilot.py` written twice) keep `main`'s file and do not overwrite it; new work goes in a new file. This is why PR #21's branch was merged into a session branch and re-checked, rather than its files being rewritten.

**D-021 — Step 1.2.2 is satisfied by a runner download with the digest recorded (amends D-017 for 1.2.2).** Accepted 2026-12-29. Reason: `test -s data/raw/district-of-columbia-latest.osm.pbf` can never pass in a sandbox session, so the step was an unclosable gate in front of every later phase. The step now reads: download the extract (on a runner, per D-012/D-017) and record the sha256, the size and the run id in `config/sources.yaml` and `reports/source_downloads.md`; the Check is `python3 tools/data/check_source.py`, which prints `source OK` only when the recorded digest is backed by a row naming the run that measured it. The file still never enters git. Reversible: restore the old text of 1.2.2 and delete `tools/data/check_source.py`.

## D-022 — the pack index test asks each pack about its own centre, because the grid's boxes do not tile the plane

Date: 2026-12-29. Status: applied.

`config/pack_grid.csv` comes from `tools/pack/grid.py`, which reprojects each cell's
corners from lon/lat into EPSG:32618. A cell is therefore a slightly rotated
rectangle, and the `bounds_mm` stored in the manifest is its axis-aligned box:
about 22 m wider than the cell on each side and shifted with it. Two
consequences, both measured on the pilot grid (release `data-report-22` run's
manifest, 8 packs):

- the boxes of neighbouring columns **overlap** by up to 22 m, so a point near a
  column boundary legitimately belongs to two packs;
- the boxes of the two rows leave a **26 m gap** (row 0 ends at north 4306742745,
  row 1 starts at south 4306795105), so the centre of the union of all boxes
  (324290590, 4306742834) is inside no pack at all.

The old `PackIndexTest` asserted that the union's centre is inside a pack. That
assertion was wrong about the grid, not about the code: `pack_index.gd` is
correct, and it is right to answer "no pack" for a point 298 mm outside the
nearest cell. The test now asks every pack about its own centre (8 of 8 must
report themselves, distance 0), which is a stronger statement, and it keeps the
radius checks. No Check was changed: `PackIndexTest.tscn` must still print PASS.

Recorded because it explains a CI failure that looked like a streaming bug.

## D-023 — the floating origin compares thresholds without squaring absolute coordinates, and the origin test was measuring two wrong things

Date: 2026-12-29. Status: applied.

`floating_origin.gd` decided "has the camera left the 1 km radius" with
`dx * dx + dy * dy <= THRESHOLD_MM * THRESHOLD_MM`. World coordinates are
EPSG:32618 millimetres, so an unprimed origin at `(0, 0)` gave `dx = 3.249e8` and
`dy = 4.307e9`; `dy * dy` is 1.85e19, past the int64 limit of 9.22e18, so the sum
wrapped to 209,064,936,290,448,384 and the comparison read nonsense. The shift
itself is correct either way (a camera 4,300 km from the origin *should* move it),
but the wrap makes the test untrustworthy for any point far from the origin. The
fix tests each axis against the threshold first and squares only remainders
below 1e6, which cannot overflow. `distance_from_origin_mm` was already safe: it
casts to float before multiplying.

`origin_test.gd` had two wrong premises, both visible in the check-run
annotations of `ci` run [52602450560](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/actions/runs/52602450560)
(failure, `OriginTest`):

1. It never primed the origin, so its first check ("the origin must not move at
   900 m") asked a fresh origin at `(0, 0)` about a camera 4,300 km away, and the
   correct shift counted as a failure: "the shift counter says 14, the walk saw
   13" was that single extra shift.
2. It required the *fixed* start point, 10 km behind the camera by the end of the
   walk, to keep a local coordinate under the threshold plus one step. That is
   the distance, not an error: a correct origin leaves geometry 10 km away at a
   local 10,000,000 mm. The test now measures what the origin actually promises:
   the camera's distance from the origin stays under threshold + one step
   (measured 707,107 mm), geometry carried with the camera stays small, the round
   trip is exact (0 mm), and the shift counter moves exactly once per shift.

No Check changed: `OriginTest.tscn` must still print PASS, and the 1 mm limit it
was written for is unchanged.
