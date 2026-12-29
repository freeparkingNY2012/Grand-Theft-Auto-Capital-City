# Backlog

This is the one list of work. Read it top to bottom. Do the first unticked step.

## How to read it
- **Phase** = a big chunk. Example: `## PHASE 1 — Pilot data`.
- **Subphase** = a group inside a phase. Example: `### 1.3 — Extract the map data`.
- **Step** = one job. Example: `- [ ] **1.3.2** Extract roads`. Each step has four parts:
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

- [x] **0.4.2a** Make a render checkable from a session with no GPU (layered on 0.4.3a).
  - Merge note (2026-12-29): two sessions wrote `.github/workflows` at the same time. 0.4.3a was merged first and is what `preview-release.yml` still is. This step is what `ci.yml` now is on top of it: the same `ready` job, plus the extra checks below. Both are kept so the history is readable.
  - Why: a session cannot download Godot or run a display (issue #3), cannot read a run's log, artifacts or job summary either (those hosts are unreachable), and had no way to say a frame was real. Also, `README.md` and `docs/RELEASES.md` assume the render checks exist.
  - Do: in `.github/workflows/ci.yml`, run on every push and pull request (not only `main`), run `python3 -m unittest discover -s tools/tests`, fail on a frame that is not a PNG of at least 320x240, fail on a frame `tools/frame_stats.py --check` calls degenerate, publish each frame in the job summary and in check annotations so a GPU-less session can decode it (`docs/RENDER_CHECK.md`); add `tools/png_thumb.py` and `tools/frame_stats.py` and their tests; keep `preview-release.yml` as 0.4.3a wrote it.
  - Check: `gh run list --workflow=ci.yml --branch "$(git branch --show-current)" --limit=1 --json conclusion -q '.[0].conclusion'` prints `success`. (Pinned to the branch on 2026-12-29: several sessions push at once, so the newest run overall can belong to someone else and still be queued, which prints an empty line.)
  - Done when: a `ci` run is green, its `preview-pngs` artifact is attached, and the frame decoded out of its annotations is a picture of the scene.
  - Log: `tools/log.sh DONE 0.4.2a "ci green: <run url>; frame opened"`

- [ ] **0.4.2b** Make the repo match what its docs already promise about `.github/`.
  - Why: `README.md` says `.github/` holds issue templates; `docs/WORKFLOW.md` and `docs/HONESTY.md` tell agents to file a blocker or a decision "with the template"; neither template and neither label existed.
  - Do: add `.github/ISSUE_TEMPLATE/blocker.yml` and `.github/ISSUE_TEMPLATE/decision.yml` with the fields both docs ask for, and create the `blocker` and `decision` labels they use. (The `ready` job this step used to add already exists from 0.4.3a.)
  - Check: `grep -q '^name: blocker' .github/ISSUE_TEMPLATE/blocker.yml && grep -q '^name: decision' .github/ISSUE_TEMPLATE/decision.yml && echo 'templates present'` prints `templates present`. (Dependency-free on purpose: `pyyaml` is not installed in the sandbox system Python.)
  - Done when: both templates exist, both labels exist (`gh label list`), and one issue filed from a template shows the label.
  - Log: `tools/log.sh DONE 0.4.2b "issue templates and labels"`


- [ ] **0.4.3** Confirm CI is green on `main`.
  - Do: open the Actions tab and wait for the `ci` run from the push.
  - Check: MANUAL — the run shows a green tick.
  - Done when: green. If red, log `BLOCKED 0.4.3` with the error and fix it as the next step (`FIX`).
  - Log: `tools/log.sh DONE 0.4.3 "ci green"`

- [ ] **0.4.4** Publish the first preview.
  - Do: `git tag preview-0001 && git push origin preview-0001`.
  - Check: MANUAL — the Releases tab shows `Preview 0001` as a pre-release with PNGs attached.
  - Done when: the release is visible. Paste its link in the log.
  - Log: `tools/log.sh DONE 0.4.4 "preview 0001: <link>"`

### 0.5 — Gate

- [ ] **0.5** PHASE 0 GATE.
  - Do: check that 0.1.1 to 0.4.4 are all ticked.
  - Check: `grep -c "\[ \] \*\*0\.[1-4]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`. Then update `docs/STATUS.md` to Phase 1.
  - Log: `tools/log.sh DONE 0.5 "PHASE 0 GATE passed"`

---

## PHASE 1 — Pilot data (downtown DC)

Goal: real map data for one small, famous piece of the city is cleaned, counted, and drawn on a picture.

### 1.1 — Pick the pilot box

- [ ] **1.1.1** Read the region file.
  - Do: open `config/region.yaml`. Find the four `bounds_wgs84` numbers.
  - Check: `grep -c "bounds_wgs84" config/region.yaml` prints `1`.
  - Done when: you can say which number is north.
  - Log: `tools/log.sh DONE 1.1.1 "region read"`

- [ ] **1.1.2** Create the pilot box file.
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

- [ ] **1.1.3** Check that the pilot box holds its landmarks.
  - Do: create `tools/check_pilot.py` (a small script that reads `config/pilot.yaml` and checks every `must_contain` point is inside the box). Use Python's built-in `yaml` only if installed; otherwise, write the four numbers into the script directly and say so in the log.
  - Check: `python3 tools/check_pilot.py` prints `pilot box OK` and exits 0.
  - Done when: it prints `pilot box OK`.
  - Log: `tools/log.sh DONE 1.1.3 "pilot box holds landmarks"`

- [ ] **1.1.4** Phase-1 pilot size decision.
  - Do: write a `decision` note to `docs/DECISIONS.md` as D-011: "Pilot is 4 km by 2 km around the Mall (8 packs of 1 km), not one pack. Reason: the Lincoln Memorial and the Capitol are 4 km apart." Replace the D-005 line about one pack.
  - Check: `grep -q "D-011" docs/DECISIONS.md`
  - Done when: the grep finds it.
  - Log: `tools/log.sh DECISION 1.1.4 "D-011 pilot size"`

### 1.2 — Sources

- [ ] **1.2.1** Write the source list.
  - Do: create `config/sources.yaml`. Add one entry: `dc_osm`, with URL `https://download.geofabrik.de/north-america/us/district-of-columbia-latest.osm.pbf`, licence `ODbL 1.0`, and `sha256: TBD`.
  - Check: `grep -q "dc_osm" config/sources.yaml`
  - Done when: the grep finds it.
  - Log: `tools/log.sh DONE 1.2.1 "sources.yaml started"`

- [ ] **1.2.2** Download the DC map extract.
  - Do: create folder `data/raw/`. Download the URL from 1.2.1 into it with `curl -L -o data/raw/district-of-columbia-latest.osm.pbf <URL>`.
  - Check: `test -s data/raw/district-of-columbia-latest.osm.pbf`
  - Done when: the file exists. It is about 21 MB.
  - Log: `tools/log.sh DONE 1.2.2 "dc extract downloaded"`

- [ ] **1.2.3** Record the file's fingerprint.
  - Do: run `sha256sum data/raw/district-of-columbia-latest.osm.pbf`. Replace `sha256: TBD` in `config/sources.yaml` with that value.
  - Check: `grep -q "sha256: TBD" config/sources.yaml || echo recorded`
  - Done when: it prints `recorded`.
  - Log: `tools/log.sh DONE 1.2.3 "sha256 recorded"`

### 1.3 — Extract the map data

- [ ] **1.3.1** Install the map reader.
  - Do: `python3 -m pip install --user osmium` (if pip refuses, use `python3 -m venv .venv && .venv/bin/pip install osmium` and log which one you used).
  - Check: `python3 -c "import osmium; print('osmium ok')"`
  - Done when: it prints `osmium ok`.
  - Log: `tools/log.sh DONE 1.3.1 "osmium installed"`

- [ ] **1.3.2** Extract the roads inside the pilot box.
  - Do: create `tools/data/extract_pilot.py`. It reads the PBF with osmium, keeps ways with a `highway` tag whose nodes are inside `config/pilot.yaml`, and writes `data/clean/roads.geojson`. Keep the tags `highway`, `name`, `lanes`, `oneway`, `maxspeed`.
  - Check: `python3 tools/data/extract_pilot.py roads && python3 -c "import json; print(len(json.load(open('data/clean/roads.geojson'))['features']), 'roads')"`
  - Done when: it prints a number above 500.
  - Log: `tools/log.sh DONE 1.3.2 "roads: <number> features"`

- [ ] **1.3.3** Extract the buildings inside the pilot box.
  - Do: same script, mode `buildings`. Ways or relations with a `building` tag. Keep `building`, `height`, `building:levels`, `name`.
  - Check: `python3 tools/data/extract_pilot.py buildings && python3 -c "import json; print(len(json.load(open('data/clean/buildings.geojson'))['features']), 'buildings')"`
  - Done when: it prints a number above 1000.
  - Log: `tools/log.sh DONE 1.3.3 "buildings: <number> features"`

- [ ] **1.3.4** Make the data folder safe to lose.
  - Do: confirm `data/` is in `.gitignore`.
  - Check: `git check-ignore data/clean/roads.geojson`
  - Done when: the path prints.
  - Log: `tools/log.sh DONE 1.3.4 "data ignored by git"`

### 1.4 — Check and look

- [ ] **1.4.1** Write the coverage report.
  - Do: create `tools/data/coverage.py`. It counts buildings with a `height` or `building:levels` tag, and roads with a `lanes` tag, and writes `reports/coverage_pilot.md` with two percentages.
  - Check: `python3 tools/data/coverage.py && test -s reports/coverage_pilot.md`
  - Done when: the file exists and shows two percentages.
  - Log: `tools/log.sh DONE 1.4.1 "coverage report written"`

- [ ] **1.4.2** Draw the pilot map.
  - Do: create `tools/data/plot_pilot.py`. It draws roads as grey lines and buildings as filled shapes, on a plain background, and saves a PNG.
  - Check: `python3 tools/data/plot_pilot.py out/preview/pilot_map.png && test -s out/preview/pilot_map.png`
  - Done when: the file exists.
  - Log: `tools/log.sh DONE 1.4.2 "pilot map drawn"`

- [ ] **1.4.3** Look at the map and publish it.
  - Do: open `out/preview/pilot_map.png`. Check that the Mall runs roughly east–west and the river is on the south edge. Then publish a preview as in `docs/RELEASES.md`.
  - Check: MANUAL — the release exists on GitHub, or the log says `preview pending`.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 1.4.3 "pilot map released"`

### 1.5 — Gate

- [ ] **1.5** PHASE 1 GATE.
  - Do: confirm 1.1.1 to 1.4.3 are ticked. Update `docs/STATUS.md` to Phase 2.
  - Check: `grep -c "\[ \] \*\*1\.[1-4]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 1.5 "PHASE 1 GATE passed"`

---

## PHASE 2 — The pack format (DCP1)

Goal: a small, tested file format that holds one piece of the city, readable from Python and from Godot.

### 2.1 — Write the spec

- [ ] **2.1.1** Write the format document.
  - Do: create `docs/tech/DCP1.md`. Describe: the 4-byte magic `DCP1`, a version number, a JSON header (pack id, bounds, record counts, schema version, sha256 of the body), then the body. The body holds one column per field, stored in order, integers delta-coded, the whole body zlib-compressed.
  - Check: `test -s docs/tech/DCP1.md`
  - Done when: the file exists and names the magic, header, and body.
  - Log: `tools/log.sh DONE 2.1.1 "DCP1 spec written"`

- [ ] **2.1.2** Write the field list.
  - Do: in `docs/tech/DCP1.md`, add a table of the record types we store: `road` and `building`. For each field give name, type, unit, and the `src` tag meaning.
  - Check: `grep -c "| " docs/tech/DCP1.md` prints a number above 10.
  - Done when: the table exists.
  - Log: `tools/log.sh DONE 2.1.2 "field table written"`

### 2.2 — The pack grid

- [ ] **2.2.1** Make the grid of 1 km packs.
  - Do: create `tools/pack/grid.py`. It splits `config/pilot.yaml` into 1 km square cells (the pilot should give 8 cells: 4 wide, 2 tall) and writes `config/pack_grid.csv` with columns `pack_id,west,south,east,north`. Pack ids look like `P_<col>_<row>`.
  - Check: `python3 tools/pack/grid.py && wc -l < config/pack_grid.csv`
  - Done when: the number printed is `9` (8 packs plus a header).
  - Log: `tools/log.sh DONE 2.2.1 "pack grid: 8 packs"`

### 2.3 — The writer

- [ ] **2.3.1** Write the packer.
  - Do: create `tools/pack/dcp1.py` with a function `write_pack(path, pack_id, records)` that follows `docs/tech/DCP1.md` exactly. Use only the Python standard library (`struct`, `json`, `zlib`, `hashlib`).
  - Check: `python3 -c "import sys; sys.path.insert(0,'tools/pack'); import dcp1; print('dcp1 imports')"`
  - Done when: it prints `dcp1 imports`.
  - Log: `tools/log.sh DONE 2.3.1 "writer imports"`

- [ ] **2.3.2** Test the writer.
  - Do: create `tools/tests/test_dcp1_writer.py` with one test: write a pack with two fake roads, then read the first 4 bytes and check they are `DCP1`.
  - Check: `python3 -m unittest tools/tests/test_dcp1_writer.py`
  - Done when: it says `OK`.
  - Log: `tools/log.sh DONE 2.3.2 "writer test ok"`

### 2.4 — The Python reader

- [ ] **2.4.1** Write the reader.
  - Do: add `read_pack(path)` to `tools/pack/dcp1.py`. It returns the same records you wrote.
  - Check: `python3 -m unittest tools/tests/test_dcp1_writer.py`
  - Done when: `OK`.
  - Log: `tools/log.sh DONE 2.4.1 "reader added"`

- [ ] **2.4.2** Round-trip test.
  - Do: create `tools/tests/test_dcp1_roundtrip.py`. Write a pack, read it back, and check every value is equal. Also check that writing the same pack twice gives identical bytes.
  - Check: `python3 -m unittest tools/tests/test_dcp1_roundtrip.py`
  - Done when: `OK`.
  - Log: `tools/log.sh DONE 2.4.2 "round trip ok, deterministic"`

### 2.5 — The Godot reader

- [ ] **2.5.1** Write the Godot reader.
  - Do: create `game/world/streaming/dcp1_reader.gd`. It has one static function `read_pack(path: String) -> Dictionary` that does the same job as the Python reader.
  - Check: MANUAL — the file exists and has no syntax errors when opened in Godot (the editor shows no red text).
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 2.5.1 "gdscript reader written"`

- [ ] **2.5.2** Make a Godot test scene.
  - Do: create `game/scenes/tests/ReaderTest.tscn` with a script that reads one pack from `out/packs/test/` and prints `PASS` if the record count is right.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/ReaderTest.tscn out/preview/reader.png 5` shows `PASS` in the output.
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 2.5.2 "godot reader PASS"`

### 2.6 — Parity

- [ ] **2.6.1** Compare the two readers.
  - Do: write one test pack with Python. Read it with Python and with the Godot test scene. Compare record counts and the sha256 of the body.
  - Check: `tools/parity.sh` prints `PARITY OK`. (Write this script in this step.)
  - Done when: it prints `PARITY OK`.
  - Log: `tools/log.sh DONE 2.6.1 "python and godot agree"`

### 2.7 — Gate

- [ ] **2.7** PHASE 2 GATE.
  - Do: confirm 2.1.1 to 2.6.1 are ticked. Update `docs/STATUS.md` to Phase 3.
  - Check: `grep -c "\[ \] \*\*2\.[1-6]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 2.7 "PHASE 2 GATE passed"`

---

## PHASE 3 — The offline compiler

Goal: one command turns the cleaned map data into finished packs, the same way every time.

### 3.1 — Fusion rules

- [ ] **3.1.1** Write the priority file.
  - Do: create `config/fusion.yaml`. For each field (height, levels, lanes, name, road class), list the sources in order of trust, and the procedural fallback to use when none has it.
  - Check: `test -s config/fusion.yaml`
  - Done when: the file exists.
  - Log: `tools/log.sh DONE 3.1.1 "fusion rules written"`

- [ ] **3.1.2** Check the priority file.
  - Do: create `tools/fuse/check_rules.py` that loads `config/fusion.yaml` and fails if any field has no fallback.
  - Check: `python3 tools/fuse/check_rules.py` prints `rules OK`.
  - Done when: `rules OK`.
  - Log: `tools/log.sh DONE 3.1.2 "rules checked"`

### 3.2 — Fuse the records

- [ ] **3.2.1** Build records from the cleaned data.
  - Do: create `tools/fuse/run.py`. It reads `data/clean/roads.geojson` and `buildings.geojson`, applies `config/fusion.yaml`, and writes one record per feature with a `src` tag on every field.
  - Check: `python3 tools/fuse/run.py --pilot && ls data/fused/`
  - Done when: `data/fused/` has `roads.json` and `buildings.json`.
  - Log: `tools/log.sh DONE 3.2.1 "records fused"`

- [ ] **3.2.2** Test the fusion.
  - Do: create `tools/tests/test_fuse.py` with one test: a building with no height gets a height from the fallback and `src` = `PROC`.
  - Check: `python3 -m unittest tools/tests/test_fuse.py`
  - Done when: `OK`.
  - Log: `tools/log.sh DONE 3.2.2 "fusion test ok"`

### 3.3 — Fill the gaps

- [ ] **3.3.1** Procedural heights.
  - Do: in `tools/fuse/run.py`, give buildings without a height a height from `levels × 3.2 m`, or a seeded random value (seed from the pack id) if there are no levels.
  - Check: `python3 tools/fuse/run.py --pilot --twice` prints `identical`.
  - Done when: it prints `identical`. (Two runs gave the same output.)
  - Log: `tools/log.sh DONE 3.3.1 "procedural heights, deterministic"`

### 3.4 — Compile the packs

- [ ] **3.4.1** Compile the pilot packs.
  - Do: create `tools/pack/compile.py`. It writes one DCP1 file per row in `config/pack_grid.csv` into `out/packs/pilot/`.
  - Check: `python3 tools/pack/compile.py --pilot && python3 tools/pack/verify.py out/packs/pilot`
  - Done when: `verify.py` prints `8 packs OK`.
  - Log: `tools/log.sh DONE 3.4.1 "8 pilot packs compiled"`

- [ ] **3.4.2** Make the compiler skip unchanged packs.
  - Do: store a sha256 of each pack's inputs in `out/packs/pilot/manifest.json`. On the next run, skip packs whose inputs did not change.
  - Check: `python3 tools/pack/compile.py --pilot` run a second time prints `0 rebuilt`.
  - Done when: it prints `0 rebuilt`.
  - Log: `tools/log.sh DONE 3.4.2 "incremental compile"`

### 3.5 — Look at the packs

- [ ] **3.5.1** Draw the packs.
  - Do: create `tools/pack/preview.py`. It draws each pack's buildings and roads, coloured by `src` tag, and saves a PNG.
  - Check: `python3 tools/pack/preview.py out/preview/pilot_packs.png && test -s out/preview/pilot_packs.png`
  - Done when: the file exists.
  - Log: `tools/log.sh DONE 3.5.1 "pack picture drawn"`

- [ ] **3.5.2** Look and publish.
  - Do: open the picture. Check that every pack has something in it. Publish a preview.
  - Check: MANUAL — the release exists, or the log says `preview pending`.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 3.5.2 "pack preview released"`

### 3.6 — Gate

- [ ] **3.6** PHASE 3 GATE.
  - Do: confirm 3.1.1 to 3.5.2 are ticked. Update `docs/STATUS.md` to Phase 4.
  - Check: `grep -c "\[ \] \*\*3\.[1-5]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 3.6 "PHASE 3 GATE passed"`

---

## PHASE 4 — Streaming and the first real city

Goal: the game loads the pilot packs around the camera, builds the roads and buildings, and keeps the frame rate steady while moving.

### 4.1 — Find packs

- [ ] **4.1.1** Pack index.
  - Do: create `game/world/streaming/pack_index.gd`. It reads `out/packs/pilot/manifest.json` and can return the pack ids near a point.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/PackIndexTest.tscn out/preview/pack_index.png 5` shows `PASS`.
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 4.1.1 "pack index PASS"`

### 4.2 — Load and unload

- [ ] **4.2.1** Keep-near streaming.
  - Do: create `game/world/streaming/keep_near.gd`. Load a pack when the camera is within 420 m. Unload it only when the camera is beyond 520 m. (The gap stops packs flickering on and off at the edge.)
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/KeepNearTest.tscn out/preview/keep_near.png 5` shows `PASS` for a scripted walk.
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 4.2.1 "keep-near PASS"`

### 4.3 — Floating origin

- [ ] **4.3.1** Shift the world origin.
  - Do: when the camera is more than 1000 m from the origin, move the origin to the camera and move everything else by the same amount.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/OriginTest.tscn out/preview/origin.png 5` shows `PASS` (position error under 1 mm).
  - Done when: `PASS` appears.
  - Log: `tools/log.sh DONE 4.3.1 "floating origin PASS"`

### 4.4 — Build the geometry

- [ ] **4.4.1** Road ribbons.
  - Do: create `game/world/roads/road_mesh.gd`. Turn each road from the pack into a flat strip of grey mesh, built on a background thread (`WorkerThreadPool`), added to the scene on the main thread.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/roads.png 60` runs without errors.
  - Done when: `out/preview/roads.png` shows grey road lines.
  - Log: `tools/log.sh DONE 4.4.1 "roads built"`

- [ ] **4.4.2** Buildings from the packs.
  - Do: create `game/world/buildings/building_mesh.gd`. Extrude each building footprint to its height. Flat colour per building for now.
  - Check: `GODOT=tools/bin/godot tools/shot.sh game/scenes/PilotStreamed.tscn out/preview/buildings.png 60` runs without errors.
  - Done when: `out/preview/buildings.png` shows buildings on roads.
  - Log: `tools/log.sh DONE 4.4.2 "buildings built"`

### 4.5 — Steady frames

- [ ] **4.5.1** Frame check.
  - Do: write the frame time during a 300-frame run to `reports/frames_sandbox.txt`. (The bench is done properly in Phase 14. This is a rough check only.)
  - Check: `test -s reports/frames_sandbox.txt`
  - Done when: the file exists and its worst frame is under 50 ms on the sandbox.
  - Log: `tools/log.sh DONE 4.5.1 "rough frame check written"`

### 4.6 — Preview and gate

- [ ] **4.6.1** Publish the streamed city.
  - Do: add `game/scenes/PilotStreamed.tscn` and the `buildings.png` and `roads.png` captures to `tools/preview_scenes.txt`. Run the preview workflow (tag `preview-NNNN`).
  - Check: MANUAL — the release exists with the PNGs attached.
  - Done when: confirmed.
  - Log: `tools/log.sh DONE 4.6.1 "streamed city released: <link>"`

- [ ] **4.6** PHASE 4 GATE.
  - Do: confirm 4.1.1 to 4.6.1 are ticked. Update `docs/STATUS.md` to Phase 5 (Terrain and water, to be written when we get there).
  - Check: `grep -c "\[ \] \*\*4\.[1-6]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 4.6 "PHASE 4 GATE passed"`

---

## PHASES 5–17 (not yet broken down)

These are written when the phase before them passes its gate. This avoids plans that go stale. The planned order is:

- 5 Terrain and water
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
