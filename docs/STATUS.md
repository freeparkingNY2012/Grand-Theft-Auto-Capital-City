# Status

- Phase: 2 — The pack format (DCP1). Phase 1 gate (1.5) passed this session.
- Last done step: 1.5 PHASE 1 GATE (gate grep printed 0 this session; 1.2.2 ticked via data-pilot runner run 52601137375, release data-report-17)
- Next step: 2.1.1–2.7 verification/integration — Phase 2 is already implemented on branch `arena/65490f38…` (PR #21, not yet on main); re-run its Python checks here, then take the next free step (3.4.1) — see `backlog/BACKLOG.md`
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main, green on `ready`)
- Blockers: sandbox renders unverified (no Godot/display; renders in CI per D-013/D-022, issues #3/#11); the extract file itself is runner-only (`data/` git-ignored, issue #4) so steps needing real pilot files locally use the runner or synthetic packs (D-016)
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render, pre-existing); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-17 (pilot map data, runner run 52601137375 this session)

## Blockers (exact, as of this session)

1. **Sandbox download/render hosts unreachable.** `download.geofabrik.de` and `release-assets.githubusercontent.com` fail SSL/EOF from the sandbox (issues #4, #3, #11). Workarounds in use: data-pilot runner for the extract (D-012), CI for renders (D-013/D-022).
2. **Phase 2/3 work lives on PR #21** (`arena/65490f38…`), not yet on main. Its ticks must be re-verified here before they are relied on; its CI state is checked per exact head commit before any merge.

## pending, needs the platform

- Nothing for merges: this session merges its own PR (#9) itself when CI is green on the exact head commit, per instructions.
- Sandbox network allowlist still excludes `download.geofabrik.de`, `release-assets.githubusercontent.com` and artifact/log hosts; runner/CI routes above are the workaround, no platform change is being waited on.

## Not done, and why

- Real pilot packs/geojson are not in this sandbox (runner-only, `data/` git-ignored); Phase 3/4 steps that need them use synthetic packs labelled “synthetic” (D-016) or stay unticked.
- Session stubs for `tools/data/*.py` were dropped on merging main (D-020): main’s real implementations and tests are kept.
