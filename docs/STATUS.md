# Status

- Phase: 1 — Pilot data (gate 1.5 NOT passed; 1.2.2 blocked). Phase 2/3 pipeline work below was done ahead of the gate on synthetic data per owner instruction (D-016), labelled synthetic wherever data was used.
- Last done step: 3.5.1 (pack preview drawn from synthetic packs; PNG viewed this session: 4x2 cell grid, road line + 3 buildings per cell coloured by src, 4 records per pack)
- Next step: merge `origin/main` (36515d7 or later) into `arena/0272ff8c-grand-theft-auto-capital-city` using the renumber map in Blockers, rerun `tools/ready.sh`, push, then merge PR #5 only if CI is green on the exact head commit; retry 1.2.2 at most once next session and log the exact result.
- Blockers: (1) PR #5 OPEN CONFLICTING vs main 36515d7, no checks reported on head d1c3fa2 — left open, merge conditions unmet. (2) Decision renumber on merge: keep main D-012 runner / D-013 arena branches / D-014 workflows / D-015 pending-merge; map this branch D-012->D-013, D-013->D-014, D-014->D-015, D-017->D-012; keep D-016 synthetic (next free on main). (3) 1.2.2 Geofabrik curl (35) SSL error, issue #4 — blocks gate 1.5. (4) Godot evidence: 2.5.1/2.5.2/2.6.1/4.1.1/4.2.1/4.3.1 GDScript + test scenes written but NOT executed in sandbox (xvfb-run/Godot missing); configured CI runs the ready/Main render check, not these test scenes, so PASS evidence still needs a CI Godot run of the exact head — steps stay unticked. (5) Gates 2.7/3.6/4.6 and steps 3.5.2/4.4.1/4.4.2/4.5.1/4.6.1 BLOCKED as logged in docs/LOG.md.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render, canonical); latest data report seen via `gh release list` this session: data-report-12

## Done this session on this branch (all checks run this session)

- 0.3.3 DONE (ready READY, render check skipped, not verified); gate 0.5 already ticked on canonical main (grep prints 0); D-014/D-016/D-017 recorded per owner instruction.
- Phase 1 tools adopted from canonical main as real implementations (not stubs); added tests for coverage.py (2 OK) and plot_pilot.py (1 OK); extract test SKIPPED (no pyosmium in sandbox).
- 2.2.1 pack grid (wc-l = 9), DCP1 spec/field list, Python writer+reader round-trip (all OK) — synthetic records D-016.
- 3.1.1/3.1.2 fusion rules OK; 3.2.1/3.2.2/3.3.1 fuse + procedural heights on synthetic data; 3.4.1 compile+verify "8 packs OK" and 3.4.2 "0 rebuilt" on synthetic SYNTHETIC-TEST packs; 3.5.1 preview PNG drawn and viewed.
- 4.1.1 pack index, 4.2.1 keep-near (420/520), 4.3.1 floating origin: GDScript + test scenes written for CI, BLOCKED unticked (no Godot evidence here).
