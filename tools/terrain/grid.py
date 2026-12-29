#!/usr/bin/env python3
"""Cut the pilot box into terrain tiles and write config/terrain_grid.csv.

Tiles are square on the ground (512 m, docs/tech/TERRAIN.md) and equal in
degrees inside the CSV, which is what the CSV stores; the metre sizes are
printed below so a reader can see how far a cell is from a true square.

Output columns: tile_id,west,south,east,north
Tile ids: T_<col>_<row>, col 0 = west edge, row 0 = south edge.

Usage: python3 tools/terrain/grid.py [--tile-m 512] [--out config/terrain_grid.csv]
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "config" / "pilot.yaml"

TILE_M = 512.0
M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON_AT_EQUATOR = 111320.0


def read_bounds(path: Path):
    """Return (west, east, south, north) from config/pilot.yaml."""
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        bounds = (yaml.safe_load(text) or {}).get("bounds_wgs84") or {}
        return tuple(float(bounds[k]) for k in ("west", "east", "south", "north"))
    except ImportError:
        pass
    # Stdlib fallback: the four numbers under the bounds_wgs84 key.
    block = re.search(r"^bounds_wgs84:\s*$(.*?)(?=^\S|\Z)", text, re.M | re.S)
    if not block:
        raise SystemExit(f"no bounds_wgs84 block in {path}")
    values = {}
    for key, number in re.findall(r"^\s+([a-z]+):\s*(-?\d+(?:\.\d+)?)", block.group(1), re.M):
        values[key] = float(number)
    missing = [k for k in ("west", "east", "south", "north") if k not in values]
    if missing:
        raise SystemExit(f"bounds_wgs84 in {path} is missing: {', '.join(missing)}")
    return values["west"], values["east"], values["south"], values["north"]


def box_size_m(bounds):
    """Width and height of the box in metres, measured at the box's mid latitude."""
    west, east, south, north = bounds
    lat_mid = (south + north) / 2.0
    width_m = (east - west) * M_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat_mid))
    height_m = (north - south) * M_PER_DEG_LAT
    return width_m, height_m


def build_grid(bounds, tile_m: float = TILE_M):
    """Return (cells, cols, rows); one cell is (id, west, south, east, north)."""
    west, east, south, north = bounds
    if not (west < east and south < north):
        raise SystemExit(f"pilot box is not a box: {bounds}")
    width_m, height_m = box_size_m(bounds)
    cols = max(1, math.ceil(width_m / tile_m))
    rows = max(1, math.ceil(height_m / tile_m))
    dlon = (east - west) / cols
    dlat = (north - south) / rows
    cells = []
    for row in range(rows):
        for col in range(cols):
            c_west = west + col * dlon
            c_east = c_west + dlon
            c_south = south + row * dlat
            c_north = c_south + dlat
            cells.append((f"T_{col}_{row}", c_west, c_south, c_east, c_north))
    return cells, cols, rows, dlon, dlat


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tile-m", type=float, default=TILE_M, help="tile size on the ground (default 512)")
    ap.add_argument("--out", default=str(ROOT / "config" / "terrain_grid.csv"))
    ap.add_argument("--pilot", default=str(PILOT))
    args = ap.parse_args(argv)

    bounds = read_bounds(Path(args.pilot))
    cells, cols, rows, dlon, dlat = build_grid(bounds, args.tile_m)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = ["tile_id,west,south,east,north"]
    for tile_id, w, s, e, n in cells:
        lines.append(f"{tile_id},{w:.6f},{s:.6f},{e:.6f},{n:.6f}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    width_m, height_m = box_size_m(bounds)
    lat_mid = (bounds[2] + bounds[3]) / 2.0
    cell_w_m = dlon * M_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat_mid))
    cell_h_m = dlat * M_PER_DEG_LAT
    print(
        f"pilot box {width_m / 1000:.2f} km x {height_m / 1000:.2f} km at {args.tile_m:.0f} m tiles -> "
        f"{cols} x {rows} = {len(cells)} tiles, cell {cell_w_m:.1f} m x {cell_h_m:.1f} m"
    )
    print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out} ({len(cells)} tiles + header)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
