#!/usr/bin/env python3
"""Sample the pilot DEM, print stats, draw a height-shaded PNG (5.2.4).

Usage: python3 tools/data/dem_plot.py out/preview/dem_pilot.png [--tiles data/raw/srtm] [--grid 120]

Samples tools/data/dem.py over config/pilot.yaml on a coarse grid, prints
min/max/mean elevation in metres, and writes a height-shaded PNG via
tools/data/raster.py. With no tiles present it exits 2 with a clear
`needs data` message (tiles arrive via the runner, step 5.2.2).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

from check_pilot import load_pilot  # noqa: E402
from dem import Dem  # noqa: E402
from raster import Canvas  # noqa: E402


def sample_stats(dem, bounds, grid):
    values = []
    for r in range(grid):
        lat = bounds["north"] - (r + 0.5) * (bounds["north"] - bounds["south"]) / grid
        for c in range(grid):
            lon = bounds["west"] + (c + 0.5) * (bounds["east"] - bounds["west"]) / grid
            h = dem.elevation(lon, lat)
            if h is not None:
                values.append(h)
    if not values:
        return None
    return min(values), max(values), sum(values) / len(values), values


def shade(h, lo, hi):
    t = 0.0 if hi <= lo else (h - lo) / (hi - lo)
    # low = blue-grey water-ish, high = warm brown (height ramp)
    r = int(70 + 170 * t)
    g = int(110 + 90 * t)
    b = int(170 - 110 * t)
    return (r, g, b)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out")
    ap.add_argument("--tiles", default=str(ROOT / "data/raw/srtm"))
    ap.add_argument("--grid", type=int, default=120)
    ap.add_argument("--box", default=str(ROOT / "config/pilot.yaml"))
    args = ap.parse_args()

    if not any(Path(args.tiles).glob("*.hgt")):
        print(f"needs data: no .hgt tiles in {args.tiles} "
              "(step 5.2.2 runner download; sandbox cannot fetch SRTM)", file=sys.stderr)
        return 2
    dem = Dem.from_dir(args.tiles)
    pilot, _text = load_pilot(args.box)
    bounds = {k: float(v) for k, v in pilot["bounds_wgs84"].items()}
    stats = sample_stats(dem, bounds, args.grid)
    if stats is None:
        print(f"needs data: DEM {args.tiles} covers none of the pilot box", file=sys.stderr)
        return 2
    lo, hi, mean, values = stats
    canvas = Canvas(args.grid, args.grid, background=(255, 255, 255), scale=4)
    i = 0
    sampled = []
    for r in range(args.grid):
        lat = bounds["north"] - (r + 0.5) * (bounds["north"] - bounds["south"]) / args.grid
        row = []
        for c in range(args.grid):
            lon = bounds["west"] + (c + 0.5) * (bounds["east"] - bounds["west"]) / args.grid
            row.append(dem.elevation(lon, lat))
        sampled.append(row)
    for r in range(args.grid):
        for c in range(args.grid):
            h = sampled[r][c]
            colour = (240, 240, 240) if h is None else shade(h, lo, hi)
            canvas.fill_rect(c * 4, r * 4, c * 4 + 4, r * 4 + 4, colour)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    data = canvas.downscaled_png() if hasattr(canvas, "downscaled_png") else canvas.png_bytes()
    out.write_bytes(data)
    print(f"pilot DEM: min {lo:.1f} m max {hi:.1f} m mean {mean:.1f} m ({len(values)} samples)")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
