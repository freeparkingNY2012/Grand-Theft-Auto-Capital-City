# Status

- Phase: 0 — Foundation
- Last done step: 0.4.2a (`.github/workflows/ci.yml`: python tool tests, a frame that must be real, a degenerate frame fails the build, and each frame published in check annotations so a session with no GPU can look at it). 0.4.3a (the two workflow files) and 0.3.1–0.3.3 are done on `main`.
- Next step: 0.4.3 (confirm CI is green on `main`) — claimed 2026-12-29 19:23 UTC by another session, no `DONE` yet, so not this session's to take. Then 0.4.4, then the 0.5 gate. Phase 1 may not start before 0.5.
- Blockers:
  - 0.4.4: needs a `preview-NNNN` tag, and `docs/RELEASES.md` allows tags on `main` only. Owner merges PR #14, then tags `preview-0001`.
  - 0.4.2b: templates and labels are in; waiting on a merge to be visible as repo config.
  - Render checks cannot run in the sandbox itself (no Godot download, no X server: issue #3). They run in CI; `docs/RENDER_CHECK.md` is how a session reads a frame back.
  - Open owner issues: #1 and #12 (`ready.sh` branch gate — partly fixed on `main` on 2026-12-29 by another session: it now accepts `main`, `arena/*` and a detached CI checkout), #3 and #11 (no Godot in the sandbox), #4 (data sources unreachable), #6 (arena sessions cannot push `main`).
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City
- Latest preview release: none yet (waiting on 0.4.4)
