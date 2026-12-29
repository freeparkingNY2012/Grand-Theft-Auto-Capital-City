#!/usr/bin/env python3
"""Draw and count the pilot elevation (step 5.2.4). Standard library only.

Samples the DEMR1 clip (data/clean/pilot_dem.json, written on the data runner
by tools/terrain/extract_dem.py) over the pilot box in config/pilot.yaml, on a
grid of posts that is `--width` pixels wide. Each pixel is the bilinear height
from tools/terrain/dem.py; pixels with no data are drawn black.

Output: a grey PNG (lowest height black-grey, highest white) and one printed
line with the count of valid pixels and the min, max and mean height in metres.
The PNG writer is tools/data/raster.py, so no image library is needed.

Usage:
    python3 tools/terrain/plot_dem.py out/preview/pilot_elevation.png
    python3 tools/terrain/plot_dem.py out.png --dem data/clean/pilot_dem.json --width 360

Exit status is 1 when the clip has no valid heights inside the box, so the
pipeline's run_one step reports FAIL rather than a blank picture.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

import dem  # noqa: E402  (tools/terrain/dem.py: load_dem, bilinear_at)
from check_pilot import load_pilot  # noqa: E402  (tools/check_pilot.py, as extract_dem.py does)
from raster import Canvas, write_png  # noqa: E402  (tools/data/raster.py)

DEFAULT_DEM = ROOT / "data" / "clean" / "pilot_dem.json"
DEFAULT_BOX = ROOT / "config" / "pilot.yaml"
DEFAULT_OUT = ROOT / "out" / "preview" / "pilot_elevation.png"
NODATA_PIXEL = (0, 0, 0)


def box_bounds(box_path) -> dict:
    pilot, _parser = load_pilot(str(box_path))
    b = pilot["bounds_wgs84"]
    return {k: float(b[k]) for k in ("west", "east", "south", "north")}


def grid_size(bounds: dict, width: int) -> tuple[int, int]:
    """Pixel size that keeps the box's true aspect ratio (metres, at mid latitude)."""
    lat_mid = (bounds["south"] + bounds["north"]) / 2.0
    span_x = (bounds["east"] - bounds["west"]) * dem.M_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat_mid))
    span_y = (bounds["north"] - bounds["south"]) * dem.M_PER_DEG_LAT
    height = max(1, round(width * span_y / span_x))
    return width, height


def sample_grid(clip: dict, bounds: dict, width: int, height: int) -> list:
    """Heights in metres, rows north to south (image order), None where there is no data."""
    rows = []
    for py in range(height):
        lat = bounds["north"] - (bounds["north"] - bounds["south"]) * (py + 0.5) / height
        row = []
        for px in range(width):
            lon = bounds["west"] + (bounds["east"] - bounds["west"]) * (px + 0.5) / width
            row.append(dem.bilinear_at(clip, lon, lat))
        rows.append(row)
    return rows


def stats(rows: list):
    """(valid, min, max, mean) over the pixels that have a height. valid 0 means no data."""
    values = [v for row in rows for v in row if v is not None]
    if not values:
        return 0, None, None, None
    return len(values), min(values), max(values), sum(values) / len(values)


def extremes(rows: list, bounds: dict):
    """(lon, lat) of the lowest and highest pixel, and the count of pixels below 0 m."""
    width = len(rows[0]) if rows else 0
    height = len(rows)
    lo = hi = None
    below_zero = 0
    for py, row in enumerate(rows):
        for px, value in enumerate(row):
            if value is None:
                continue
            if value < 0.0:
                below_zero += 1
            if lo is None or value < lo[0]:
                lo = (value, px, py)
            if hi is None or value > hi[0]:
                hi = (value, px, py)

    def at(px, py):
        lon = bounds["west"] + (bounds["east"] - bounds["west"]) * (px + 0.5) / width
        lat = bounds["north"] - (bounds["north"] - bounds["south"]) * (py + 0.5) / height
        return round(lon, 5), round(lat, 5)

    return at(lo[1], lo[2]), at(hi[1], hi[2]), below_zero


def grey(value, low: float, high: float):
    if value is None:
        return NODATA_PIXEL
    if high <= low:
        t = 0.5
    else:
        t = (value - low) / (high - low)
    level = int(round(40 + 200 * min(max(t, 0.0), 1.0)))
    return (level, level, level)


def draw(rows: list, low: float, high: float, out_path: Path) -> None:
    height = len(rows)
    width = len(rows[0]) if rows else 0
    canvas = Canvas(width, height, background=NODATA_PIXEL)
    for py, row in enumerate(rows):
        for px, value in enumerate(row):
            canvas.set(px, py, grey(value, low, high))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_png(out_path, canvas)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", default=str(DEFAULT_OUT), help="PNG to write")
    ap.add_argument("--dem", default=str(DEFAULT_DEM), help="DEMR1 clip from extract_dem.py")
    ap.add_argument("--box", default=str(DEFAULT_BOX), help="pilot box (config/pilot.yaml)")
    ap.add_argument("--width", type=int, default=360, help="picture width in pixels")
    args = ap.parse_args(argv)

    clip = dem.load_dem(args.dem)
    bounds = box_bounds(args.box)
    width, height = grid_size(bounds, args.width)
    rows = sample_grid(clip, bounds, width, height)
    valid, low, high, mean = stats(rows)
    total = width * height
    if valid == 0:
        print(f"plot_dem: no valid heights inside the pilot box in {args.dem}")
        return 1
    draw(rows, low, high, Path(args.out))
    print(
        "plot_dem: pilot box %dx%d px, valid %d of %d, min %.2f m, max %.2f m, mean %.2f m, "
        "clip %s (source %s)"
        % (width, height, valid, total, low, high, mean,
           clip["header"].get("source_file", args.dem), clip["header"].get("source", "?"))
    )
    low_at, high_at, below_zero = extremes(rows, bounds)
    print(
        "plot_dem: lowest at lon %s lat %s, highest at lon %s lat %s, pixels below 0 m: %d"
        % (low_at[0], low_at[1], high_at[0], high_at[1], below_zero)
    )
    print(f"plot_dem: wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
