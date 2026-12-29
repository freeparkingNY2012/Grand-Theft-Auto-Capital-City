# Status

- Phase: 0 — Foundation (gate 0.5 NOT ticked: 0.4.3 and 0.4.4 are `pending merge`; the gate's own Check prints 2)
- Last done step: 1.2.1 (sources.yaml); 1.1.1–1.1.4 done; 0.3.3 done (render check skipped, not verified; CI renders on main)
- Next step: 1.2.2 BLOCKED (download host, issue #4). Next unblocked: none in Phase 1 before 1.2.2. 1.3.x skipped by instruction (needs the PBF). Stubs for 1.3.2, 1.4.1, 1.4.2 exist and are NOT the real steps.
- Blockers:
  - 1.2.2 / 1.2.3: data/raw PBF cannot be downloaded: download.geofabrik.de TLS error (issue #4).
  - Render check for 0.3.3 and every render step: no Godot in sandbox (issue #3). CI on main renders.
  - 0.4.3 / 0.4.4 / gate 0.5: wait for the PR to main to be merged by the owner (issues #6, D-012).
- Latest preview release: preview-0001 (pre-release, exists on GitHub; created by an earlier session, not by this branch)
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Session branch: arena/f0ca2010-grand-theft-auto-capital-city (D-012). One PR to main, not merged by the agent.
- Open decisions in DECISIONS.md: D-011 (pilot size, accepted here), D-012/D-013/D-014 (recorded from owner instruction, proposed, owner to confirm).
