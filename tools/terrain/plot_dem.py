#!/usr/bin/env python3
"""Draw the pilot's elevation as a grey PNG (step 5.2.4).

Reads a DEMR1 clipped DEM (the JSON written by tools/terrain/extract_dem.py,
step 5.2.2: a JSON header plus a base64 little-endian float32 metre body,
rows stored south to north, nodata -9999.0) and renders it as a grey PNG
where brightness rises with elevation. Prints the valid-sample count, the
min, max and mean height, and the output path.

Uses the dependency-free raster canvas from tools/data/raster.py (zlib +
struct PNG), so it runs on a bare python3 with no image library. Nodata
samples are drawn as a distinct dark band so gaps are visible.

Usage:
    python3 tools/terrain/plot_dem.py out/preview/pilot_elevation.png
    python3 tools/terrain/plot_dem.py out/preview/pilot_elevation.png \\
        --input data/clean/pilot_dem.json
"""

from __future__ import annotations

import argparse
import base64
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "data"))
from raster import Canvas, write_png  # noqa: E402

DEFAULT_INPUT = ROOT / "data/clean/pilot_dem.json"
NODATA_M = -9999.0
BACKGROUND = (30, 30, 30)   # nodata / gaps: dark


def load_dem(path: Path) -> dict:
    """Load a DEMR1 JSON file and decode samples_b64 to a 2D float list.

    Returns the header dict with an extra "grid" key: list of rows, each a
    list of floats, rows ordered south to north (as stored).
    """
    with open(path, encoding="utf-8") as fh:
        header = json.load(fh)
    if header.get("format") != "DEMR1":
        raise SystemExit(f"plot_dem: {path} is not a DEMR1 file (format {header.get('format')!r})")
    columns = int(header["columns"])
    rows = int(header["rows"])
    raw = base64.b64decode(header["samples_b64"])
    expected = columns * rows * 4
    if len(raw) != expected:
        raise SystemExit(
            f"plot_dem: body is {len(raw)} bytes, expected {expected} "
            f"({columns}x{rows} float32)"
        )
    # Little-endian float32, row-major south-to-north.
    values = list(struct.unpack("<%df" % (columns * rows), raw))
    grid = [values[r * columns:(r + 1) * columns] for r in range(rows)]
    header["grid"] = grid
    return header


def stats(grid) -> tuple[int, float | None, float | None, float | None]:
    """(count, min, max, mean) over valid samples; nodata and non-finite skipped."""
    count = 0
    total = 0.0
    low = None
    high = None
    for row in grid:
        for value in row:
            value = float(value)
            if value == NODATA_M or not (value == value) or value in (float("inf"), float("-inf")):
                continue
            count += 1
            total += value
            low = value if low is None else min(low, value)
            high = value if high is None else max(high, value)
    if count == 0:
        return 0, None, None, None
    return count, low, high, total / count


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out_path")
    ap.add_argument("--input", default=str(DEFAULT_INPUT))
    args = ap.parse_args(argv)

    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"plot_dem: no DEM at {in_path}", file=sys.stderr)
        return 2
    header = load_dem(in_path)
    grid = header["grid"]
    columns = int(header["columns"])
    rows = int(header["rows"])

    count, low, high, mean = stats(grid)
    if count == 0:
        print("plot_dem: no valid samples", file=sys.stderr)
        return 1

    # Map elevation to grey 0..255. North is up: row 0 is south, so draw it
    # at the bottom of the canvas.
    span = (high - low) if high != low else 1.0
    canvas = Canvas(columns, rows, background=BACKGROUND, scale=1)
    for r, row in enumerate(grid):
        py = rows - 1 - r  # flip so north is up
        for c, value in enumerate(row):
            value = float(value)
            if value == NODATA_M:
                continue
            t = (value - low) / span
            grey = int(round(20 + 235 * max(0.0, min(1.0, t))))
            canvas.set(c, py, (grey, grey, grey))

    out_path = Path(args.out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_png(out_path, canvas)
    print(
        "plot_dem: %dx%d samples, %d valid, min_m=%.2f max_m=%.2f mean_m=%.2f"
        % (columns, rows, count, low, high, mean)
    )
    print(f"plot_dem: wrote {out_path} ({out_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
