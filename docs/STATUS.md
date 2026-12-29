# Status

- Phase: 3 — The offline compiler (synthetic runs, D-016). Phase 0, 1 and 2 gates are ticked (0.5, 1.5, 2.7). Phase 3 gate (3.6) is open on 3.5.2; Phase 4 steps 4.1.1–4.3.1 proceed on synthetic packs per D-016/D-025.
- Last done step: 4.3.1 (floating origin PASS), with 4.2.1 and 4.1.1, all on ci run 52602214550 at commit 1df6bb0 (synthetic packs, D-016); before that, Phase 2 (2.1.1–2.7) and Phase 3 steps 3.1.1–3.5.1 adopted from PR #25 and re-checked here (see docs/LOG.md)
- Next step: 4.4.1 (road ribbons in a PilotStreamed scene, built on a background thread); 3.5.2 stays open until packs compiled from the real extract are published
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Blockers: see below. Nothing blocks the synthetic Phase 2–4 work; real-pack steps wait on a runner-compiled pilot pack set (3.5.2).
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-15 (pilot map + extent table)

## Blockers (exact, this session)

1. **Local render impossible.** No `tools/bin/godot` (the download host returns `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL`), no `xvfb-run`, no display. `tools/ready.sh` [4/5] prints "skipped" here. Every Godot check runs on a runner (D-017, D-025) and is read through check-run annotations. Issues #3, #11.
2. **Streaming-test CI failures, fixed.** PR #25's CI run 52601464237 failed PackIndexTest (grid centre in a ~26 m bounds gap; centre measured 89 mm outside the nearest pack). Fixed in `tools/pack/compile.py` (four-corner bounding box) and verified on ci run 52602214550 at commit 1df6bb0: PackIndexTest, KeepNearTest and OriginTest all PASS there (OriginTest needed its own placement/bound fixes, same run history in docs/LOG.md). Unverified locally: this sandbox cannot run Godot.
3. **Real pilot packs not yet compiled anywhere (3.5.2).** `.github/workflows/data-pilot.yml` extracts, counts and plots the real DC data on a runner, but does not run fuse/compile on it; the packs compiled here are the labelled synthetic fixture (3 roads, 3 buildings, 4 of 8 cells empty). "Every pack has something" cannot be confirmed for real packs yet, so 3.5.2 and gate 3.6 stay unticked.
4. **CI logs, artifacts and release assets unreadable from the sandbox.** Results are read via `api.github.com`: release bodies, check-run annotations, run conclusions.

## Pending, needs the platform

Nothing that the owner must do on GitHub: this session owns merges. Two platform-level requests remain, recorded here so they are not lost:

- **Allow-list** `download.geofabrik.de`, `release-assets.githubusercontent.com`, the Actions artifact host and the results-receiver host for the sandbox. With those, a session could download data, open a render and read a log directly, and D-012/D-017 would become unnecessary.
- **A GPU or a display** on the machine that runs `tools/ready.sh`, so Forward+ look decisions (D-010, phase 9) can be judged instead of only smoke-tested.

## Not done, and why

- The pilot map's dark wedges are *diagnosed*, not yet fixed: `tools/data/largest.py` (run 15) shows no single feature large enough to make them (largest building 322.9 m, largest road 912.7 m in a 4.68 km box), so they are layered small features, most likely dense motorway/ramp ways drawn in the road colour over the building fills. See the NOTE in `docs/LOG.md`.
- Step 3.5.2 (look and publish) is unticked: the picture was looked at here (4 of 8 synthetic cells empty), and a preview is pending the merge to `main`; real packs are not compiled anywhere yet (blocker 3).
- PRs #21 and #23 duplicate PR #25's Phase 2–4 code; they are closed once this branch's PR merges (D-027), with their commits reachable from this branch's history.
