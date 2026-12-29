#!/usr/bin/env python3
"""Draw the pilot elevation as a grey PNG (step 5.2.4).

Usage: python3 tools/terrain/plot_dem.py out/preview/pilot_elevation.png
Reads the DEMR1 clip (data/clean/pilot_dem.json, step 5.2.2 output via
tools/terrain/dem.py), prints min/max/mean of the valid heights, and draws
each sample as a grey block (height mapped linearly min..max to 0..255;
nodata drawn as a magenta cell so holes are visible, not hidden).
Standard library only (tools/data/raster.py writes the PNG).
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

import dem  # noqa: E402
from raster import Canvas, write_png  # noqa: E402

NODATA_COLOUR = (255, 0, 255)
TARGET = 480


def stats(samples, nodata: float):
    vals = [v for row in samples for v in row
            if v != nodata and math.isfinite(v)]
    if not vals:
        return 0, None, None, None
    return len(vals), min(vals), max(vals), sum(vals) / len(vals)


def shade(value: float, low: float, high: float) -> tuple[int, int, int]:
    if high == low:
        grey = 128
    else:
        grey = round(255 * (value - low) / (high - low))
    grey = max(0, min(255, grey))
    return (grey, grey, grey)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", nargs="?", default=str(ROOT / "out" / "preview" / "pilot_elevation.png"))
    ap.add_argument("--input", default=str(ROOT / "data" / "clean" / "pilot_dem.json"))
    args = ap.parse_args()
    if not Path(args.input).is_file():
        print(f"plot_dem: no clipped DEM at {args.input} "
              f"(step 5.2.2 extract_dem.py writes it on the runner)", file=sys.stderr)
        return 2
    loaded = dem.load_dem(args.input)
    samples = loaded["samples_m"]
    nodata = float(loaded["header"].get("nodata", -9999.0))
    count, low, high, mean = stats(samples, nodata)
    if count == 0:
        print("plot_dem: DEM has no valid samples", file=sys.stderr)
        return 1
    rows, columns = len(samples), len(samples[0])
    block = max(1, TARGET // max(columns, rows))
    canvas = Canvas(columns * block, rows * block, background=(255, 255, 255))
    for r, row in enumerate(samples):  # r=0 is south; draw it at the bottom
        y = (rows - 1 - r) * block
        for c, value in enumerate(row):
            x = c * block
            if value == nodata or not math.isfinite(value):
                canvas.fill_rect(x, y, x + block, y + block, NODATA_COLOUR)
            else:
                canvas.fill_rect(x, y, x + block, y + block, shade(value, low, high))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_png(out, canvas)
    print(f"elevation: min={low:.2f} m max={high:.2f} m mean={mean:.2f} m "
          f"({count} valid samples, {columns}x{rows})")
    print(f"plot_dem: wrote {out} ({canvas.width}x{canvas.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
