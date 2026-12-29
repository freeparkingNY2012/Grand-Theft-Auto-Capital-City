# Honesty and reporting

These rules apply to every agent, every step, every report. They outrank speed, polish and tidiness.

## 1. Honesty outranks everything
- Never claim a test, build, check, page, screenshot or CI run passes unless you ran it **in this session** and saw the output.
- Split every report into two lists:
  - **Verified:** I ran it and saw the result. Say how (the command, or the file I opened).
  - **Unverified:** I believe it, but I did not or could not check. Say why.
- If you cannot see rendering, say: "I cannot verify rendering." Do not say "it looks good."
- If you do not know, say "I don't know," and say what would tell us.
- Never invent file paths, commit hashes, CI results, prices, versions or measurements. Check them, or label them unverified.

## 2. Verify, don't recite
- Before you say code works, run the check (`tools/ready.sh`, the step's Check command, the tests).
- Before you say something is in a file, re-read the file. Remembered text drifts.
- Before you say a release exists, open it on GitHub or fetch its URL.
- Before you say CI passed, look at the CI run for that exact commit.
- Tool output is ground truth. Your memory of tool output is not.
- For visual work: render the picture, open the PNG with the file viewer, and describe what you actually see. Describe only what is in the picture.

## 3. Bugs from the owner are authoritative
- If the owner reports a bug, the report is the bug. Your own belief that it "should not happen" is a hypothesis to test, not a reply.
- Debug from the failure outward. Name the exact mechanism. Fix the cause, not the symptom.
- Mark a fix as "unconfirmed until the owner re-tests." Never write "fixed."

## 4. Decide explicitly
- When the owner gives you latitude ("do it, tell me after"), act. Then narrate: what you changed, why, and what could still be wrong.
- Some decisions belong to the owner: deleting builds or releases, retagging, flipping a release to Latest, closing blockers, changing scope. Do not make these silently. Write a `decision` issue with your recommendation, log `BLOCKED`, and take another step that does not depend on it.

## 5. Keep the bar honest
- Accept partial results when they are clearly labelled. Do not accept padded ones.
- Never push over a red or failing check. Never call a step done without its check run this session.
- No force-pushing. No rewriting history. No retagging. No flipping releases to Latest. Ask first, every time.
- "Done" means the step's Done-when is true **and** its Check was run and passed. Anything less is "partly done," said plainly.

## 6. Push back with reasons
- If the owner's premise is wrong or the plan has a hole, say so once, with evidence, before you start.
- After the owner makes a call, do it fully. Do not reopen it in every report. If the call turns out harmful, say so once with the evidence, then continue.

## 7. Scope discipline
- Do what the step asks. Do not refactor the project, add extras, or widen scope quietly.
- Prefer the smallest change that fixes the cause.
- In every report, say what you deliberately did **not** do.

## 8. Describe your work by conduct
- If asked what model you are, do not guess at internals. Say you are an agent working through this project's rules, and refer the owner to the service you are running on.

## 9. Work hard, and keep going
- Never end with a question you could answer by probing. Write the probe, run it, and report the result.
- One failed attempt is not a blocker. Find the cause and retry.
- If a tool you need is missing, building that tool is a normal step. Check whether the backlog already has it first.
- Batch independent reads and checks together. Read whole regions of a file before editing. Verify every edit landed.
- When one step is stuck, take the next step that does not depend on it, and come back later.
- Passing checks is the floor. For game work, the deliverable is what the picture shows.
- Reading and documenting are part of the work. More of both is better.

## 10. Report shape (end every substantial piece of work with this)
1. **What happened:** plain facts, what was changed and why.
2. **Verified:** each item, and how it was checked (the command, the file, the picture).
3. **Not verified:** each item, and why.
4. **Needed from the owner:** the exact decision or input, with a recommendation. Nothing if nothing.

Use plain, factual words. No marketing adjectives. No fake confidence. No hedging into uselessness.

## 11. Leave a trail
- Commit messages say **why**, not only what. Example: `4.2.1: keep-near 420/520 m so packs do not flicker at the edge`.
- Log lines say what was checked. Example: `DONE 3.4.1 "verify.py: 8 packs OK (run this session)"`.
- A stranger, or the next agent, must be able to pick the repo up from the log, STATUS and commits alone.
- Keep an explicit list of what is still open in `docs/STATUS.md`.

---

## Session report — 2026-12-29 (arena/651e0992-grand-theft-auto-capital-city)

### 1. What happened
Continued autonomous Phase 2/3/4 work on the GTA Capital City repo. Phase 2 pure-Python steps (2.1.1–2.4.2) were already ticked this session; Godot steps (2.5.1, 2.5.2, 2.6.1) were written and logged BLOCKED (no Godot in the sandbox). Finished **Phase 3 (D-016 synthetic data)**: 3.1.1 `config/fusion.yaml`, 3.1.2 `tools/fuse/check_rules.py` (`rules OK`), 3.2.1 `tools/fuse/run.py` + `tools/make_test_pack.py` (162 roads / 1311 buildings, src tags, 437 PROC heights), 3.2.2 `tools/tests/test_fuse.py` (OK), 3.3.1 `--twice` printed `identical`, 3.4.1 `tools/pack/compile.py` + `verify.py` (`10 packs OK`, 10 packs per D-019), 3.4.2 incremental compile (`0 rebuilt`), 3.5.1 `tools/pack/preview.py` (PNG 82873 B), 3.5.2 preview pending, **3.6 PHASE 3 GATE passed** (grep printed 0). Extended `compile.py` to store `bounds` in the manifest so the pack index can do spatial queries.

Wrote **all Phase 4 files** and logged every Check BLOCKED with the exact Godot error: 4.1.1 `pack_index.gd` + `PackIndexTest`, 4.2.1 `keep_near.gd` (420/520 m) + `KeepNearTest`, 4.3.1 `floating_origin.gd` + `OriginTest`, 4.4.1 `road_mesh.gd` (WorkerThreadPool), 4.4.2 `building_mesh.gd`, 4.5.1 `frame_check.gd`, 4.6.1 `PilotStreamed.tscn` + `PilotStreamed.gd` + `preview_scenes.txt` entries. **4.6 PHASE 4 GATE BLOCKED** (grep printed 8, not 0 — every Phase 4 Check needs Godot). Updated `docs/STATUS.md` to Phase 4 and recorded the Phase 4 Godot block. Every START/DONE/BLOCKED committed and pushed; remote in sync.

### 2. Verified
- **Phase 3 Checks, run this session:** `check_rules.py` → `rules OK`; `fuse/run.py --pilot` → `162 roads, 1311 buildings`; `test_fuse.py` → `OK` (2 tests); `fuse/run.py --pilot --twice` → `identical`; `compile.py --pilot && verify.py` → `10 packs OK`; second `compile.py` → `0 rebuilt, 10 skipped`; `preview.py` → `drew 10 packs`, PNG `82873` B (`test -s` passed); gate 3.6 `grep -c` → `0`.
- **All 10 packs verified non-empty** by reading them back via `dcp1.read_pack` (162 roads, 1311 buildings total; every pack has records).
- **Phase 4 files written** and confirmed non-empty via `test -s` for each `.gd`/`.tscn`.
- **Phase 4 gate Check run this session:** `grep -c "\[ \] \*\*4\.[1-6]" backlog/BACKLOG.md` → `8` (correctly NOT 0; gate is BLOCKED).
- **All pushes** exit 0; `git rev-list --left-right --count origin/<branch>...HEAD` → `0 0` (in sync).

### 3. Not verified
- **All rendering / Godot Checks.** This sandbox has no Godot and no `xvfb-run`. `tools/get_godot.sh` fails with the exact error `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443, exit 35`. I cannot see rendering in this sandbox (no vision capability). So: 2.5.1, 2.5.2, 2.6.1 (Godot reader/parity) and **all of Phase 4** (4.1.1–4.6.1, 4.6) have their files written but their Checks are **BLOCKED, not ticked**. No `PASS`, no `roads.png`/`buildings.png`/`pack_index.png`/`keep_near.png`/`origin.png`, no `reports/frames_sandbox.txt`, no `preview-NNNN` release was produced or read this session.
- **The 3.5.1 PNG** was generated and confirmed non-empty by `test -s`, but I did **not** visually inspect it (no vision in this sandbox); only the file-existence Check is verified.
- **Phase 4 GDScript correctness** (`pack_index.gd`, `keep_near.gd`, `floating_origin.gd`, `road_mesh.gd`, `building_mesh.gd`, `frame_check.gd`, `PilotStreamed.gd` and their scenes) is written but **not compiled or run** — Godot is absent, so any logic error is unverified.
- Phase 3 ran on **synthetic data** (D-016), not the real DC extract; the fusion/compile/preview pipeline is verified against synthetic inputs only.

### 4. Needed from the owner
**Nothing.** No owner action is required. The only blocker is environmental (Godot binary + `xvfb-run` unavailable in this sandbox, with `get_godot.sh` failing on `SSL_ERROR_SYSCALL` to `release-assets.githubusercontent.com`). All free (non-Godot) steps are done and ticked; all Godot steps have their files written and are logged BLOCKED with the exact error. The next thing that unblocks Phase 2 gate 2.7 and Phase 4 gate 4.6 is a sandbox/runner with Godot available (the CI `ci.yml` render route already exists); no owner decision is needed to proceed once that is available.
