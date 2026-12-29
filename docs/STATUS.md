# Status

- Phase: 4 — Streaming and the first real city. Phase 0, 1, 2 and 3 gates ticked (0.5, 1.5, 2.7, 3.6).
- Last done step: 3.6 (PHASE 3 GATE: `grep -c "\[ \] \*\*3\.[1-5]"` printed 0), 3.5.2 (per-cell counts from run 22: no empty cells), 1.5 (PHASE 1 GATE — `grep -c "\[ \] \*\*1\.[1-4]" backlog/BACKLOG.md` printed 0 this session), 1.2.2 (extract recorded from data-pilot run 52600902620 / `data-report-15`), 2.7 (DCP1 gate, merged from PR #21 and re-checked here).
- Next step: 4.1.1 (pack index) — the scene exists; it needs a PASS on a runner before it is ticked. Then 4.2.1, 4.3.1, 4.4.x.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-15 (pilot map + extent table)

## Blockers (exact, this session)

1. **Local render impossible.** `tools/get_godot.sh` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443`; no `tools/bin/godot`; no display; no `/dev/dri`. `tools/ready.sh` [4/5] prints "skipped". Every Godot check runs on a runner (D-012, D-017) and is read through check-run annotations. Issues #3, #11.
2. **CI logs, artifacts and release assets unreadable.** `productionresultssa*.blob.core.windows.net`, `release-assets.githubusercontent.com` and the artifact host return 000/EOF. Results are read via `api.github.com`: release bodies, PR comments, check-run text.
3. **Data host unreachable.** `download.geofabrik.de` returns 000 here; 1.2.2 is closed by D-021 on the runner's measurement, not by a local file. Any step that needs the real records in the sandbox (as opposed to a runner run) stays open.

## Pending, needs the platform

Nothing that the owner must do on GitHub: this session owns merges. Two platform-level requests remain, recorded here so they are not lost:

- **Allow-list** `download.geofabrik.de`, `release-assets.githubusercontent.com`, the Actions artifact host and `productionresultssa*.blob.core.windows.net` for the sandbox. With those, a session could download data, open a render and read a log directly, and D-012/D-017 would become unnecessary.
- **A GPU or a display** on the machine that runs `tools/ready.sh`, so Forward+ look decisions (D-010, phase 9) can be judged instead of only smoke-tested.

## Not done, and why

- The pilot map's dark wedges are *diagnosed*, not yet fixed: `tools/data/largest.py` (run 15) shows no single feature large enough to make them (largest building 322.9 m, largest road 912.7 m in a 4.68 km box), so they are layered small features, most likely dense motorway/ramp ways drawn in the road colour over the building fills. See the NOTE in `docs/LOG.md`.
- Phase 4 scenes exist (`game/scenes/tests/*.tscn`, `keep_near.gd`, `floating_origin.gd`, `pack_index.gd`) but steps 4.1.1, 4.2.1, 4.3.1 are unticked until their scenes print PASS on a runner.
