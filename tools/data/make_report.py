#!/usr/bin/env python3
"""Compose the body text of a data-report release from what the run produced.

Why this file exists: the Arena sandbox can read api.github.com but not the
release-asset host, the Actions artifact host or the job-log host. A release
body is the one place a runner can put a traceback where a sandbox agent can
read it. So the workflow runs every pipeline step through this reporter, and a
failure comes back as text in the release body instead of a silent red tick.

Usage:
    python3 tools/data/make_report.py --logs logs --out body.md [--extract data/raw/x.osm.pbf]

Reads logs/summary.txt ("PASS <step>" / "FAIL <step>" lines) and logs/<step>.log.
Never fails because a file is missing: a report saying "not produced" is the point.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

TAIL_LINES = 40

# A runner can have a non-UTF-8 locale; printing an em dash there raises
# UnicodeEncodeError and takes the report down with it.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def tail(path: pathlib.Path, lines: int = TAIL_LINES) -> str:
    if not path.is_file():
        return "(no log)"
    text = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(text[-lines:])


def counts(data_dir: pathlib.Path) -> list[str]:
    out = []
    for mode in ("roads", "buildings"):
        path = data_dir / f"{mode}.geojson"
        if not path.is_file():
            out.append(f"- {mode}: not produced")
            continue
        try:
            features = json.loads(path.read_text(encoding="utf-8")).get("features", [])
        except (OSError, ValueError) as exc:
            out.append(f"- {mode}: unreadable ({exc})")
            continue
        def has(feature, keys):
            props = feature.get("properties") or {}
            return any(str(props.get(k, "")).strip() not in ("", "None") for k in keys)
        if mode == "buildings":
            with_height = sum(1 for f in features if has(f, ("height", "building:levels")))
            share = f"{100.0 * with_height / len(features):.1f}%" if features else "n/a"
            out.append(f"- buildings: {len(features)} features, "
                       f"{with_height} with a height or building:levels tag ({share})")
        else:
            with_lanes = sum(1 for f in features if has(f, ("lanes",)))
            share = f"{100.0 * with_lanes / len(features):.1f}%" if features else "n/a"
            out.append(f"- roads: {len(features)} features, "
                       f"{with_lanes} with a lanes tag ({share})")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logs", default="logs")
    parser.add_argument("--data", default="data/clean")
    parser.add_argument("--sha", default="sha256.txt")
    parser.add_argument("--out", default="body.md")
    args = parser.parse_args()

    logs = pathlib.Path(args.logs)
    summary_path = logs / "summary.txt"
    summary = (summary_path.read_text(encoding="utf-8", errors="replace").splitlines()
               if summary_path.is_file() else [])

    lines = ["Data report — pilot box (downtown DC).", ""]
    lines.append("Steps of this run, in order:")
    lines.append("")
    failed = []
    for line in summary:
        if line.startswith("PASS "):
            lines.append(f"- PASS `{line[5:].strip()}`")
        elif line.startswith("FAIL "):
            name = line[5:].strip()
            failed.append(name)
            lines.append(f"- FAIL `{name}`")
    if not summary:
        lines.append("- (the run wrote no summary)")

    lines += ["", "Counts, from tools/data/extract_pilot.py and tools/data/coverage.py:", ""]
    lines += counts(pathlib.Path(args.data))

    sha_path = pathlib.Path(args.sha)
    if sha_path.is_file():
        lines += ["", "Extract fingerprint:", "", "```",
                  sha_path.read_text(encoding="utf-8", errors="replace").strip(), "```"]

    # The extent table is the answer to NOTE 1.4.3 (dark wedges on the map); it is
    # printed on every run, not only when the step fails.
    cells_log = logs / "cells.log"
    if cells_log.is_file():
        lines += ["", "Per-cell counts (tools/data/cell_counts.py):", "",
                  "```", tail(cells_log, 20), "```"]

    largest_log = logs / "largest.log"
    if largest_log.is_file():
        lines += ["", "Ten largest features by extent (tools/data/largest.py):", "",
                  "```", tail(largest_log, 30), "```"]

    for name in failed:
        lines += ["", f"Output of the failed step `{name}` (last {TAIL_LINES} lines):", "",
                  "```", tail(logs / f"{name}.log"), "```"]

    lines += [
        "",
        "What you are looking at: pilot_map.png when the plot step passed, drawn by",
        "tools/data/plot_pilot.py. Buildings are filled light grey, roads are grey lines,",
        "the dark frame is the pilot box from config/pilot.yaml (west -77.0530,",
        "east -76.9990, south 38.8830, north 38.9010).",
        "",
        "Known problems: holes in multipolygon buildings are not subtracted yet (the ring",
        "chaining keeps outer rings only); geometry is not clipped to the box, so a feature",
        "that crosses the edge is drawn to its true end; coordinates are WGS84 lon/lat and",
        "are reprojected to EPSG:32618 later, in the pack pipeline. This is a data report,",
        "not a game build: nothing here is playable.",
        "",
    ]
    pathlib.Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
