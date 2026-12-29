#!/usr/bin/env python3
"""Draw the pilot elevation as a grey PNG and print its height range (5.2.4).

Usage: python3 tools/terrain/plot_dem.py out/preview/pilot_elevation.png
       [--dem data/clean/pilot_dem.json] [--width 900]

Reads the DEMR1 clip the data-pilot workflow writes on the runner
(tools/terrain/extract_dem.py, step 5.2.2) through tools/terrain/dem.py,
prints the valid samples' min, max and mean height in metres, and writes a
grey PNG of the elevation (low = dark, high = light, nodata = black) sized
--width pixels wide. Sample rows are stored south to north (DEMR1), so the
picture is flipped to put north at the top.

Standard library only; the PNG writer is tools/data/raster.py, the same one
the phase-1 map plot uses.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "tools" / "data"))

import dem  # noqa: E402
import raster  # noqa: E402


def height_stats(samples, nodata):
    """(count, min, max, mean) over finite, non-nodata samples, in metres."""
    count = 0
    total = 0.0
    lo = math.inf
    hi = -math.inf
    for row in samples:
        for value in row:
            if not math.isfinite(value) or value == nodata:
                continue
            count += 1
            total += value
            lo = min(lo, value)
            hi = max(hi, value)
    if count == 0:
        return 0, 0.0, 0.0, 0.0
    return count, lo, hi, total / count


def draw(samples, nodata, lo, hi, width):
    """Grey Canvas of the elevation: row 0 of the picture is the north edge."""
    rows = len(samples)
    cols = len(samples[0]) if rows else 0
    height = max(1, round(width * rows / cols)) if cols else 1
    canvas = raster.Canvas(width, height, background=(0, 0, 0))
    span = hi - lo
    for y in range(height):
        # Picture row y maps to DEM row rows-1-... (north up).
        src_row = rows - 1 - min(rows - 1, y * rows // height)
        for x in range(width):
            src_col = min(cols - 1, x * cols // width)
            value = samples[src_row][src_col]
            if not math.isfinite(value) or value == nodata:
                continue  # stays black
            level = 235 if span <= 0 else 40 + int(round((value - lo) / span * 195))
            canvas.set(x, y, (level, level, level))
    return canvas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", help="PNG to write, e.g. out/preview/pilot_elevation.png")
    ap.add_argument("--dem", default="data/clean/pilot_dem.json",
                    help="DEMR1 clip from extract_dem.py (step 5.2.2)")
    ap.add_argument("--width", type=int, default=900, help="picture width in pixels")
    args = ap.parse_args(argv)

    dem_path = Path(args.dem)
    if not dem_path.is_file():
        print(f"plot_dem: no clipped DEM at {dem_path} (step 5.2.2 writes it on the runner)",
              file=sys.stderr)
        return 2
    loaded = dem.load_dem(dem_path)
    nodata = float(loaded["header"].get("nodata", -9999.0))
    samples = loaded["samples"]
    count, lo, hi, mean = height_stats(samples, nodata)
    if count == 0:
        print(f"plot_dem: FAIL no valid samples in {dem_path}", file=sys.stderr)
        return 1
    print(f"pilot elevation: min {lo:.2f} m max {hi:.2f} m mean {mean:.2f} m ({count} samples)")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    raster.write_png(str(out), draw(samples, nodata, lo, hi, args.width))
    print(f"plot_dem: wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
