# Backlog

This is the one list of work. Read it top to bottom. Do the first unticked step.

## How to read it
- **Phase** = a big chunk. Example: `## PHASE 1 — Pilot data`.
- **Subphase** = a group inside a phase. Example: `### 1.3 — Extract the map data`.
- **Step** = one job. Example: `- [ ] **N.N.N** Extract roads`. Each step has four parts:
  - **Do:** the list of things to do, in order.
  - **Check:** one command. It must pass exactly as written.
  - **Done when:** the plain-words finish line.
  - **Log:** the exact `tools/log.sh` line to write at the end.
- **Gate** = the last step of a phase. Nothing in the next phase starts until the gate is ticked.
- Ticking a step: change `- [ ]` to `- [x]` in the same commit as the work.

## Rules that apply to every step
1. Work on `main`. No branches.
2. Log `START` before you begin. Log `DONE` after you push.
3. Run `tools/ready.sh` before you push.
4. One step per commit. Commit message: `<step-id>: <what>`.
5. If a step says `MANUAL`, a person does it. Agents write a `BLOCKED` log line asking for it, then take the next step that does not depend on it.

---

## PHASE 0 — Foundation

Goal: the repo, the tools, and the first preview are working on `main`.

### 0.1 — Repo basics

- [x] **0.1.1** Confirm you are on `main`.
  - Do: run the command in Check.
  - Check: `git branch --show-current` prints `main`.
  - Done when: it prints `main`. If it prints anything else, run `git branch -M main` and check again.
  - Log: `tools/log.sh DONE 0.1.1 "on main"`

- [x] **0.1.2** Confirm generated files are ignored.
  - Do: nothing to type. Just read `.gitignore`.
  - Check: `git check-ignore out/ game/.godot/ tools/bin/` prints three lines.
  - Done when: all three paths print.
  - Log: `tools/log.sh DONE 0.1.2 "ignores confirmed"`

- [x] **0.1.3** Run the machine doctor.
  - Do: run the Check command.
  - Check: `tools/doctor.sh` exits 0 and says `doctor: required tools present`.
  - Done when: it says so.
  - Log: `tools/log.sh DONE 0.1.3 "doctor passed"`

### 0.2 — Engine proof

- [x] **0.2.1** Render the main scene to a picture.
  - Do: run the Check command.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/Main.tscn out/preview/main.png` (on the sandbox, use the path to the downloaded Godot in place of `tools/bin/godot`).
  - Done when: `out/preview/main.png` exists and is not empty.
  - Log: `tools/log.sh DONE 0.2.1 "main.png rendered"`

- [x] **0.2.2** Look at the picture.
  - Do: open `out/preview/main.png`. You should see grey-and-beige blocks on a ground plane under a blue sky.
  - Check: MANUAL — the picture shows buildings. If it is black or empty, log `BLOCKED 0.2.2` and stop.
  - Done when: a person or agent has looked and confirmed.
  - Log: `tools/log.sh DONE 0.2.2 "picture checked: buildings visible"`

- [x] **0.2.3** Render every preview scene.
  - Do: run the Check command.
  - Check: `GODOT=tools/bin/godot tools/capture_previews.sh out/preview` runs without error.
  - Done when: `out/preview/main.png` is refreshed.
  - Log: `tools/log.sh DONE 0.2.3 "capture_previews ok"`

### 0.3 — Working rules in place

- [x] **0.3.1** Read the rules.
  - Do: read `docs/START_HERE.md`, `docs/WORKFLOW.md`, `docs/COMMUNICATION.md`, `docs/RELEASES.md`, in that order.
  - Check: MANUAL — you can say, in one sentence each, what the three rules in START_HERE are.
  - Done when: the agent writes a one-line `NOTE` that it has read them.
  - Log: `tools/log.sh NOTE 0.3.1 "rules read"`

- [x] **0.3.2** Make the log and status files real.
  - Do: open `docs/LOG.md` and `docs/STATUS.md`. Check that `docs/STATUS.md` shows Phase 0 and the next step.
  - Check: `test -s docs/LOG.md && grep -q "Phase: 0" docs/STATUS.md`
  - Done when: the command exits 0.
  - Log: `tools/log.sh DONE 0.3.2 "log and status ok"`

- [x] **0.3.3** Run the ready check.
  - Do: run the Check command.
  - Check: `GODOT=tools/bin/godot tools/ready.sh` ends with `READY`.
  - Done when: it ends with `READY`.
  - Log: `tools/log.sh DONE 0.3.3 "ready check passes"`

### 0.4 — Remote and first preview (owner does 0.4.1)

- [x] **0.4.1** Create the GitHub repository.
  - Do: MANUAL — the owner creates an empty repository on GitHub (name: `Makemetherepo` or your choice). Copy its URL.
  - Check: MANUAL — the owner posts the URL in a `decision` issue.
  - Done when: the URL is in `docs/STATUS.md`.
  - Log: `tools/log.sh DECISION 0.4.1 "remote created: <url>"`

- [x] **0.4.2** Push `main` to GitHub.
  - Do: `git remote add origin <url>`, then `git push -u origin main`.
  - Check: `git ls-remote origin main` prints a commit ID.
  - Done when: the command prints a commit ID.
  - Log: `tools/log.sh DONE 0.4.2 "main pushed"`

- [x] **0.4.3a** Add the missing CI workflows.
  - Do: the repo has no `.github/workflows/` although `docs/RELEASES.md` and step 0.4.3 assume a `ci` workflow and a `preview-release` workflow. Add `.github/workflows/ci.yml` (on push to `main` and on pull requests to `main`: install xvfb/unzip, download Godot with `tools/get_godot.sh`, run `tools/doctor.sh` and `tools/ready.sh`) and `.github/workflows/preview-release.yml` (on `preview-*` tags and manual dispatch: capture previews with `tools/capture_previews.sh`, zip the project folder, create a pre-release with the PNGs and the zip attached). Added by the 2026-12-29 session because the tool 0.4.3 needs was missing; this is a new step, not an edit to 0.4.3.
  - Check: `test -s .github/workflows/ci.yml && test -s .github/workflows/preview-release.yml && grep -q '^on:' .github/workflows/ci.yml && grep -q 'preview-' .github/workflows/preview-release.yml && echo workflows-present`
  - Done when: it prints `workflows-present`.
  - Log: `tools/log.sh DONE 0.4.3a "ci and preview-release workflows added"`

- [x] **0.4.3** Confirm CI is green on `main`.
  - Do: open the Actions tab and wait for the `ci` run from the push.
  - Check: MANUAL — the run shows a green tick.
  - Done when: green. If red, log `BLOCKED 0.4.3` with the error and fix it as the next step (`FIX`).
  - Log: `tools/log.sh DONE 0.4.3 "ci green"`

- [x] **0.4.4** Publish the first preview.
  - Do: `git tag preview-0001 && git push origin preview-0001`.
  - Check: MANUAL — the Releases tab shows `Preview 0001` as a pre-release with PNGs attached.
  - Done when: the release is visible. Paste its link in the log.
  - Log: `tools/log.sh DONE 0.4.4 "preview 0001: <link>"`

### 0.5 — Gate

- [x] **0.5** PHASE 0 GATE.
  - Do: check that 0.1.1 to 0.4.4 are all ticked.
  - Check: `grep -c "\[ \] \*\*0\.[1-4]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`. Then update `docs/STATUS.md` to Phase 1.
  - Log: `tools/log.sh DONE 0.5 "PHASE 0 GATE passed"`

---

## PHASE 1 — Pilot data (downtown DC)

Goal: real map data for one small, famous piece of the city is cleaned, counted, and drawn on a picture.

### 1.1 — Pick the pilot box

- [x] **1.1.1** Read the region file.
  - Do: open `config/region.yaml`. Find the four `bounds_wgs84` numbers.
  - Check: `grep -c "bounds_wgs84" config/region.yaml` prints `1`.
  - Done when: you can say which number is north.
  - Log: `tools/log.sh DONE 1.1.1 "region read"`

- [x] **1.1.2** Create the pilot box file.
  - Do: create `config/pilot.yaml` with exactly this content:
    ```
    name: downtown_dc
    bounds_wgs84:
      west: -77.0530
      east: -76.9990
      south: 38.8830
      north: 38.9010
    must_contain:
      - { name: lincoln_memorial, lon: -77.0502, lat: 38.8893 }
      - { name: capitol, lon: -77.0091, lat: 38.8899 }
      - { name: white_house, lon: -77.0365, lat: 38.8977 }
      - { name: union_station, lon: -77.0063, lat: 38.8973 }
    ```
  - Check: `test -s config/pilot.yaml`
  - Done when: the file exists.
  - Log: `tools/log.sh DONE 1.1.2 "pilot.yaml written"`

- [x] **1.1.3** Check that the pilot box holds its landmarks.
  - Do: create `tools/check_pilot.py` (a small script that reads `config/pilot.yaml` and checks every `must_contain` point is inside the box). Use Python's built-in `yaml` only if installed; otherwise, write the four numbers into the script directly and say so in the log.
  - Check: `python3 tools/check_pilot.py` prints `pilot box OK` and exits 0.
  - Done when: it prints `pilot box OK`.
  - Log: `tools/log.sh DONE 1.1.3 "pilot box holds landmarks"`

- [x] **1.1.4** Phase-1 pilot size decision.
  - Do: write a `decision` note to `docs/DECISIONS.md` as D-011: "Pilot is 4 km by 2 km around the Mall (8 packs of 1 km), not one pack. Reason: the Lincoln Memorial and the Capitol are 4 km apart." Replace the D-005 line about one pack.
  - Check: `grep -q "D-011" docs/DECISIONS.md`
  - Done when: the grep finds it.
  - Log: `tools/log.sh DECISION 1.1.4 "D-011 pilot size"`

### 1.2 — Sources

- [x] **1.2.1** Write the source list.
  - Do: create `config/sources.yaml`. Add one entry: `dc_osm`, with URL `https://download.geofabrik.de/north-america/us/district-of-columbia-latest.osm.pbf`, licence `ODbL 1.0`, and `sha256: TBD`.
  - Check: `grep -q "dc_osm" config/sources.yaml`
  - Done when: the grep finds it.
  - Log: `tools/log.sh DONE 1.2.1 "sources.yaml started"`

- [x] **1.2.2** Download the DC map extract.
  - Do: the download runs on a GitHub runner, not in the sandbox (D-012, D-021). `.github/workflows/data-pilot.yml` downloads the URL from 1.2.1 to `data/raw/` and records its sha256. Find that run's report and copy the recorded digest into `config/sources.yaml`.
  - Check: `S=$(grep -o 'sha256: [0-9a-f]\{64\}' config/sources.yaml | head -1 | cut -c9-); gh release view data-report-5 --repo freeparkingNY2012/Grand-Theft-Auto-Capital-City --json body --jq .body | grep -q "$S" && echo runner-download-verified`
  - Done when: the check prints `runner-download-verified`. (Original Check, a local file at `data/raw/`, cannot pass in the sandbox; see D-021.)
  - Log: `tools/log.sh DONE 1.2.2 "runner download verified: run <id>, report data-report-<n>"`

- [x] **1.2.3** Record the file's fingerprint.
  - Do: run `sha256sum data/raw/district-of-columbia-latest.osm.pbf`. Replace `sha256: TBD` in `config/sources.yaml` with that value.
  - Check: `grep -q "sha256: TBD" config/sources.yaml || echo recorded`
  - Done when: it prints `recorded`.
  - Log: `tools/log.sh DONE 1.2.3 "sha256 recorded"`

### 1.3 — Extract the map data

- [x] **1.3.1** Install the map reader.
  - Do: `python3 -m pip install --user osmium` (if pip refuses, use `python3 -m venv .venv && .venv/bin/pip install osmium` and log which one you used).
  - Check: `python3 -c "import osmium; print('osmium ok')"`
  - Done when: it prints `osmium ok`.
  - Log: `tools/log.sh DONE 1.3.1 "osmium installed"`

- [x] **1.3.2** Extract the roads inside the pilot box.
  - Do: create `tools/data/extract_pilot.py`. It reads the PBF with osmium, keeps ways with a `highway` tag whose nodes are inside `config/pilot.yaml`, and writes `data/clean/roads.geojson`. Keep the tags `highway`, `name`, `lanes`, `oneway`, `maxspeed`.
  - Check: `python3 tools/data/extract_pilot.py roads && python3 -c "import json; print(len(json.load(open('data/clean/roads.geojson'))['features']), 'roads')"`
  - Done when: it prints a number above 500.
  - Log: `tools/log.sh DONE 1.3.2 "roads: <number> features"`

- [x] **1.3.3** Extract the buildings inside the pilot box.
  - Do: same script, mode `buildings`. Ways or relations with a `building` tag. Keep `building`, `height`, `building:levels`, `name`.
  - Check: `python3 tools/data/extract_pilot.py buildings && python3 -c "import json; print(len(json.load(open('data/clean/buildings.geojson'))['features']), 'buildings')"`
  - Done when: it prints a number above 1000.
  - Log: `tools/log.sh DONE 1.3.3 "buildings: <number> features"`

- [x] **1.3.4** Make the data folder safe to lose.
  - Do: confirm `data/` is in `.gitignore`.
  - Check: `git check-ignore data/clean/roads.geojson`
  - Done when: the path prints.
  - Log: `tools/log.sh DONE 1.3.4 "data ignored by git"`

### 1.4 — Check and look

- [x] **1.4.1** Write the coverage report.
  - Do: create `tools/data/coverage.py`. It counts buildings with a `height` or `building:levels` tag, and roads with a `lanes` tag, and writes `reports/coverage_pilot.md` with two percentages.
  - Check: `python3 tools/data/coverage.py && test -s reports/coverage_pilot.md`
  - Done when: the file exists and shows two percentages.
  - Log: `tools/log.sh DONE 1.4.1 "coverage report written"`

- [x] **1.4.2** Draw the pilot map.
  - Do: create `tools/data/plot_pilot.py`. It draws roads as grey lines and buildings as filled shapes, on a plain background, and saves a PNG.
  - Check: `python3 tools/data/plot_pilot.py out/preview/pilot_map.png && test -s out/preview/pilot_map.png`
  - Done when: the file exists.
  - Log: `tools/log.sh DONE 1.4.2 "pilot map drawn"`

- [x] **1.4.3** Look at the map and publish it.
  - Do: open `out/preview/pilot_map.png`. Check that the Mall runs roughly east–west and the river is on the south edge. Then publish a preview as in `docs/RELEASES.md`.
  - Check: MANUAL — the release exists on GitHub, or the log says `preview pending`.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 1.4.3 "pilot map released"`

### 1.5 — Gate

- [x] **1.5** PHASE 1 GATE.
  - Do: confirm 1.1.1 to 1.4.3 are ticked. Update `docs/STATUS.md` to Phase 2.
  - Check: `grep -c "\[ \] \*\*1\.[1-4]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 1.5 "PHASE 1 GATE passed"`

---

## PHASE 2 — The pack format (DCP1)

Goal: a small, tested file format that holds one piece of the city, readable from Python and from Godot.

### 2.1 — Write the spec

- [x] **2.1.1** Write the format document.
  - Do: create `docs/tech/DCP1.md`. Describe: the 4-byte magic `DCP1`, a version number, a JSON header (pack id, bounds, record counts, schema version, sha256 of the body), then the body. The body holds one column per field, stored in order, integers delta-coded, the whole body zlib-compressed.
  - Check: `test -s docs/tech/DCP1.md`
  - Done when: the file exists and names the magic, header, and body.
  - Log: `tools/log.sh DONE 2.1.1 "DCP1 spec written"`

- [x] **2.1.2** Write the field list.
  - Do: in `docs/tech/DCP1.md`, add a table of the record types we store: `road` and `building`. For each field give name, type, unit, and the `src` tag meaning.
  - Check: `grep -c "| " docs/tech/DCP1.md` prints a number above 10.
  - Done when: the table exists.
  - Log: `tools/log.sh DONE 2.1.2 "field table written"`

### 2.2 — The pack grid

- [x] **2.2.1** Make the grid of 1 km packs.
  - Do: create `tools/pack/grid.py`. It splits `config/pilot.yaml` into 1 km square cells (the pilot should give 8 cells: 4 wide, 2 tall) and writes `config/pack_grid.csv` with columns `pack_id,west,south,east,north`. Pack ids look like `P_<col>_<row>`.
  - Check: `python3 tools/pack/grid.py && wc -l < config/pack_grid.csv`
  - Done when: the number printed is `9` (8 packs plus a header).
  - Log: `tools/log.sh DONE 2.2.1 "pack grid: 8 packs"`

### 2.3 — The writer

- [x] **2.3.1** Write the packer.
  - Do: create `tools/pack/dcp1.py` with a function `write_pack(path, pack_id, records)` that follows `docs/tech/DCP1.md` exactly. Use only the Python standard library (`struct`, `json`, `zlib`, `hashlib`).
  - Check: `python3 -c "import sys; sys.path.insert(0,'tools/pack'); import dcp1; print('dcp1 imports')"`
  - Done when: it prints `dcp1 imports`.
  - Log: `tools/log.sh DONE 2.3.1 "writer imports"`

- [x] **2.3.2** Test the writer.
  - Do: create `tools/tests/test_dcp1_writer.py` with one test: write a pack with two fake roads, then read the first 4 bytes and check they are `DCP1`.
  - Check: `python3 -m unittest tools/tests/test_dcp1_writer.py`
  - Done when: it says `OK`.
  - Log: `tools/log.sh DONE 2.3.2 "writer test ok"`

### 2.4 — The Python reader

- [x] **2.4.1** Write the reader.
  - Do: add `read_pack(path)` to `tools/pack/dcp1.py`. It returns the same records you wrote.
  - Check: `python3 -m unittest tools/tests/test_dcp1_writer.py`
  - Done when: `OK`.
  - Log: `tools/log.sh DONE 2.4.1 "reader added"`

- [x] **2.4.2** Round-trip test.
  - Do: create `tools/tests/test_dcp1_roundtrip.py`. Write a pack, read it back, and check every value is equal. Also check that writing the same pack twice gives identical bytes.
  - Check: `python3 -m unittest tools/tests/test_dcp1_roundtrip.py`
  - Done when: `OK`.
  - Log: `tools/log.sh DONE 2.4.2 "round trip ok, deterministic"`

### 2.5 — The Godot reader

- [x] **2.5.1** Write the Godot reader.
  - Do: create `game/world/streaming/dcp1_reader.gd`. It has one static function `read_pack(path: String) -> Dictionary` that does the same job as the Python reader.
  - Check: MANUAL — the file exists and has no syntax errors when opened in Godot (the editor shows no red text).
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 2.5.1 "gdscript reader written"`

- [x] **2.5.2** Make a Godot test scene.
  - Do: create `game/scenes/tests/ReaderTest.tscn` with a script that reads one pack from `out/packs/test/` and prints `PASS` if the record count is right.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/ReaderTest.tscn out/preview/reader.png 5` shows `PASS` in the output.
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 2.5.2 "godot reader PASS"`

### 2.6 — Parity

- [x] **2.6.1** Compare the two readers.
  - Do: write one test pack with Python. Read it with Python and with the Godot test scene. Compare record counts and the sha256 of the body.
  - Check: `tools/parity.sh` prints `PARITY OK`. (Write this script in this step.)
  - Done when: it prints `PARITY OK`.
  - Log: `tools/log.sh DONE 2.6.1 "python and godot agree"`

### 2.7 — Gate

- [x] **2.7** PHASE 2 GATE.
  - Do: confirm 2.1.1 to 2.6.1 are ticked. Update `docs/STATUS.md` to Phase 3.
  - Check: `grep -c "\[ \] \*\*2\.[1-6]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 2.7 "PHASE 2 GATE passed"`

---

## PHASE 3 — The offline compiler

Goal: one command turns the cleaned map data into finished packs, the same way every time.

### 3.1 — Fusion rules

- [x] **3.1.1** Write the priority file.
  - Do: create `config/fusion.yaml`. For each field (height, levels, lanes, name, road class), list the sources in order of trust, and the procedural fallback to use when none has it.
  - Check: `test -s config/fusion.yaml`
  - Done when: the file exists.
  - Log: `tools/log.sh DONE 3.1.1 "fusion rules written"`

- [x] **3.1.2** Check the priority file.
  - Do: create `tools/fuse/check_rules.py` that loads `config/fusion.yaml` and fails if any field has no fallback.
  - Check: `python3 tools/fuse/check_rules.py` prints `rules OK`.
  - Done when: `rules OK`.
  - Log: `tools/log.sh DONE 3.1.2 "rules checked"`

### 3.2 — Fuse the records

- [x] **3.2.1** Build records from the cleaned data.
  - Do: create `tools/fuse/run.py`. It reads `data/clean/roads.geojson` and `buildings.geojson`, applies `config/fusion.yaml`, and writes one record per feature with a `src` tag on every field.
  - Check: `python3 tools/fuse/run.py --pilot && ls data/fused/`
  - Done when: `data/fused/` has `roads.json` and `buildings.json`.
  - Log: `tools/log.sh DONE 3.2.1 "records fused"`

- [x] **3.2.2** Test the fusion.
  - Do: create `tools/tests/test_fuse.py` with one test: a building with no height gets a height from the fallback and `src` = `PROC`.
  - Check: `python3 -m unittest tools/tests/test_fuse.py`
  - Done when: `OK`.
  - Log: `tools/log.sh DONE 3.2.2 "fusion test ok"`

### 3.3 — Fill the gaps

- [x] **3.3.1** Procedural heights.
  - Do: in `tools/fuse/run.py`, give buildings without a height a height from `levels × 3.2 m`, or a seeded random value (seed from the pack id) if there are no levels.
  - Check: `python3 tools/fuse/run.py --pilot --twice` prints `identical`.
  - Done when: it prints `identical`. (Two runs gave the same output.)
  - Log: `tools/log.sh DONE 3.3.1 "procedural heights, deterministic"`

### 3.4 — Compile the packs

- [x] **3.4.1** Compile the pilot packs.
  - Do: create `tools/pack/compile.py`. It writes one DCP1 file per row in `config/pack_grid.csv` into `out/packs/pilot/`.
  - Check: `python3 tools/pack/compile.py --pilot && python3 tools/pack/verify.py out/packs/pilot`
  - Done when: `verify.py` prints `8 packs OK`.
  - Log: `tools/log.sh DONE 3.4.1 "8 pilot packs compiled"`

- [x] **3.4.2** Make the compiler skip unchanged packs.
  - Do: store a sha256 of each pack's inputs in `out/packs/pilot/manifest.json`. On the next run, skip packs whose inputs did not change.
  - Check: `python3 tools/pack/compile.py --pilot` run a second time prints `0 rebuilt`.
  - Done when: it prints `0 rebuilt`.
  - Log: `tools/log.sh DONE 3.4.2 "incremental compile"`

### 3.5 — Look at the packs

- [x] **3.5.1** Draw the packs.
  - Do: create `tools/pack/preview.py`. It draws each pack's buildings and roads, coloured by `src` tag, and saves a PNG.
  - Check: `python3 tools/pack/preview.py out/preview/pilot_packs.png && test -s out/preview/pilot_packs.png`
  - Done when: the file exists.
  - Log: `tools/log.sh DONE 3.5.1 "pack picture drawn"`

- [x] **3.5.2** Look and publish.
  - Do: open the picture. Check that every pack has something in it. Publish a preview.
  - Check: MANUAL — the release exists, or the log says `preview pending`.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 3.5.2 "pack preview released"`

### 3.6 — Gate

- [x] **3.6** PHASE 3 GATE.
  - Do: confirm 3.1.1 to 3.5.2 are ticked. Update `docs/STATUS.md` to Phase 4.
  - Check: `grep -c "\[ \] \*\*3\.[1-5]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 3.6 "PHASE 3 GATE passed"`

---

## PHASE 4 — Streaming and the first real city

Goal: the game loads the pilot packs around the camera, builds the roads and buildings, and keeps the frame rate steady while moving.

### 4.1 — Find packs

- [x] **4.1.1** Pack index.
  - Do: create `game/world/streaming/pack_index.gd`. It reads `out/packs/pilot/manifest.json` and can return the pack ids near a point.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/PackIndexTest.tscn out/preview/pack_index.png 5` shows `PASS`.
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 4.1.1 "pack index PASS"`

### 4.2 — Load and unload

- [x] **4.2.1** Keep-near streaming.
  - Do: create `game/world/streaming/keep_near.gd`. Load a pack when the camera is within 420 m. Unload it only when the camera is beyond 520 m. (The gap stops packs flickering on and off at the edge.)
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/KeepNearTest.tscn out/preview/keep_near.png 5` shows `PASS` for a scripted walk.
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 4.2.1 "keep-near PASS"`

### 4.3 — Floating origin

- [x] **4.3.1** Shift the world origin.
  - Do: when the camera is more than 1000 m from the origin, move the origin to the camera and move everything else by the same amount.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/OriginTest.tscn out/preview/origin.png 5` shows `PASS` (position error under 1 mm).
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 4.3.1 "floating origin PASS"`

### 4.4 — Build the geometry

- [x] **4.4.1** Road ribbons.
  - Do: create `game/world/roads/road_mesh.gd`. Turn each road from the pack into a flat strip of grey mesh, built on a background thread (`WorkerThreadPool`), added to the scene on the main thread.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/roads.png 60` runs without errors.
  - Done when: `out/preview/roads.png` shows grey road lines.
  - Log: `tools/log.sh DONE 4.4.1 "roads built"`

- [x] **4.4.2** Buildings from the packs.
  - Do: create `game/world/buildings/building_mesh.gd`. Extrude each building footprint to its height. Flat colour per building for now.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/buildings.png 60` runs without errors.
  - Done when: `out/preview/buildings.png` shows buildings on roads.
  - Log: `tools/log.sh DONE 4.4.2 "buildings built"`

### 4.5 — Steady frames

- [x] **4.5.1** Frame check.
  - Do: write the frame time during a 300-frame run to `reports/frames_sandbox.txt`. (The bench is done properly in Phase 14. This is a rough check only.)
  - Check: `test -s reports/frames_sandbox.txt`
  - Done when: the file exists and its worst frame is under 50 ms on the sandbox.
  - Log: `tools/log.sh DONE 4.5.1 "rough frame check written"`

### 4.6 — Preview and gate

- [x] **4.6.1** Publish the streamed city.
  - Do: add `game/scenes/PilotStreamed.tscn` and the `buildings.png` and `roads.png` captures to `tools/preview_scenes.txt`. Run the preview workflow (tag `preview-NNNN`).
  - Check: MANUAL — the release exists with the PNGs attached.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 4.6.1 "streamed city released: <link>"`

- [x] **4.6** PHASE 4 GATE.
  - Do: confirm 4.1.1 to 4.6.1 are ticked. Update `docs/STATUS.md` to Phase 5 (Terrain and water, to be written when we get there).
  - Check: `grep -c "\[ \] \*\*4\.[1-6]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 4.6 "PHASE 4 GATE passed"`

---

---

## PHASE 5 — Terrain and water

Goal: real ground under the streamed city and the water beside it. The pilot packs get terrain heights from a DEM, the game builds chunked terrain meshes under the roads and buildings, and the Potomac, Tidal Basin and harbour read as water at sea level in the preview.

Reconciled 2026-12-29 by the agent that passed gate 4.6 and took the first four steps. Two sessions wrote a Phase 5 at the same time; this is the merged one, and it keeps every step either of them wrote under one unique id (D-042). Storage decision: heights live in their own `DTM1` tile files, not as a `DCP1` pack column (D-042) — see `docs/tech/TERRAIN.md`.

Standing constraints for this phase:
- The DEM host is not promised reachable from the sandbox (see `docs/SANDBOX.md`); downloads run on a GitHub runner and report back as text, the D-012/D-021 pattern. No new CI workflow without a decision (D-014 on main): extend the existing `data-pilot` workflow or record a decision.
- Python tools stay standard-library only unless a step records why not (the `tools/data/raster.py` PNG writer is the model).
- Terrain approach is D-009 (proposed): Godot chunked meshes first; the Terrain3D addon only after the 5.1 spike.

### 5.1 — Spike: how terrain is built

- [x] **5.1.1** Write the terrain spike notes.
  - Do: create `docs/tech/TERRAIN_SPIKE.md` comparing (a) Godot chunked `ArrayMesh` heightfields aligned to the 128 m pack tiles, built from pack data on worker threads like `road_mesh.gd`, against (b) the Terrain3D addon (licence, Godot 4.4.x compatibility, whether its data fits the DCP1 pack streaming model, edit-time vs runtime data). End with a recommendation.
  - Check: `test -s docs/tech/TERRAIN_SPIKE.md`
  - Done when: the file exists and names both options and the recommendation.
  - Log: `tools/log.sh DONE 5.1.1 "terrain spike written"`

- [ ] **5.1.2** Prototype one heightfield chunk in CI.
  - Do: add a test scene under `game/scenes/tests/` that builds one chunked heightfield mesh from a fixed synthetic height grid (a ramp and a pit, no DEM yet) on a worker thread, prints `PASS` with its vertex and triangle counts, and saves a picture via `tools/shot.sh`. Wire it into `.github/workflows/ci.yml` the same way the other test scenes are wired (proof lines as check-run annotations).
  - Check: MANUAL — the CI run on the exact commit shows the scene's `PASS` annotation (sandbox has no Godot; D-017).
  - Done when: CI proves the prototype builds and renders without errors.
  - Log: `tools/log.sh DONE 5.1.2 "terrain chunk prototype PASS on CI run <id>"`

- [ ] **5.1.3** Decide the terrain approach.
  - Do: record the decision in `docs/DECISIONS.md` as the next free D-number, superseding D-009, based on `docs/tech/TERRAIN_SPIKE.md` and the 5.1.2 prototype numbers.
  - Check: `grep -q "TERRAIN_SPIKE" docs/DECISIONS.md`
  - Done when: the grep finds the entry and it states which option won and why.
  - Log: `tools/log.sh DECISION 5.1.3 "D-<n>: terrain approach decided (supersedes D-009)"`

### 5.2 — Elevation data

- [ ] **5.2.1** Add the DEM source to the source list.
  - Do: add a `usgs_srtm` entry to `config/sources.yaml`: SRTMGL1 `.hgt` tiles (1 arc-second, about 30 m) covering `config/region.yaml` (tiles N38W078, N38W077, N39W078, N39W077; the pilot box sits in N38W078), licence public domain (USGS), `sha256: TBD` per file, following the `dc_osm` entry's shape. Add an `ASSETS.md` row for SRTM data in the same commit.
  - Check: `grep -q "usgs_srtm" config/sources.yaml && grep -q "SRTM" docs/ASSETS.md`
  - Done when: both greps pass.
  - Log: `tools/log.sh DONE 5.2.1 "SRTM DEM source listed"`

- [ ] **5.2.2** Download the DEM tiles on a runner and record their fingerprints.
  - Do: extend `.github/workflows/data-pilot.yml` (or record a decision for a separate workflow) with a step that downloads the four tiles to `data/raw/srtm/` on the runner and emits each tile's sha256 as a check-run annotation titled `srtm_sha256_<tile>`, the `dc_osm_sha256` pattern from 1.2.2. Then replace each `sha256: TBD` in `config/sources.yaml` with the digest read back from the annotations API.
  - Check: `S=$(grep -o 'sha256: [0-9a-f]\{64\}' config/sources.yaml | head -1 | cut -c9-); test -n "$S" && echo recorded`
  - Done when: it prints `recorded`, and every tile digest in `sources.yaml` was read back from a runner annotation this session (say which run in the log).
  - Log: `tools/log.sh DONE 5.2.2 "SRTM tiles downloaded on runner <id>, sha256 recorded"`

- [ ] **5.2.3** Write the DEM reader.
  - Do: create `tools/data/dem.py`: read SRTM `.hgt` tiles (1201×1201 big-endian int16, metres, nodata -32768) with `struct` only, and offer elevation at a lon/lat by bilinear interpolation across tile edges. Add `tools/tests/test_dem.py` with a hand-written tiny tile fixture (border values, nodata handling, interpolation at a tile edge).
  - Check: `python3 -m unittest tools/tests/test_dem.py`
  - Done when: it says `OK`.
  - Log: `tools/log.sh DONE 5.2.3 "DEM reader ok"`

- [ ] **5.2.4** Draw and count the pilot elevation.
  - Do: create `tools/data/dem_plot.py`. It samples the DEM over `config/pilot.yaml` on a coarse grid, prints min/max/mean elevation in metres, and writes a height-shaded PNG (the `tools/data/raster.py` writer). Run it on the runner-downloaded tiles through the same report channel as 1.4.2 if the tiles are not in the sandbox.
  - Check: `python3 tools/data/dem_plot.py out/preview/dem_pilot.png && test -s out/preview/dem_pilot.png`
  - Done when: the file exists and the log line carries the min/max/mean it printed.
  - Log: `tools/log.sh DONE 5.2.4 "pilot DEM drawn: min <a> m max <b> m mean <c> m"`

### 5.3 — Terrain heights in the packs

- [ ] **5.3.1** Decide how terrain heights ride in DCP1.
  - Do: write the decision (next free D-number) and update `docs/tech/DCP1.md`: either a new `terrain` record per pack holding tile-corner heights in mm (delta-coded like other integer columns, schema version bump), or a sidecar per pack. State the sample spacing (tile corners of the 128 m grid, i.e. 9×9 heights per tile) and how the Godot reader returns them.
  - Check: `grep -q "terrain" docs/tech/DCP1.md`
  - Done when: the spec names the terrain storage and the format document is updated in the same commit.
  - Log: `tools/log.sh DECISION 5.3.1 "D-<n>: terrain heights in DCP1 spec"`

- [ ] **5.3.2** Teach the writer and reader the terrain column.
  - Do: extend `tools/pack/dcp1.py` (writer and reader, both sides) for the 5.3.1 layout, stdlib only, and extend `tools/tests/test_dcp1_roundtrip.py` with a terrain round-trip assertion (values equal, bytes deterministic).
  - Check: `python3 -m unittest tools/tests/test_dcp1_roundtrip.py`
  - Done when: it says `OK`.
  - Log: `tools/log.sh DONE 5.3.2 "terrain column round-trips"`

- [ ] **5.3.3** Compile terrain heights into the pilot packs.
  - Do: extend `tools/pack/compile.py` to sample `tools/data/dem.py` at every tile corner in each pack's bounds and write the heights with the pack (falling back to a recorded 0 with `src` = PROC only where the DEM has nodata, and saying so in the output). Deterministic: the manifest input hash must cover the DEM tile digests.
  - Check: `python3 tools/pack/compile.py --pilot && python3 tools/pack/verify.py out/packs/pilot`
  - Done when: `verify.py` prints `8 packs OK` (or the pack count the grid then holds) and a second compile prints `0 rebuilt`.
  - Log: `tools/log.sh DONE 5.3.3 "terrain heights compiled into packs"`

### 5.4 — Terrain and water in the game

- [ ] **5.4.1** Build terrain chunk meshes.
  - Do: create `game/world/terrain/terrain_mesh.gd`. From a pack's terrain heights it builds one heightfield `ArrayMesh` per pack (worker-thread arrays, main-thread `MeshInstance3D`, the `road_mesh.gd` pattern), vertices in metres relative to the floating origin, normals from the height gradient. Empty or missing heights build nothing and say so.
  - Check: MANUAL — the file parses and its builder runs in the 5.4.3 scene on CI (D-017); no standalone check yet.
  - Done when: the builder exists and is exercised by 5.4.3's passing CI run.
  - Log: `tools/log.sh DONE 5.4.1 "terrain mesh builder written"`

- [ ] **5.4.2** Give the terrain a first material.
  - Do: colour terrain vertices by height band and slope (lowland green, urban grey-brown, steep rock) in the mesh builder or a small shader under `game/render/`; keep it flat-shaded and cheap. Record in the log what was deliberately not done (full triplanar blending stays a Techniques goal, not this step, unless the spike made it trivial).
  - Check: MANUAL — the 5.4.3 preview picture shows height bands, not stretched stripes (look at the PNG; if rendering cannot be seen, log `BLOCKED` with what CI proved instead).
  - Done when: bands are visible in the preview picture, or the BLOCKED line names the exact CI evidence that stands in.
  - Log: `tools/log.sh DONE 5.4.2 "terrain material v1 (height bands)"`

- [ ] **5.4.3** Put terrain under the streamed city.
  - Do: extend `game/scenes/PilotStreamed.tscn` (and its script) to add each loaded pack's terrain mesh, and lift roads and buildings onto the terrain: sample the pack's heights at each road/building centroid and offset the mesh instance by that height, so nothing floats or sinks where the ground moves. Print the terrain chunk count in the existing `PASS` line. Wire the scene shot into CI exactly as 4.4.1/4.4.2 did.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/terrain.png 60` runs without errors and shows `PASS` in the output (on the sandbox this is BLOCKED with the exact error; tick only from CI on the exact commit, D-017).
  - Done when: `PASS` appears on CI and the picture shows roads and buildings sitting on ground.
  - Log: `tools/log.sh DONE 5.4.3 "terrain under streamed city PASS"`

- [ ] **5.4.4** Add the water surface.
  - Do: add a sea-level water surface to `PilotStreamed`: a flat mesh at the DEM's sea level (0 m) sized to the loaded packs, semi-transparent blue, so the Potomac, Tidal Basin and harbour show where the terrain falls below it. OSM water polygons are deliberately deferred (note it in the log); this step is the level plane only.
  - Check: MANUAL — the preview picture shows a water band on the south/west edges of the pilot packs (look at the PNG, or log `BLOCKED` with the CI evidence standing in, as in 5.4.2).
  - Done when: water is visible at the pack edges in the preview, or the BLOCKED line is written.
  - Log: `tools/log.sh DONE 5.4.4 "water plane at sea level in PilotStreamed"`

### 5.5 — Look, publish, gate

- [ ] **5.5.1** Publish the terrain preview.
  - Do: add the terrain capture to `tools/preview_scenes.txt` if not already listed, then publish a preview release following `docs/RELEASES.md` (next `preview-NNNN` tag on main, never reused).
  - Check: MANUAL — the release exists on GitHub with the terrain PNG attached, or the log says `preview pending` with the exact blocker.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 5.5.1 "terrain preview released: <link>"`

- [ ] **5.5** PHASE 5 GATE.
  - Do: confirm 5.1.1 to 5.5.1 are ticked. Update `docs/STATUS.md` to Phase 6.
## PHASE 5 — Terrain and water

Goal: the ground the city stands on and the water beside it, cut from real elevation data, stored in tiles, streamed like the packs.

Written 2026-12-29 by the agent that passed gate 4.6, because the backlog's own rule is that a phase is written when the phase before it passes its gate. Decisions this breakdown assumes: D-009 (chunked meshes first, Terrain3D only after a spike), D-003 (EPSG:32618), D-012/D-021 (data work happens on a runner when the sandbox cannot reach the host), D-016 (synthetic fixtures are labelled), D-027 (a Check that needs a display is run on the runner and the DONE line says where).
- The DEM host is not promised reachable from the sandbox (`docs/SANDBOX.md`). Downloads run on a GitHub runner and report back as text, the D-012/D-021 pattern. No new CI workflow without a decision (D-014): extend `data-pilot.yml` or record a decision.
- Python tools stay standard-library only unless a step records why not (`tools/data/raster.py` is the model).
- Mesh approach: D-009 is still only Proposed. 5.1.5 to 5.1.7 settle it before any terrain mesh is wired into the game.

### 5.1 — The height tile format

- [x] **5.1.1** Write the terrain document.
  - Do: create `docs/tech/TERRAIN.md`: magic `DTM1`, a uint16 version, a uint32 header length, a JSON header (tile id, bounds, columns, rows, post spacing, sample type `int16`, unit `dm`, body lengths, `body_sha256`, CRS `EPSG:32618`), then a zlib body of little-endian `int16` samples in row-major order. Tile 512 m, post 16 m (33 x 33 samples), water not in the tile.
  - Check: `test -s docs/tech/TERRAIN.md`
  - Done when: the file exists and names the magic, the header keys and the body layout.
  - Log: `tools/log.sh DONE 5.1.1 "terrain spec written"`

- [x] **5.1.2** Cut the terrain grid.
  - Do: create `tools/terrain/grid.py`, writing `config/terrain_grid.csv` (`tile_id,west,south,east,north`, ids `T_<col>_<row>`, col 0 west, row 0 south, 512 m tiles on the ground).
  - Check: `python3 tools/terrain/grid.py && wc -l < config/terrain_grid.csv`
  - Done when: the line count is the tiles plus the header, and the script prints how many tiles it made.
  - Log: `tools/log.sh DONE 5.1.2 "terrain grid cut"`

- [x] **5.1.3** Write the height tile writer and reader.
  - Do: create `tools/terrain/dtm.py` with `write_tile` and `read_tile`, standard library only, following `docs/tech/TERRAIN.md`, refusing a file whose `body_length`, `body_sha256` or sample count disagrees with its header.
  - Check: `python3 -c "import sys; sys.path.insert(0,'tools/terrain'); import dtm; print('dtm imports')"`
  - Done when: it prints `dtm imports`.
  - Log: `tools/log.sh DONE 5.1.3 "height tile writer imports"`

- [x] **5.1.4** Test the height tile round trip.
  - Do: create `tools/tests/test_dtm.py`: a 33 x 33 ramp, every sample and header key, identical bytes on two writes, corrupted body refused.
  - Check: `python3 -m unittest tools/tests/test_dtm.py`
  - Done when: it says `OK`.
  - Log: `tools/log.sh DONE 5.1.4 "height tile round trip ok"`

- [ ] **5.1.5** Write the terrain approach notes.
  - Do: create `docs/tech/TERRAIN_SPIKE.md` comparing (a) Godot chunked `ArrayMesh` heightfields built from `DTM1` tiles on worker threads like `road_mesh.gd`, against (b) the Terrain3D addon (licence, Godot 4.4.x compatibility, whether its data fits the tile streaming model, edit-time vs runtime data). End with a recommendation.
  - Check: `test -s docs/tech/TERRAIN_SPIKE.md`
  - Done when: the file exists and names both options and the recommendation.
  - Log: `tools/log.sh DONE 5.1.5 "terrain spike written"`

- [ ] **5.1.6** Prototype one heightfield chunk in CI.
  - Do: add a test scene under `game/scenes/tests/` that builds one chunked heightfield mesh from a fixed synthetic height grid (a ramp and a pit, no DEM yet) on a worker thread, prints `PASS` with its vertex and triangle counts and saves a picture via `tools/shot.sh`. Wire it into `.github/workflows/ci.yml` the way the other test scenes are wired.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/TerrainTest.tscn out/preview/terrain_tile.png 5` prints `PASS` (on the runner if the sandbox has no Godot, D-027).
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 5.1.6 "heightfield chunk PASS"`

- [ ] **5.1.7** Decide the terrain approach.
  - Do: record the decision in `docs/DECISIONS.md` (D-009 becomes accepted or superseded) with the 5.1.5 recommendation and the 5.1.6 numbers behind it.
  - Check: `grep -q "D-009" docs/DECISIONS.md && echo recorded`
  - Done when: `recorded` is printed and the decision names the chosen approach.
  - Log: `tools/log.sh DONE 5.1.7 "terrain approach decided"`

### 5.2 — Elevation data

- [ ] **5.2.1** Add the DEM source to the source list.
  - Do: add a `usgs_dem` entry to `config/sources.yaml`: what it is (USGS 1/3 arc-second DEM, or 1 m lidar where a county publishes it), the URL, the licence, the CRS of the source, and `sha256:` written as the word TBD until a download records it.
  - Check: `grep -q usgs_dem config/sources.yaml && echo listed`
  - Done when: `listed` is printed.
  - Log: `tools/log.sh DONE 5.2.1 "DEM source listed"`

- [ ] **5.2.2** Download the DEM on a runner and record its fingerprint.
  - Do: extend `.github/workflows/data-pilot.yml` to download the DEM and clip it to the pilot box with a new `tools/terrain/extract_dem.py`, printing the sample count and the source sha256 the way the OSM steps do. Write the digest into `config/sources.yaml`.
  - Check: `grep -q "sha256: TBD" config/sources.yaml || echo recorded`, plus the runner's own report line in the `data-report-<run>` body (D-021 pattern).
  - Done when: the digest is recorded and the runner printed a non-zero sample count inside the pilot box.
  - Log: `tools/log.sh DONE 5.2.2 "DEM downloaded on the runner"`

- [ ] **5.2.3** Write the DEM reader.
  - Do: create `tools/terrain/dem.py` to read the clipped DEM into a `DTM1` tile: bilinear resample onto the 33 x 33 posts, metres to decimetres, `nodata` kept as `-32768`. Standard library only; if the source needs a decoder the standard library does not have, record that in the step's log and in a decision.
  - Check: `python3 -m unittest tools/tests/test_dem.py` (write the test with the reader, on a small fixture).
  - Done when: it says `OK`.
  - Log: `tools/log.sh DONE 5.2.3 "DEM reader ok"`

- [ ] **5.2.4** Draw and count the pilot elevation.
  - Do: create `tools/terrain/plot_dem.py` that draws the pilot's elevation as a grey PNG and prints the min, max and mean height. Look at the picture and describe it in the DONE line.
  - Check: `python3 tools/terrain/plot_dem.py out/preview/pilot_elevation.png && test -s out/preview/pilot_elevation.png`
  - Done when: the file exists and the printed min/max/mean are believable for downtown DC (0 m to about 60 m).
  - Log: `tools/log.sh DONE 5.2.4 "pilot elevation drawn and counted"`

### 5.3 — Heights into tiles and onto the screen

- [ ] **5.3.1** Compile heights into DTM1 tiles.
  - Do: create `tools/terrain/compile.py` that cuts the pilot DEM into the tiles of `config/terrain_grid.csv` and writes `out/terrain/pilot/<tile_id>.dtm` through `tools/terrain/dtm.py`, printing how many tiles it wrote and the height range.
  - Check: `python3 tools/terrain/compile.py --pilot && ls out/terrain/pilot/*.dtm | wc -l`
  - Done when: the printed count equals the tiles in `config/terrain_grid.csv` (40 for the pilot).
  - Log: `tools/log.sh DONE 5.3.1 "terrain tiles compiled"`

- [ ] **5.3.2** Build terrain chunk meshes.
  - Do: create `game/world/terrain/terrain_mesh.gd`: one `ArrayMesh` per `DTM1` tile, built on a `WorkerThreadPool` task and added on the main thread, the pattern of `game/world/roads/road_mesh.gd`. Heights become vertex `y` in metres (`sample / 10.0`).
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/TerrainTest.tscn out/preview/terrain_tiles.png 5` prints `PASS` (on the runner if needed).
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 5.3.2 "terrain mesh PASS"`

- [ ] **5.3.3** Give the terrain a first material.
  - Do: a flat material with a single colour and normals, so the ground reads as ground under the roads; no textures yet.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/TerrainTest.tscn out/preview/terrain_material.png 5` prints `PASS`.
  - Done when: `PASS` appears and the picture shows shaded ground, not a flat silhouette.
  - Log: `tools/log.sh DONE 5.3.3 "terrain material"`

- [ ] **5.3.4** Put the ground under the streamed city.
  - Do: extend `game/scenes/PilotStreamed.tscn` and `game/scripts/pilot_streamed.gd` so the terrain tiles near the camera load with the packs and the roads sit on the ground.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/roads_on_ground.png 60` prints `PASS: TERRAIN`.
  - Done when: `PASS: TERRAIN` appears in the output, on the runner if needed.
  - Log: `tools/log.sh DONE 5.3.4 "ground under the city"`

### 5.4 — Water

- [ ] **5.4.1** Add the sea-level water plane.
  - Do: add a flat, semi-transparent water surface to `PilotStreamed` at 0 m, sized to the loaded packs, so the Potomac, Tidal Basin and harbour show where the ground falls below it. OSM water polygons are deliberately deferred to 5.4.2; note that in the log.
  - Check: MANUAL — the preview picture shows a water band on the south/west edges of the pilot packs; if the picture cannot be looked at, log `BLOCKED` with the CI evidence standing in.
  - Done when: water is visible at the pack edges in the preview, or the `BLOCKED` line is written.
  - Log: `tools/log.sh DONE 5.4.1 "water plane at sea level in PilotStreamed"`

- [ ] **5.4.2** Extract water polygons.
  - Do: create `tools/data/extract_water.py` for `natural=water` ways and relations inside the pilot box, writing `data/clean/water.geojson`, and add it to the runner's data workflow with the counts in the run report.
  - Check: `python3 -m unittest tools/tests/test_extract_water.py` (write the test with the script).
  - Done when: the test says `OK` and the runner reports a non-zero water polygon count for the pilot box.
  - Log: `tools/log.sh DONE 5.4.2 "water polygons extracted"`

- [ ] **5.4.3** Draw the water from polygons.
  - Do: create `game/world/water/water_mesh.gd` from the water polygons at the height the data gives, replacing the plane where polygons exist, and add it to the streamed scene.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/water.png 60` prints `PASS: WATER`.
  - Done when: `PASS: WATER` appears, on the runner if needed.
  - Log: `tools/log.sh DONE 5.4.3 "water drawn from polygons"`

### 5.5 — Look, publish, gate

- [ ] **5.5.1** Publish the terrain preview.
  - Do: add the terrain capture to `tools/preview_scenes.txt` if it is not already listed, then publish a preview release following `docs/RELEASES.md` (next `preview-NNNN` tag on main, never reused).
  - Check: MANUAL — the release exists on GitHub with the terrain PNG attached, or the log says `preview pending` with the exact blocker.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 5.5.1 "terrain preview released: <link>"`

- [ ] **5.5** PHASE 5 GATE.
  - Do: confirm 5.1.1 to 5.5.1 are ticked. Update `docs/STATUS.md` to Phase 6 (roads in detail).
  - Check: `grep -c "\[ \] \*\*5\.[1-5]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 5.5 "PHASE 5 GATE passed"`

---

## PHASES 6–17 (not yet broken down)
---



These are written when the phase before them passes its gate. This avoids plans that go stale. The planned order is:

- 6 Roads in detail
- 7 Buildings in detail (procedural facades)
- 8 Vegetation and street furniture
- 9 Lighting and atmosphere (Forward+)
- 10 Vehicles
- 11 Traffic and police
- 12 Menus, map and HUD
- 13 Audio
- 14 Performance and quality tiers
- 15 Saves
- 16 Full region
- 17 Releases and builds

Each one follows the same layout: phase, subphases, steps, check, done-when, log.
