# Draft: Phase 17 — Releases and builds

> Drafted by Planner-E. Ledger adopts this into `backlog/BACKLOG.md` when Phase 16 passes its gate.

## PHASE 17 — Releases and builds

Goal: produce reproducible, runnable desktop builds (Linux x86_64 and Windows x86_64) via Godot export templates, package them with checksums, and publish the first non-prerelease milestone release on GitHub.

### 17.1 — Export presets and CI build

- [ ] **17.1.1** Add `game/export_presets.cfg` for Linux and Windows desktop exports.
  - Do: configure headless-compatible export presets (`Linux/X11` and `Windows Desktop`) with `user://saves/` writable and pack data paths resolved relative to the executable.
  - Check: `grep -c "^\[preset\." game/export_presets.cfg` prints `2`.
  - Done when: `2` presets are defined and validated by `godot --headless --export-debug` or `--export-release`.
  - Log: `tools/log.sh DONE 17.1.1 "export presets configured"`

- [ ] **17.1.2** Automated build and smoke-test workflow.
  - Do: add `.github/workflows/release-build.yml` triggered on `v*` tags (and `workflow_dispatch`) that exports Linux and Windows zips, generates `SHA256SUMS.txt`, and runs a headless smoke check on the Linux binary (`--quit-after 5`).
  - Check: `python3 tools/tests/test_release_workflow.py` prints `PASS: RELEASE WORKFLOW`.
  - Done when: `PASS: RELEASE WORKFLOW` prints (workflow syntax and smoke-test check pass).
  - Log: `tools/log.sh DONE 17.1.2 "release-build workflow added"`

### 17.2 — Milestone release

- [ ] **17.2.1** Tag and publish `v0.1.0` milestone release.
  - Do: tag `v0.1.0` on `main`, let `release-build.yml` attach the Linux/Windows archives and `SHA256SUMS.txt`, and verify the release is marked as a full release (not pre-release) per `docs/RELEASES.md`.
  - Check: `test "$(gh release view v0.1.0 --json isPrerelease --jq .isPrerelease)" = "false" && echo PASS: RELEASE v0.1.0 isPrerelease=false` prints `PASS: RELEASE v0.1.0 isPrerelease=false` (both platform archives and `SHA256SUMS.txt` attached).
  - Done when: `PASS: RELEASE v0.1.0 isPrerelease=false` prints.
  - Log: `tools/log.sh DONE 17.2.1 "v0.1.0 released: <link>"`

### 17.3 — Gate

- [ ] **17.3** PHASE 17 GATE (Project v0.1.0 complete).
  - Do: confirm 17.1.1 to 17.2.1 are ticked. Update `docs/STATUS.md` to `v0.1.0 released`.
  - Check: `grep -c "\[ \] \*\*17\.[1-2]" backlog/BACKLOG.md` prints `0`.
  - Done when: it prints `0`.
  - Log: `tools/log.sh DONE 17.3 "PHASE 17 GATE passed"`
