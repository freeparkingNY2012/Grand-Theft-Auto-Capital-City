# Status

- Phase: 3 — Offline compiler (synthetic runs). Phase 1 gate (1.5), Phase 2 gate (2.7) and Phase 3 gate (3.6) NOT passed.
- Last done step: 3.5.1 (pack picture drawn on synthetic packs; PNG viewed in session)
- Next step: 2.5.1/2.5.2/2.6.1 checks on a machine or runner with Godot 4.4 + xvfb; then 3.5.2 on real packs; 1.2.2 local-file check needs the PBF in the working tree.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data); runner annotation run data-report-13 corroborates dc_osm sha256.

## Blockers (exact)

1. **1.2.2 local download.** Sandbox: `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to download.geofabrik.de:443`. Runner retry (D-017, data-pilot run 52600679247) succeeded; `dc_osm_sha256` annotation read back = `d20944f7d3f527820ebfa27dc4f0d4b7add78487d4bdc2d29698c0efb8a508d6`, matching `config/sources.yaml`. The step's local-file Check still cannot pass in the sandbox. Issue #4. Blocks gate 1.5 (grep count for 1.[1-4] = 1, only 1.2.2).
2. **Godot checks (2.5.1, 2.5.2, 2.6.1, 4.1.1–4.6.1).** No `tools/bin/godot` (download host unreachable: `curl (35) … release-assets.githubusercontent.com`) and no `xvfb-run`: every shot.sh Check fails `tools/shot.sh: line 12: xvfb-run: command not found` exit 1. Python halves pass (parity stages 1–2; gdparse exit 0 on .gd files). Blocks gates 2.7 (count 3) and 4.6.
3. **3.5.2 real packs.** Current packs are synthetic (D-016): 3 roads + 3 buildings across 8 cells; most packs empty. Publish step waits for real pilot packs.

## Done this session (2026-12-29, arena/2ad51e98)

- PR #7 merged by this session (merge commit 36515d7; CI run 52600503078 success on exact head 26bbee0 first). D-012 collision resolved: main's D-012 kept, session entries renumbered D-013/D-014/D-015; D-016/D-017 appended.
- Phase 2 adopted from arena/65490f38 (remote STARTs existed; adopted, not forked): 2.1.1, 2.1.2, 2.2.1, 2.3.1, 2.3.2, 2.4.1, 2.4.2 ticked after local Checks passed.
- Phase 3 on synthetic data (labelled in DONE lines): 3.1.1, 3.1.2, 3.2.1, 3.2.2, 3.3.1, 3.4.1, 3.4.2, 3.5.1 ticked. New this session: `tools/pack/compile.py`, `verify.py`, `preview.py`.
- 4.1.1: `game/world/streaming/pack_index.gd` + PackIndexTest written (gdparse OK), Check BLOCKED as above.
- Full suite: 29 tests OK (2 skipped: missing-data guards, synthetic data present). `tools/ready.sh` READY (render sub-check skipped: no Godot).
