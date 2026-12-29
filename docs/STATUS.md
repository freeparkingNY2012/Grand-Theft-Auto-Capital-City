# Status

- Phase: 0 — Foundation
- Last done step: 0.4.2a (`.github/workflows/ci.yml` + `preview-release.yml`; `ci` green, `preview-pngs` artifact attached, frame read back and looked at)
- Next step: 0.4.3 (confirm CI is green on `main`). Then 0.4.4, then the 0.5 gate. Phase 1 may not start before 0.5.
- Blockers:
  - 0.3.3: `tools/ready.sh` [1/5] requires branch `main`; Arena sessions are pinned to `arena/*` (issues #1, #12).
  - 0.4.3, 0.4.4, 0.4.2b (second half), 0.5: all need a commit on `main` — a green `ci` run there, `ready.sh` running there, and a `preview-NNNN` tag (`docs/RELEASES.md`: tags only on `main`). Owner merges PR #14.
  - Render checks cannot run in the sandbox itself (issue #3). They run in CI; `docs/RENDER_CHECK.md` is how a session reads a frame back.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City
- Latest preview release: none yet (waiting on 0.4.4)
