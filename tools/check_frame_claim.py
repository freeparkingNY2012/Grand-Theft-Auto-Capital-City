#!/usr/bin/env python3
"""Compare the committed frame claim with what the runner just measured.

Why this exists. `backlog/BACKLOG.md` line 458 ticks step 4.5.1 with

    Check: `test -s reports/frames_sandbox.txt`
    Done when: the file exists and its worst frame is under 50 ms on the sandbox.

`reports/frames_sandbox.txt` is committed (git cat-file -e origin/main:reports/
frames_sandbox.txt succeeds), so `test -s` is true on every checkout of every
branch forever: the Check cannot fail. The file's own numbers are also stale — it
records worst_ms 26.26 from "ci run 52610176403", and no workflow ever pushes a
rewrite. Meanwhile the runner that produced it now measures far more: ci run
52656369596 on origin/main a0f6929 annotated

    frames: 300 frames, worst 135.127 ms, mean 77.122 ms
    frames: worst after first 10 frames: 92.849 ms

which is above the 50 ms bar in the step's Done-when (the ci step prints
"4.5.1 Done-when open" for exactly this reason). So the tick rests on an
existence test against an old file, and the current measurement contradicts it.

This script makes the contradiction machine-readable instead of a paragraph.
It does not decide the record: re-ticking 4.5.1 or restating its Check is
Ledger's call (D-055).

Usage:
    python3 tools/check_frame_claim.py                      # claim only
    python3 tools/check_frame_claim.py --measured 135.127   # claim vs this run
Exit: 0 clean, 1 Done-when violated or stale, 2 no claim file.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

CLAIM = pathlib.Path("reports/frames_sandbox.txt")
BAR_MS = 50.0
STALE_FACTOR = 2.0  # measured worse than twice the claim = the claim is not current


def read_claim(path: pathlib.Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8", errors="replace")
    out: dict[str, object] = {}
    for key, pattern in {
        "worst_ms": r"^worst_ms\s+([0-9.]+)",
        "median_ms": r"^median_ms\s+([0-9.]+)",
        "mean_ms": r"^mean_ms\s+([0-9.]+)",
        "frames": r"^frames\s+([0-9]+)",
        "frames_over_50_ms": r"^frames_over_50_ms\s+([0-9]+)",
    }.items():
        match = re.search(pattern, text, re.MULTILINE)
        if match:
            out[key] = float(match.group(1))
    run = re.search(r"ci run (\d+)", text)
    if run:
        out["ci_run"] = run.group(1)
    verdict = re.search(r"^verdict\s+(.+)$", text, re.MULTILINE)
    if verdict:
        out["verdict"] = verdict.group(1).strip()
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--measured", type=float, default=None,
                    help="worst frame in ms measured by the current run")
    ap.add_argument("--file", default=str(CLAIM))
    args = ap.parse_args(argv)

    path = pathlib.Path(args.file)
    if not path.is_file():
        print(f"frame-claim: {path} missing (the 4.5.1 Check 'test -s' would also fail here)")
        return 2

    claim = read_claim(path)
    worst = claim.get("worst_ms")
    if worst is None:
        # The ci run overwrites reports/frames_sandbox.txt with raw millisecond
        # lines (game/scripts/pilot_streamed.gd writes them), so a file read after
        # a run has no keys. Treat any bare-number file as a measurement log.
        numbers = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                try:
                    numbers.append(float(line))
                except ValueError:
                    pass
        if not numbers:
            print("frame-claim: no worst_ms line and no raw frame times in the claim file")
            return 2
        worst = max(numbers)
        claim["worst_ms"] = worst
        claim["frames"] = float(len(numbers))
        claim["verdict"] = "raw measurement log"
        print(f"frame-claim: raw measurement log, {len(numbers)} frames, worst {worst:.3f} ms")

    print(f"frame-claim: file {path} worst_ms={worst:.2f} frames={claim.get('frames')} "
          f"over50={claim.get('frames_over_50_ms')} verdict={claim.get('verdict')} run={claim.get('ci_run')}")

    problems: list[str] = []
    if float(worst) >= BAR_MS:
        problems.append(f"claim records worst {float(worst):.2f} ms, above the 50 ms bar in 4.5.1's Done-when")
    if args.measured is not None:
        print(f"frame-claim: measured this run worst_ms={args.measured:.3f}")
        if args.measured >= BAR_MS:
            problems.append(f"this run measured worst {args.measured:.2f} ms, above the 50 ms bar in 4.5.1's Done-when")
        if args.measured > float(worst) * STALE_FACTOR:
            problems.append(
                f"claim is stale: measured {args.measured:.2f} ms is more than {STALE_FACTOR:g}x "
                f"the committed {float(worst):.2f} ms (from ci run {claim.get('ci_run')}), "
                "so 'test -s reports/frames_sandbox.txt' is not evidence of the current build"
            )
    for problem in problems:
        print(f"FRAME-CLAIM: {problem}")
    if problems:
        print("frame-claim: 4.5.1's Done-when is not met; Ledger owns the tick and the Check restatement (D-055)")
        return 1
    print("frame-claim: consistent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
