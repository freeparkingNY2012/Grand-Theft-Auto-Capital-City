# What the Arena sandbox can and cannot do

Written 2026-12-29 from probes run in that session, because three separate issues
(#1, #3, #4) were opened after agents re-discovered the same limits one by one.
Read this before planning a step that needs the network, a display or a GPU.

## Reachable

| Host | What it gives you |
|---|---|
| `github.com`, `codeload.github.com`, `api.github.com` | git over HTTPS, the REST API, `gh`, repository tarballs, tags, releases, issues, comments |
| `pypi.org`, `files.pythonhosted.org` | `pip install` (with `--break-system-packages`, see below) |
| `registry.npmjs.org` | npm packages |

## Not reachable (HTTP 000 or an SSL error on connect)

- `download.geofabrik.de` (the DC extract, step 1.2.2)
- `release-assets.githubusercontent.com` and `objects.githubusercontent.com`
  — every **release asset** and GitHub release download
- `productionresultssa*.blob.core.windows.net` — every **Actions job log**
- the Actions **artifact** download host
- `raw.githubusercontent.com`, `overpass-api.de`, `www.openstreetmap.org`,
  `deb.debian.org` (no `apt-get install`)

Consequences: no OSM data, no viewing a PNG attached to a release, no reading a
job log, and no `xvfb-run` (so no local render: `tools/bin/godot` cannot even be
downloaded, because the Godot release asset lives on a blocked host).

## How work still gets done

- **Renders and data happen on a GitHub runner.** `.github/workflows/ci.yml`
  installs xvfb and Godot and runs `tools/ready.sh` (that run renders the main
  scene). `.github/workflows/data-pilot.yml` downloads the extract and runs the
  phase-1 pipeline.
- **Text comes back through `api.github.com`.** A release body and a pull-request
  comment are text, so they are readable from the sandbox:
  - `tools/data/make_report.py` writes the release body: counts, the extract's
    sha256, and the last lines of any step that failed.
  - The `data-pilot` workflow also posts the run's log tails as a PR comment, and
    posts `pilot_map.png` at 900 px as **base64 in chunks**. Join the parts,
    `base64 -d`, and open the PNG — that is how a sandbox agent can actually look
    at a render it cannot download.
- **Verification is stated by where it ran.** A Check that was run on a runner is
  not the same thing as a Check run locally; say which one it was in the log line.

## Python in the sandbox

- `python3` is 3.11 and externally managed (PEP 668): `pip install --user` is
  refused. Use `python3 -m pip install --user --break-system-packages <pkg>`, or a
  `.venv` (git-ignored) for tools only a script needs.
- No PyYAML in the system interpreter. `tools/check_pilot.py` therefore carries a
  small fallback parser and prints which parser it used. Keep new config readers
  either dependency-free or defensive the same way.
- No Pillow. `tools/data/raster.py` writes PNGs with `zlib` + `struct`, so plotting
  needs no install.

## Rules that came out of these limits

- One branch per session (`arena/<id>`), so work returns to `main` by merging a
  pull request. `tools/ready.sh` [1/5] accepts `main`, `arena/*` and a detached CI
  checkout; everything else still fails the gate.
- `data/` stays out of git (`.gitignore` uses `/data/` — an unanchored `data/`
  also swallowed `tools/data/`, which broke every data run until it was fixed).
- Decisions taken because of the sandbox are written down in `docs/DECISIONS.md`
  (D-012 is the runner-and-text channel).

## Update 2026-12-29 21:45 UTC (session `arena/590bb173`)

- **A render can now be read back with one command.** `tools/data/get_png.py`
  joins the base64 chunks `tools/data/post_png.py` posts into a pull request,
  writes the PNG, and prints its bytes, pixels and sha256:

  ```
  python3 tools/data/get_png.py --pr <n> --list
  python3 tools/data/get_png.py --pr <n> --name "water.png (streamed city)" --out /tmp/water.png
  ```

  A picture posted again by a later run uses the newest part, so the file on
  disk is the latest render. `ci.yml` posts `roads.png`, `buildings.png` when it
  exists, and `water.png`. Read this way in this session: PR #5's `roads.png`
  (83978 B, 1280x720) and PR #99's `water.png` (107241 B, 1280x720), both opened
  in the file viewer and described in `docs/STATUS.md` and `docs/LOG.md`. This
  is the answer to "I cannot verify rendering" for anything a workflow captures.
- **CI stopped starting any job at about 21:37 UTC.** Every run fails in ~5 s on
  every branch and on `main`, with the check-run annotation "The job was not
  started because recent account payments have failed or your spending limit
  needs to be increased". Recorded as issue #121, logged `BLOCKED`, and repeated
  under "pending, needs the platform" in `docs/STATUS.md`. While it lasts: no
  runner Check can be run, so no step that needs one can be ticked, and no pull
  request can merge (never merge over a failing check). Sandbox Checks still run
  — the sweep in `docs/LOG.md` at 21:42 UTC shows every plain-command Check in
  the backlog passing here.
- **What still works in the sandbox while CI is down:** `python3 -m unittest
  discover -s tools/tests` (115 tests, 4 skipped), `tools/ready.sh` (render
  sub-check skipped), `tools/fuse/check_rules.py`, `tools/data/check_source.py`,
  the phase gate greps, and every Python tool that does not need `data/`.
