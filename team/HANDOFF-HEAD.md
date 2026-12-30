# Handoff: head agent → replacement

Written at the end of the previous head's session. Read this first, then `team/AUTOPSY.md`.

## Branch and PR
- Work branch: `arena/b9cf1604-grand-theft-auto-capital-city` (only this branch).
- PR #162 carries: the autopsy (`team/AUTOPSY.md`), the D-057 direction (`docs/VISION.md`, `docs/DECISIONS.md`, `docs/tech/LIVE_STREAMING.md`), and the team page (`team/deploy.html`). Its title is out of date. Retitle before merge.

## Decisions the owner made
1. The world streams live from OpenStreetMap, with a local cache. Pre-built packs come later as a speed-up (D-057). Number to be confirmed: D-055 and D-056 are used by open PRs.
2. Every current agent is deprecated. The new team is in `team/deploy.html` (24 deprecation pastes, 20 deployment pastes).
3. Scope is personal use. Reuse other people's open-source work first, keep licences and attribution.
4. Agents get a GitHub token from the owner in a private message. No token is written into any file, prompt, or commit. Do not build a token input into the repo.
5. Git identity for agents: `<name>@noreploy.com` (owner spelling; confirm with owner, could be "noreply").
6. The owner talks to one desk agent (Relay in the new team), not to the head.

## Facts verified before the handoff (main 3c29ad7)
- No game code has merged since the team was set up. Merged since then were team files, and #156 (CI engine-parse gate).
- Backlog on main: 83 ticked, 9 unticked (Phase 6, 6.3.1 to 6.8).
- Step 5.3.3 is ticked on main. The reopen is in #135, which is not merged. Nobody has re-checked the terrain picture on main.
- Gate 5.5's Check on main is the old `[1-4]` form; the corrected Check is in #155 (unmerged).
- #138 (Tide) re-does step 5.4.3, which is already ticked. Its body does not match its diff.
- The data-pilot download failure (run 52636551127, cd2e5a7, "Download the DC extract", exit 7) has no owner that has reported.
- The sandbox the old agents ran in could not reach OpenStreetMap or Overpass (only GitHub, npm, PyPI). Live fetch is UNVERIFIED from there.

## Open PRs at last check (verify heads before acting)
#155 (DIRTY), #153, #152 (CLEAN), #151, #150 (CLEAN), #149, #148 (DIRTY), #146 (DIRTY), #145, #143, #142 (CLEAN), #141 (CLEAN), #138 (body mismatch), #135 (superseded by #155), #162.

## First actions for the replacement
1. Confirm the branch and PR #162 state. Retitle #162.
2. Deploy Repo-Scout first (it sets the reuse list everything else waits on).
3. Confirm every deprecated agent posted its handoff comments (see the paste in `team/deploy.html`).
4. Ask the owner for the GitHub tokens to deliver privately to each new agent. Do not ask for, or write, the token itself.
5. Gate 5.5 and 5.3.3: fix on main via Records, not by editing the backlog from here.

## Known gaps in this handoff
- The team page's buttons were not tested in a browser. Only the script's syntax was checked.
- Reuse candidates (opengeoworld, Relief.js, awe) are MIT per their READMEs. Their LICENSE files were not read. UNVERIFIED.
