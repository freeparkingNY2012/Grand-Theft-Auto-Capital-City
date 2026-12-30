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

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from credit import credit_text_block  # noqa: E402  (OSM/ODbL credit, D-057 step E)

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
    for mode in ("roads", "buildings", "water"):
        path = data_dir / f"{mode}.geojson"
        if mode == "water" and not path.is_file():
            continue
        if not path.is_file():
            out.append(f"- {mode}: not produced")
            continue
        try:
            features = json.loads(path.read_text(encoding="utf-8")).get("features", [])
        except (OSError, ValueError) as exc:
            out.append(f"- {mode}: unreadable ({exc})")
            continue
        if mode == "water":
            out.append(f"- water: {len(features)} features")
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


def packs_section(manifest_path: pathlib.Path) -> list[str]:
    """Per-pack record counts from the compiler manifest, when it exists.

    This is the text a sandbox agent reads back for step 3.5.2 ("every pack
    has something"): one row per pack and the empty ones named, produced on
    the runner from the real extract. A missing or unreadable manifest is
    not an error here; the failed-step tails below carry the reason.
    """
    if not manifest_path.is_file():
        return []
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    packs = manifest.get("packs") or {}
    if not packs:
        return []
    lines = ["", "Compiled packs (tools/pack/compile.py manifest):", ""]
    lines.append(f"- packs: {len(packs)}; synthetic (D-016): {bool(manifest.get('synthetic', False))}")
    empty = []
    for pack_id in sorted(packs):
        records = packs[pack_id].get("records") or {}
        roads = int(records.get("road", 0))
        buildings = int(records.get("building", 0))
        if roads == 0 and buildings == 0:
            empty.append(pack_id)
        lines.append(f"- {pack_id}: {roads} roads, {buildings} buildings")
    lines.append(f"- empty packs (no roads and no buildings): {', '.join(empty) if empty else 'none'}")
    # Issue #73: fusion keeps a record for every feature, but the compiler only
    # writes the packs named in the grid, so records whose pack_id is not a row
    # (fuse writes UNASSIGNED when the centroid is outside every cell) are not
    # in any pack. The number belongs in this report, not in a subtraction the
    # reader has to do between two sections.
    dropped = manifest.get("dropped") or {}
    records = dropped.get("records") or {}
    if dropped:
        lines.append(
            f"- dropped before packing (pack_id not a row of the grid): "
            f"{int(records.get('road', 0))} roads, {int(records.get('building', 0))} buildings"
            + (f"; pack ids {', '.join(dropped.get('pack_ids') or [])}" if dropped.get("pack_ids") else "")
            + " (issue #73)"
        )
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logs", default="logs")
    parser.add_argument("--data", default="data/clean")
    parser.add_argument("--sha", default="sha256.txt")
    parser.add_argument("--manifest", default="out/packs/pilot/manifest.json")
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

    # Step 5.2.2: the clipped DEM's line and digest come back as text too, so the
    # sha256 can be written into config/sources.yaml from this body alone.
    dem_log = logs / "dem.log"
    if dem_log.is_file():
        lines += ["", "DEM clip (tools/terrain/extract_dem.py, step 5.2.2):", "", "```",
                  tail(dem_log, 12), "```"]

    # Step 5.4.2: the water polygon count comes back as text too, so the
    # non-zero count for the pilot box is readable from this body alone.
    water_log = logs / "water.log"
    if water_log.is_file():
        lines += ["", "Water polygons (tools/data/extract_water.py, step 5.4.2):", "", "```",
                  tail(water_log, 12), "```"]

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

    lines += packs_section(pathlib.Path(args.manifest))

    pack_preview_log = logs / "pack_preview.log"
    if pack_preview_log.is_file():
        lines += ["", "Pack picture (tools/pack/preview.py):", "",
                  "```", tail(pack_preview_log, 20), "```"]

    for name in failed:
        lines += ["", f"Output of the failed step `{name}` (last {TAIL_LINES} lines):", "",
                  "```", tail(logs / f"{name}.log"), "```"]

    lines += [
        "",
        *credit_text_block(),
        "",
        "What you are looking at: pilot_map.png when the plot step passed, drawn by",
        "tools/data/plot_pilot.py. Buildings are filled light grey, roads are grey lines,",
        "the dark frame is the pilot box from config/pilot.yaml (west -77.0530,",
        "east -76.9990, south 38.8830, north 38.9010). When the fuse/compile/preview",
        "steps passed, pilot_packs.png is attached too: the compiled packs drawn by",
        "tools/pack/preview.py, roads and buildings coloured by the src tag of each",
        "field (step 3.5.2). The manifest section above gives the per-pack counts.",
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
