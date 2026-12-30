# Planner re-check: Phases 6 to 17 against live streaming (D-057)

Status: DRAFT on branch planner/live-recheck-6-17, PR #165 (assigned to Planner by the owner, Reviewer-2 reviewing). Not merged.
Written 2026-12-30 (America/New_York). Revised after the REQUEST CHANGES on 6b84e54 and on b13b932. Baseline checked: origin/main at c40bf21 (fetched this session). D-057 and docs/tech/LIVE_STREAMING.md are on main from commit a85d738.

Labels: VERIFIED = a command in this session showed it (command given). UNVERIFIED = not checked live.

## 1. What is on main, and where the rest is

- Live direction: `docs/tech/LIVE_STREAMING.md` and D-057 are on main. They were ported in commit a85d738 from `recovery/d-057-live-streaming` (first written at 5b8331f on `arena/b9cf1604`). VERIFIED at c40bf21: `git cat-file -e origin/main:docs/tech/LIVE_STREAMING.md` succeeds, and `docs/DECISIONS.md` line 102 is the D-057 entry.
- Phase 6 is broken down on main (`backlog/BACKLOG.md`). 1 step is unticked: 6.7.2. The 6.8 gate line waits on it. VERIFIED at c40bf21: `grep -Ec '^- \[ \] \*\*6\.[1-8]\.[0-9]+\*\*' backlog/BACKLOG.md` prints `1`, and `grep -Ec '^- \[x\] \*\*6\.[1-8]\.[0-9]+\*\*'` prints `11`.
- Phases 7 to 17 are still "not yet broken down" in `backlog/BACKLOG.md` on main (VERIFIED at c40bf21, line 748). Their drafts are not all on main. Checked with GitHub API reads this session:
  - 11, 12, 13, 14: on main at `docs/plans/phase-11.md` to `phase-14.md`. PR #145 (11-12) and PR #153 (13-14) are closed and merged.
  - 7, 8: no file on main. PR #143 closed, not merged. The draft survives on branch `arena/d3505210-grand-theft-auto-capital-city` (PR #143 head now 30e66b74a9).
  - 9, 10: no file on main. PR #151 closed, not merged. The draft survives on branch `arena/0a41806b-grand-theft-auto-capital-city` (PR #151 head now 6d58934769).
  - 15, 16, 17: no file on main. PR #149 closed, not merged. The draft survives on branch `arena/d0075bc8-grand-theft-auto-capital-city` (PR #149 head now 12f59881c7).
  - Owner rule (06:59 UTC on #136): closed PRs stay closed. Work from their branches only to port useful commits onto main. Nothing here has been ported.
- The drafts were written before D-057. VERIFIED: `grep -c 'LIVE_STREAMING\|D-057'` on each of the 11 draft files prints 0. None of them cites the live direction.
- Attribution: VERIFIED, `grep -ci 'attribution\|ODbL\|© OpenStreetMap'` prints 0 for all 11 drafts. The charter requires OSM attribution on screen and in exports.

## 2. Gate checks

Each gate's grep pattern was run over its own draft's step lines (script in this session; the pattern is copied from the draft).

| Phase | Gate pattern | Unticked steps it should count | It counts | Verdict |
|---|---|---|---|---|
| 6 (main) | `6\.[1-8]\.[0-9]+` | 1 (6.7.2) | 1 | OK. Gate 6.8 is two-part and is blocked by 6.7.2. |
| 7 | `7\.[1-5]` | 11 | 11 | OK (no x.6.x steps) |
| 8 | `8\.[1-5]` | 11 | 11 | OK |
| 9 | `9\.[1-7]` | 19 (incl. 9.8.1) | 18 | DEFECT: misses 9.8.1, so the gate prints 0 with 9.8.1 open |
| 10 | `10\.[1-5]` | 16 (incl. 10.6.1) | 15 | DEFECT: misses 10.6.1 |
| 11 | `11\.[1-4]` | 11 | 11 | OK |
| 12 | `12\.[1-4]` | 11 | 11 | OK |
| 13 | `^- \[ \] \*\*13\.[0-9]+\.[0-9]+\*\*` | 15 | 15 | OK |
| 14 | `^- \[ \] \*\*14\.[0-9]+\.[0-9]+\*\*` | 15 | 15 | OK |
| 15 | `\[ \] \*\*15\.[1-2]` | 3 | 3 | OK |
| 16 | `\[ \] \*\*16\.[1-2]` | 3 | 3 | OK |
| 17 | `\[ \] \*\*17\.[1-2]` | 3 | 3 | OK |

None of the gate patterns matches its own gate line. Tested directly, not inferred from counts: the exact text of each of the 11 gate lines was run through its own pattern, and none matched (VERIFIED, method in the appendix).
Check lines: VERIFIED, all 129 Check lines in the 11 drafts contain PASS, a count, or MANUAL wording.

Both defects are in drafts that have not been adopted yet. Fix before Ledger adopts them: 9 and 10 need the pattern widened to all three-part ids, as the 13 and 14 drafts already do: `^- \[ \] \*\*9\.[0-9]+\.[0-9]+\*\*` and `^- \[ \] \*\*10\.[0-9]+\.[0-9]+\*\*`.

## 3. Network check (this session)

VERIFIED with curl from the sandbox:
- `https://overpass-api.de/api/status`: no response (000)
- `https://overpass.kumi.systems/api/status`: 200
- `https://tile.openstreetmap.org/0/0/0.png`: 200
- `https://pypi.org/simple/`, `https://registry.npmjs.org/`: 200
- `https://api.github.com` (no token): 403. With the session token the repo endpoint returns 200.
- `https://api.openstreetmap.org/api/0.6/capabilities`: 200 (added in this revision).

LIVE_STREAMING.md says the sandbox allows only github.com, npm and pypi. This session reached two other hosts, so the doc's statement is out of date or the allowlist differs. No Overpass query has been run. The live fetch check is UNVERIFIED until a run with access.

## 4. Steps that assume a pre-built pack

Key: NOTE = the step needs a live-path check or a rewording. DEFECT = see section 2. OK = no change needed.

### Phase 6 (on main)

All 11 three-part steps except 6.7.2 are ticked on main (VERIFIED at c40bf21). The rows 6.1.1 to 6.5.1 are done steps. Their NOTE is a live-path check still to add, not an open step.

| Step | What assumes a pack | Note |
|---|---|---|
| 6.1.1 | DCP2 fields are the carrier | NOTE: D-054's six fields stay. Say the live fetch maps the same OSM tags to the same `src` tags. |
| 6.1.2 | Round trip of `.dcp` files | NOTE: pack-path check only. Add a live-path check on a recorded Overpass JSON fixture. `tests/fixtures/overpass/` on main holds only `README.md` and `pilot_tile_sample.json` (VERIFIED at c40bf21; the second is hand-written, UNVERIFIED against the live service). The recorded Overpass fixture from PR #168 is not on main. |
| 6.1.3 | `compile.py --pilot` prints `road width from class:` | NOTE: pack compiler line. The live builder needs its own count line. |
| 6.2.1 | CI wording "widths from the pack" | NOTE: feed the width function from fixtures so the test needs no compiled pack. |
| 6.3.1 | junctions cluster endpoints within 1 m | NOTE: a junction on a tile edge needs the neighbour tile's ways. Add a fixture test with one junction split across two tiles. Without it, seams appear at tile edges during play. |
| 6.5.1 | sidewalks skipped "outside the pilot box" | NOTE: `config/pilot.yaml` is pack-era. Say "outside the streamed area, or where sidewalk=no". |
| 6.7.2 | FrameProbe "over the pilot" | NOTE: the budget measures build and draw. The fetch is asynchronous and must not block a frame (LIVE §4). Record fetch time separately. The live part is UNVERIFIED in the sandbox. |
| 6.8.1, 6.8 | preview release, gate | OK |

### Phase 7 (draft on branch arena/d3505210-grand-theft-auto-capital-city; PR #143 closed, not merged)

| Step | What assumes a pack | Note |
|---|---|---|
| 7.1.1 | `DCP3.md`, a `schema 3` pack field list | NOTE: write the record contract first (fields, units, `src`). The pack schema derives from it. Live fields come from `building=*`, `roof:shape`, `roof:colour`, `building:material`, `building:levels`. |
| 7.1.2 | `schema 2` file loads with new fields unknown | NOTE: pack-path only. Add a live fixture test. |
| 7.1.3 | `compile.py --pilot \| grep -c "building roof from class:"` | NOTE: as 6.1.3. |
| 7.x aerial | BLOCKED, no aerial source in `config/sources.yaml` | OK. Still blocked for a reason that is not pack-related. |

### Phase 8 (draft on branch arena/d3505210-grand-theft-auto-capital-city; PR #143 closed, not merged)

| Step | What assumes a pack | Note |
|---|---|---|
| 8.1.1 | `DCP4.md` `tree` and `furniture` records | NOTE: the live query must add `natural=tree` and the furniture nodes. That adds payload and request cost per tile. Count it in the rate budget (LIVE, Constraints). |
| 8.2.1 | lamps "seeded by the pack id" | NOTE: seed from the tile key, so a re-fetch puts lamps in the same places. Check line is pack-only. |
| 8.2.2 | "one draw call per tree type per pack" | NOTE: per tile. |
| 8.2.x | `schema 4` round trip | NOTE: pack-path only. |

### Phase 9 (draft on branch arena/0a41806b-grand-theft-auto-capital-city; PR #151 closed, not merged)

| Step | What assumes a pack | Note |
|---|---|---|
| GI decision step | "survives pack streaming at 420 m/520 m (4.2.1)" | NOTE: the 420/520 m rule carries over (LIVE §3 unloads beyond 520 m), but the unit is a tile. Restate. |
| Several | "the pilot" as the scope, `PilotStreamed.tscn` | NOTE: the pilot is a fixture area under live streaming. Say so. |
| 9.8 gate | pattern misses 9.8.1 | DEFECT (section 2) |

### Phase 10 (draft on branch arena/0a41806b-grand-theft-auto-capital-city; PR #151 closed, not merged)

| Step | What assumes a pack | Note |
|---|---|---|
| 10.3.2 | "buildings in the streamed pilot" | NOTE: "the streamed area". |
| 10.3.4 | streamer follows the car; test "across a pack boundary with synthetic pilot packs" | NOTE: the aim already matches live. The test must use recorded-response tiles and the tile cache, not packs. |
| 10.3.5 | spawn "on a pilot road" | NOTE: spawn must wait for the tile to build, or use the placeholder (LIVE §4). |
| Vehicle note | "no pack schema change" | OK. Vehicles are procedural, so they need no pack under live streaming either. |
| 10.6 gate | pattern misses 10.6.1 | DEFECT (section 2) |

### Phase 11 (on main, docs/plans/phase-11.md; PR #145 merged)

| Step | What assumes a pack | Note |
|---|---|---|
| 11.x `traffic_graph.build(roads)` | pure function over road records | OK. The test uses fixture records. The "Depends on: Phase 6 (DCP2)" line should read "road record fields (DCP2 contract)", so it holds for both paths. |

### Phase 12 (on main, docs/plans/phase-12.md; PR #145 merged)

| Step | What assumes a pack | Note |
|---|---|---|
| 12.1 minimap | "draws pack roads within 300 m" | NOTE: "streamed roads". The floating-origin rule stays. |
| 12.2.1 | "Full map from the pilot pack" | NOTE: a full map cannot come from a live fetch of the whole region. Redefine as "map of what is streamed and cached, with unloaded areas marked", or move it to Phase 16. |
| Map screen | no attribution step | NOTE: add "© OpenStreetMap contributors" on the map screen. The charter requires it on screen. |

### Phase 13 (on main, docs/plans/phase-13.md; PR #153 merged)

| Step | What assumes a pack | Note |
|---|---|---|
| AudioFrameProbe check | greps `packs=[1-9]...` in the output | NOTE: under live streaming the probe prints a tile count. Either the output line changes or the Check does. Its fixture set must be recorded responses. |

### Phase 14 (on main, docs/plans/phase-14.md; PR #153 merged)

| Step | What assumes a pack | Note |
|---|---|---|
| Tier table | "pack-cache size in MB" | NOTE: tile cache, on disk under `user://cache/` (LIVE §2). |
| 14.2.1 `quality_tier.gd` | "pack-cache limit used by the streaming code" | NOTE: tile cache. |
| 14.3.2 block LOD | "one mesh per pack beyond 3 km", Check greps `far_per_pack=1` | NOTE: per tile. The Check string changes with it. |
| Facade array | "not rebuilt per pack" | NOTE: per tile. |
| `tier_budgets.py` | pack-cache caps | NOTE: no budget yet for network requests. LIVE "Constraints" asks for one outstanding request and one request per tile. Add both as budgets. |

### Phase 15 (draft on branch arena/d0075bc8-grand-theft-auto-capital-city; PR #149 closed, not merged)

| Step | What assumes a pack | Note |
|---|---|---|
| 15.1.1 | `player_pos` in UTM metres | OK. NOTE: loading a save must fetch the tiles around the saved position, and must work offline from cache or placeholder (LIVE §4). |
| 15.2.1 | autosave "on crossing into a new tile/district" | NOTE: "tile" is now a live tile. Crossing may be frequent, so say how often autosave fires. |

### Phase 16 (draft on branch arena/d0075bc8-grand-theft-auto-capital-city; PR #149 closed, not merged): most of it is pack-based

Every step here names packs, `compile.py --region`, `verify_manifest.py`, or `leaked_packs`.

| Step | What assumes a pack | Note |
|---|---|---|
| 16.1.1 | packs for the full corridor, `manifest.json` | NOTE: under D-057 packs are a later speed-up. Keep it as the pack path, and give the live path its own coverage check. |
| Size | "~74.6 km × 70.3 km" | STALE: the north-south figure is low. Recomputed in this session with pyproj `Geod` (WGS84) from the `config/region.yaml` bounds: 70.59 km north-south along the meridian, 74.70 km east-west at mid-latitude; UTM 18N grid 74.68 × 70.57 km. Use about 74.7 km × 70.6 km. The 20,148 tile count below does not change. |
| Tile count | not stated | At 512 m, the box is 146 × 138 = 20,148 cells. This is a bounding-box count, before empty cells are removed. The live tile size is not decided in LIVE_STREAMING.md. Each first fetch is one Overpass request, so the rate limit (LIVE, Constraints) is the constraint. |
| 16.1.2 seams | roads, water, terrain match across adjacent packs | NOTE: Overpass returns a way that crosses a bbox edge in full, so the same way can arrive in two tile responses. Dedupe by OSM id (`way/…`) and test the duplicate count is 0. The draft does not cover this. |
| 16.2.x flyover | `loaded pack count`, `peak cache MB`, `leaked_packs=0` | NOTE: tile count, tile cache MB, and max outstanding requests = 1. |

### Phase 17 (draft on branch arena/d0075bc8-grand-theft-auto-capital-city; PR #149 closed, not merged)

| Step | What assumes a pack | Note |
|---|---|---|
| 17.1.1 export presets | "pack data paths resolved relative to the executable" | NOTE: packs are optional. `user://cache/` must be writable. A release with no network must show the placeholder. |
| Attribution | no step | NOTE: add a step that checks "© OpenStreetMap contributors" appears in the export and in the release notes. |

## 5. Cross-cutting notes (apply to every phase)

1. Each Check that greps `compile.py --pilot` or `packs=` is a pack-path check. Under live streaming each phase also needs one live-path check on recorded fixtures.
2. Overpass returns complete ways, so a way can appear in two tile responses. Dedupe by OSM id at fetch time, with a test.
3. Terms to change in drafts: pack → tile (live); pilot → streamed area, or fixture set; pack cache → tile cache.
4. Attribution appears in none of the drafts. Add it wherever a map or export shows OSM data (12, 17 at minimum).
5. D-057 is on main (`docs/DECISIONS.md` line 102, c40bf21). D-055 is not on main: PR #155 (Ledger-2, D-055 record changes) is closed and not merged (VERIFIED by API).
6. Stale number: phase 16 draft and `docs/VISION.md` line 15 say 70.3 km. The config bounds give about 70.6 km north-south (section 4). VISION.md is on main, so the records role or the owner corrects it.

## 6. What is not done, and why

- No edits to any other lane's files. The drafts for 7 to 17 are no longer open PRs (see section 1). The two gate defects (9.8.1, 10.6.1) sit in the 9 and 10 drafts on branch `arena/0a41806b-grand-theft-auto-capital-city` (PR #151 head now 6d58934769). This file records them and does not edit that branch.
- No backlog, code or config changes. `tools/ready.sh` is not run, because this is a docs-only change.
- Live Overpass queries: not run. UNVERIFIED.

## Appendix: how the figures were produced (VERIFIED in this session)

- Region size: `pyproj.Geod(ellps="WGS84")`, `inv()` between the `config/region.yaml` corners. N-S: 70.59 km on both the west and east meridians. E-W: 74.36 km (north edge), 75.03 km (south edge), 74.70 km (mid-latitude). UTM 18N (EPSG:32618, `Transformer.from_crs("EPSG:4326","EPSG:32618")`): width 74.68 km at mid-latitude, height 70.57 km along the west edge. Earlier hand figures (70.5, 70.7) are superseded.
- Tile count: 74.68 / 0.512 -> 146 columns, 70.57 / 0.512 -> 138 rows, 146 x 138 = 20,148 cells (bounding box).
- Gate self-match: for each draft, the gate line (for example `- [ ] **7.6** PHASE 7 GATE.`) was matched against that draft's gate pattern (for example `^- \[ \] \*\*7\.[1-5]`). Result: no match in all 11 drafts. Phase 6 on main (`6.8`, pattern `6\.[1-8]\.[0-9]+`): no match.
- Gate counts: unticked three-part step ids in each draft, counted against the gate pattern (section 2).
