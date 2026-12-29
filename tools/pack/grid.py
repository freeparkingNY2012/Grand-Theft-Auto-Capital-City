#!/usr/bin/env python3
"""Cut the pilot box into pack cells and write config/pack_grid.csv.

Step 2.2.1. One row per pack: `pack_id,west,south,east,north`, the cell's edges in
WGS84 degrees, `P_<col>_<row>` as the id (col 0 is the west edge, row 0 is the
south edge).

Cell size: see D-016. The box is 4.679 km x 1.990 km, so a strict 1 km grid would
give 10 cells with a ragged east column, while D-011 and step 2.2.1's Check both
say 8. The rule here is "cut each axis into the fewest equal cells that keep every
cell at or under --max-cell-km", which gives 4 x 2 = 8 cells of 1.170 x 0.995 km
for this box. The CSV stores the real edges, so nothing downstream depends on the
cells being 1 km.

Usage:
  python3 tools/pack/grid.py                    # writes config/pack_grid.csv
  python3 tools/pack/grid.py --print            # writes it and prints the table
  python3 tools/pack/grid.py --box other.yaml --out other.csv
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from check_pilot import load_pilot  # noqa: E402  (dependency-free fallback parser)

KM_PER_DEG_LAT = 110.574
KM_PER_DEG_LON_AT_EQUATOR = 111.320


def span_km(bounds: dict) -> tuple[float, float]:
    """Width and height of the box in kilometres at its middle latitude."""
    west, east = float(bounds["west"]), float(bounds["east"])
    south, north = float(bounds["south"]), float(bounds["north"])
    mid_lat = math.radians((south + north) / 2.0)
    return ((east - west) * KM_PER_DEG_LON_AT_EQUATOR * math.cos(mid_lat),
            (north - south) * KM_PER_DEG_LAT)


def axis_cells(span: float, max_cell_km: float) -> int:
    """Fewest equal cells that keep every cell at or under max_cell_km."""
    return max(1, int(math.ceil(span / max_cell_km - 1e-9)))


def build_grid(bounds: dict, max_cell_km: float = 1.25,
               cols: int | None = None, rows: int | None = None):
    """Return a list of cells: dicts with pack_id, col, row and WGS84 edges."""
    west, east = float(bounds["west"]), float(bounds["east"])
    south, north = float(bounds["south"]), float(bounds["north"])
    width_km, height_km = span_km(bounds)
    cols = cols or axis_cells(width_km, max_cell_km)
    rows = rows or axis_cells(height_km, max_cell_km)
    d_lon = (east - west) / cols
    d_lat = (north - south) / rows
    cells = []
    for col in range(cols):
        for row in range(rows):
            cells.append({
                "pack_id": f"P_{col}_{row}",
                "col": col,
                "row": row,
                "west": round(west + col * d_lon, 7),
                "south": round(south + row * d_lat, 7),
                "east": round(west + (col + 1) * d_lon, 7),
                "north": round(south + (row + 1) * d_lat, 7),
            })
    return cells, (cols, rows)


def write_csv(path: Path, cells) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["pack_id,west,south,east,north"]
    for c in cells:
        lines.append(f"{c['pack_id']},{c['west']:.7f},{c['south']:.7f},"
                     f"{c['east']:.7f},{c['north']:.7f}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_csv(path: Path):
    """Read the grid back. Used by the packer and by tests."""
    rows = []
    text = path.read_text(encoding="utf-8")
    lines = [ln for ln in text.split("\n") if ln.strip()]
    if not lines or not lines[0].startswith("pack_id,"):
        raise SystemExit(f"grid: {path} has no pack_id header")
    for line in lines[1:]:
        pack_id, west, south, east, north = line.split(",")
        rows.append({"pack_id": pack_id, "west": float(west), "south": float(south),
                     "east": float(east), "north": float(north)})
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--box", default=str(ROOT / "config/pilot.yaml"))
    parser.add_argument("--out", default=str(ROOT / "config/pack_grid.csv"))
    parser.add_argument("--max-cell-km", type=float, default=1.25)
    parser.add_argument("--cols", type=int, default=None,
                        help="override the column count (default: fewest cells under --max-cell-km)")
    parser.add_argument("--rows", type=int, default=None)
    parser.add_argument("--print", action="store_true", help="print the table")
    args = parser.parse_args(argv)

    pilot, parser_name = load_pilot(args.box)
    bounds = pilot["bounds_wgs84"]
    width_km, height_km = span_km(bounds)
    cells, (cols, rows) = build_grid(bounds, args.max_cell_km, args.cols, args.rows)
    out = Path(args.out)
    write_csv(out, cells)

    print(f"grid: box parser={parser_name} box {width_km:.3f} km x {height_km:.3f} km")
    print(f"grid: {cols} columns x {rows} rows = {len(cells)} packs, "
          f"cell {width_km / cols:.3f} km x {height_km / rows:.3f} km")
    if args.print:
        for c in cells:
            print(f"  {c['pack_id']}  {c['west']:.4f},{c['south']:.4f} -> "
                  f"{c['east']:.4f},{c['north']:.4f}")
    print(f"grid: wrote {out} ({len(cells)} packs + header)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
