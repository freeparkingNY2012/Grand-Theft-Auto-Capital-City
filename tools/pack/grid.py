#!/usr/bin/env python3
"""Tile the pilot box in config/pilot.yaml into packs -> config/pack_grid.csv.

The pilot is not one pack; the box in config/pilot.yaml measures about
4.68 km east-west by 1.99 km north-south (see docs/DECISIONS.md D-011,
which corrected the old "8 packs" belief). The pack edge comes from the
canonical region grid: config/region.yaml `grid.tile_m` x `grid.pack_tiles`
(128 x 8 = 1024 m). The box therefore needs ceil(width/pack_m) by
ceil(height/pack_m) cells, anchored at the south-west corner; the last cell
in each axis may overshoot the box so the whole pilot is covered.

Cell size is computed in metres using WGS84 radii of curvature at the
pilot's mid latitude, then converted back to degrees for the CSV.

Output config/pack_grid.csv columns: pack_id,west,south,east,north
Pack ids look like P_<col>_<row>; col counts west->east from 0,
row counts south->north from 0. The write is deterministic: same inputs
give the same bytes.

Usage: python3 tools/pack/grid.py
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from check_pilot import load_pilot  # PyYAML when importable, else fallback

REGION = ROOT / "config" / "region.yaml"
OUT = ROOT / "config" / "pack_grid.csv"

# WGS84 flattening, for the lat/lon <-> metre conversions below.
_A = 6378137.0
_F = 1.0 / 298.257223563
_E2 = _F * (2.0 - _F)


def load_region_grid() -> dict:
    """Read config/region.yaml for the grid block (fallback-safe parser)."""
    text = REGION.read_text(encoding="utf-8")
    grid: dict[str, float] = {}
    section = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if not line.startswith((" ", "\t")):  # top-level key opens a block
            section = line.strip().rstrip(":")
            continue
        if section != "grid":
            continue
        key, _, value = line.strip().partition(":")
        try:
            grid[key.strip()] = float(value)
        except ValueError:
            pass
    if "tile_m" not in grid or "pack_tiles" not in grid:
        print(f"grid: cannot find grid.tile_m/grid.pack_tiles in {REGION}", file=sys.stderr)
        sys.exit(2)
    return grid


def metres_per_degree(mid_lat_deg: float) -> tuple[float, float]:
    """(m per degree of latitude, m per degree of longitude) at mid_lat_deg."""
    phi = math.radians(mid_lat_deg)
    sin2 = math.sin(phi) ** 2
    meridional = _A * (1.0 - _E2) / (1.0 - _E2 * sin2) ** 1.5
    prime_vertical = _A / (1.0 - _E2 * sin2) ** 0.5
    return meridional * math.pi / 180.0, prime_vertical * math.cos(phi) * math.pi / 180.0


def main() -> int:
    pilot, parser = load_pilot()
    b = pilot["bounds_wgs84"]
    west, east = float(b["west"]), float(b["east"])
    south, north = float(b["south"]), float(b["north"])

    grid = load_region_grid()
    pack_m = grid["tile_m"] * grid["pack_tiles"]
    mid_lat = (south + north) / 2.0
    m_lat, m_lon = metres_per_degree(mid_lat)

    height_m = (north - south) * m_lat
    width_m = (east - west) * m_lon
    rows = math.ceil(height_m / pack_m)
    cols = math.ceil(width_m / pack_m)
    cell_deg_lat = pack_m / m_lat
    cell_deg_lon = pack_m / m_lon

    print(f"grid: pilot parser={parser}")
    print(f"grid: box west {west} east {east} south {south} north {north}")
    print(f"grid: pack edge {pack_m:.0f} m (tile_m={grid['tile_m']:.0f} x pack_tiles={grid['pack_tiles']:.0f})")
    print(f"grid: width {width_m:.1f} m, height {height_m:.1f} m -> {cols} cols x {rows} rows")

    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["pack_id", "west", "south", "east", "north"])
        for row in range(rows):
            for col in range(cols):
                w.writerow([
                    f"P_{col}_{row}",
                    f"{west + col * cell_deg_lon:.7f}",
                    f"{south + row * cell_deg_lat:.7f}",
                    f"{west + (col + 1) * cell_deg_lon:.7f}",
                    f"{south + (row + 1) * cell_deg_lat:.7f}",
                ])
    print(f"grid: wrote {OUT} with {cols * rows} packs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
