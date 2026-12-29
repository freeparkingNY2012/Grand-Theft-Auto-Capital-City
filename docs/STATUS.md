# Status

- Phase: 1 closed on `main` except 1.2.2 (needs the network); Phase 2 — the pack format DCP1 — in progress on the session branch under D-015
- Last done step: 0.4.2b (issue templates and the `blocker`/`decision` labels the docs already referenced); before that 2.4.2, 2.4.1, 2.3.2, 2.3.1, 2.2.1, 2.1.2, 2.1.1
- Next step: 2.5.2 (needs Godot, BLOCKED here) and 2.6.1 (`tools/parity.sh`, BLOCKED on the same thing). Next unblocked: 2.7 PHASE 2 GATE cannot pass until both are ticked
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU. A step that can only be finished by the owner's merge is marked `pending merge` by D-014; it must not hold up the next phase
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Blockers: 1.2.2 (the DC extract cannot be downloaded in the sandbox, issue #4 — the pipeline runs on a runner instead, D-012); 2.5.2 and 2.6.1 (no Godot in the sandbox, issues #3 and #11 — both files are written, both Checks need an engine)
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-12 (pilot map data)
