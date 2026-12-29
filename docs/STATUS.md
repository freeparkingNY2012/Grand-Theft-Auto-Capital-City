# Status

- Phase: 0 — Foundation
- Last done step: 0.4.2a (`.github/workflows/ci.yml` + `preview-release.yml`; `ci` green, `preview-pngs` artifact attached)
- Next step: 0.4.3 (confirm CI is green on `main`) — needs this branch merged, then 0.4.4, then the 0.5 gate. Phase 1 may not start before 0.5.
- Blockers:
  - 0.3.3: `tools/ready.sh` [1/5] requires branch `main`; Arena sessions are pinned to `arena/*` (issue #1).
  - 0.4.3, 0.4.4: both need a commit on `main` (a green run there, and a `preview-NNNN` tag, which `docs/RELEASES.md` allows only on `main`). Owner merges the PR (issue #3).
  - Render checks cannot run in the sandbox itself (no Godot binary to download, no X server: issue #3). They now run in CI; read a frame back with `docs/RENDER_CHECK.md`.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City
- Latest preview release: none yet (waiting on 0.4.4)
