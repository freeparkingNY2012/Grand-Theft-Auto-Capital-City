#!/usr/bin/env python3
"""Split the pilot box (config/pilot.yaml) into ~1 km pack cells.

Writes config/pack_grid.csv with columns pack_id,west,south,east,north.
Pack ids are P_<col>_<row> with col from the west edge and row from the
south edge, both 0-based.

Cell size/target: D-011 fixes the pilot at "4 km by 2 km ... (8 packs of
1 km)", and the backlog check requires 8 cells (4 wide, 2 tall). Cell counts
are therefore round(span_km) using the same rule-of-thumb conversions behind
D-011's 4 km x 2 km estimate: 111.0 km per degree of latitude and 75.0 km per
degree of longitude at the pilot latitude. For the pilot box that gives
0.0540 deg lon -> 4.05 km -> 4 cols and 0.0180 deg lat -> 2.00 km -> 2 rows;
each resulting cell is span/count on a side (about 1170 m x 995 m for the
pilot). Edges are linear in degrees between the box edges, so neighbouring
cells share exact edge values and the outer edges equal the box edges.

Reads pilot.yaml with PyYAML when available, else a small stdlib parser for
exactly the bounds_wgs84 shape (same fallback style as tools/check_pilot.py).
"""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "config" / "pilot.yaml"
OUT = ROOT / "config" / "pack_grid.csv"
KM_PER_DEG_LAT = 111.0
KM_PER_DEG_LON = 75.0  # rule-of-thumb at the pilot latitude; see docstring


def load_bounds():
    text = PILOT.read_text(encoding="utf-8")
    try:
        import yaml

        bounds = yaml.safe_load(text)["bounds_wgs84"]
        return {k: float(bounds[k]) for k in ("west", "east", "south", "north")}
    except ImportError:
        bounds = {}
        for key in ("west", "east", "south", "north"):
            m = re.search(rf"^\s+{key}:\s*(-?\d+(?:\.\d+)?)\s*$", text, re.M)
            if not m:
                raise ValueError(f"missing bounds_wgs84.{key} in {PILOT}")
            bounds[key] = float(m.group(1))
        return bounds


def cell_counts(bounds):
    width_km = (bounds["east"] - bounds["west"]) * KM_PER_DEG_LON
    height_km = (bounds["north"] - bounds["south"]) * KM_PER_DEG_LAT
    cols = max(1, round(width_km))
    rows = max(1, round(height_km))
    return cols, rows, width_km, height_km


def main():
    bounds = load_bounds()
    cols, rows, width_km, height_km = cell_counts(bounds)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["pack_id", "west", "south", "east", "north"])
        for row in range(rows):
            south = bounds["south"] + (bounds["north"] - bounds["south"]) * row / rows
            north = bounds["south"] + (bounds["north"] - bounds["south"]) * (row + 1) / rows
            for col in range(cols):
                west = bounds["west"] + (bounds["east"] - bounds["west"]) * col / cols
                east = bounds["west"] + (bounds["east"] - bounds["west"]) * (col + 1) / cols
                writer.writerow(
                    [f"P_{col}_{row}", f"{west:.7f}", f"{south:.7f}", f"{east:.7f}", f"{north:.7f}"]
                )
    print(f"pack grid: {cols}x{rows}={cols * rows} packs, box {width_km:.2f} km x {height_km:.2f} km -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
