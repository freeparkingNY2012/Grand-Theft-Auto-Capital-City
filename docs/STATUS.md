# Status

- Phase: 2 — The pack format (DCP1). Phase 1 gate (1.5) passed on `main` (gate grep prints 0).
- Last done step: 2.4.2 (round trip + determinism, Python only; `python3 -m unittest tools/tests/test_dcp1_roundtrip.py` → OK, this session).
- Next step: 2.5.1 (Godot reader) — written, not run; MANUAL check cannot be done here. See blockers.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render, exists); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-20 (pilot data report, run 52601416915, exists)

## Blockers (exact)

1. **Godot is not in this sandbox.** `tools/get_godot.sh` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443`. Blocks 2.5.1 (MANUAL editor check), 2.5.2 (`tools/shot.sh` render), 2.6.1 (`tools/parity.sh` prints `PARITY FAIL`, exit 1), and so 2.7 (Phase 2 gate). Renders happen in CI (D-017). Issues #3, #11.
2. **Phase 2 gate 2.7** cannot pass until 2.5.2 and 2.6.1 are ticked (D-029).
3. **Phases 3–4 (partly)**: steps that need the real cleaned pilot data (3.2.1 and later) need the runner's output. Steps that can run on synthetic packs (D-016, `tools/make_test_pack.py`) are done with the label "synthetic".

## Written this session, not ticked

- `game/world/streaming/dcp1_reader.gd` (2.5.1), `game/scripts/tests/reader_test.gd` and `game/scenes/tests/ReaderTest.tscn` (2.5.2), `tools/parity.sh` (2.6.1). None has been opened in Godot.

## Decisions taken this session (see docs/DECISIONS.md)

- D-025: the pilot pack grid is 4 × 2 cells, placed to cover the landmarks; ~0.17 km west and ~0.58 km east of the pilot box have no pack.
- D-026: step 1.2.2 evidence is run 52601416915 (commit 3364bc5), with the byte count.
- D-027: `tools/ready.sh` prints plain `READY`; accepted.
- D-028: the session instruction's D-013/D-014 already exist on main as D-017/D-014 and D-015.
- D-029: Godot steps written, not run, not ticked.

## Not done, and why

- Unit tests for `tools/data/coverage.py` and `tools/data/plot_pilot.py`: already on main (`tools/tests/test_data_scripts.py`, `test_coverage_synthetic`, `test_plot_synthetic_png`); not duplicated.
- `docs/tech/DCP1.md` is the spec; the Python code follows it. A mismatch between them is a bug in the code.
