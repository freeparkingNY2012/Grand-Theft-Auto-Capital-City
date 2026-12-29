#!/usr/bin/env python3
"""Draw the pilot elevation as a grey PNG (step 5.2.4).

Reads data/clean/pilot_dem.json (DEMR1, step 5.2.2) through
tools/terrain/dem.py, draws valid heights as a grey ramp stretched
between the valid minimum and maximum, nodata in magenta, and prints
the min, max and mean height in metres over the valid samples.

Usage: python3 tools/terrain/plot_dem.py out/preview/pilot_elevation.png
Exit 2 with a needs-data message when the DEM JSON is absent.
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
from raster import Canvas, write_png  # noqa: E402

NODATA_COLOUR = (255, 0, 255)


def stats(dem_data):
    nodata = float(dem_data["nodata"])
    values = [v for row in dem_data["samples"] for v in row
              if v != nodata and math.isfinite(v)]
    if not values:
        return None
    return min(values), max(values), sum(values) / len(values), len(values)


def draw(dem_data, out_path):
    summary = stats(dem_data)
    if summary is None:
        raise ValueError("DEM has no valid samples to draw")
    low, high, _mean, _count = summary
    cols = int(dem_data["columns"])
    rows = int(dem_data["rows"])
    nodata = float(dem_data["nodata"])
    repeat = max(1, 1200 // cols)
    canvas = Canvas(cols * repeat, rows * repeat, background=(255, 255, 255), scale=1)
    span = (high - low) or 1.0
    for r in range(rows):
        # DEM rows run south to north; picture rows run top (north) down.
        y = rows - 1 - r
        for c in range(cols):
            value = dem_data["samples"][r][c]
            if value == nodata or not math.isfinite(value):
                colour = NODATA_COLOUR
            else:
                grey = int(round((value - low) / span * 255))
                colour = (grey, grey, grey)
            for dy in range(repeat):
                for dx in range(repeat):
                    canvas.set(c * repeat + dx, y * repeat + dy, colour)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_png(out, canvas)
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out_png")
    ap.add_argument("--dem", default=str(dem.DEFAULT_DEM))
    args = ap.parse_args(argv)

    dem_path = Path(args.dem)
    if not dem_path.exists():
        print(f"plot_dem: no {dem_path}; build it first (step 5.2.2 on the runner)", file=sys.stderr)
        return 2
    dem_data = dem.load_dem(dem_path)
    low, high, mean, count = draw(dem_data, args.out_png)
    print(f"elevation: min_m={low:.2f} max_m={high:.2f} mean_m={mean:.2f} valid={count} -> {args.out_png}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
