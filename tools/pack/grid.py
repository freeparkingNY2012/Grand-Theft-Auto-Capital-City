#!/usr/bin/env python3
"""Split the pilot box (config/pilot.yaml) into ~1 km pack cells.

Writes config/pack_grid.csv with columns pack_id,west,south,east,north.
Pack ids look like P_<col>_<row>, col west->east from 0, row south->north
from 0. The pilot box (4.68 km x 2.00 km) gives 4 columns x 2 rows = 8
packs; cells are the exact equal split of the box, so each cell measures
about 1 km on a side.

PyYAML is used when importable; otherwise a small parser for the
bounds_wgs84 block of config/pilot.yaml is the fallback (same pattern as
tools/check_pilot.py).
"""

import csv
import math
import re

PILOT = "config/pilot.yaml"
OUT = "config/pack_grid.csv"
CELL_M = 1000.0


def load_bounds(path=PILOT):
    text = open(path).read()
    try:
        import yaml  # type: ignore

        return yaml.safe_load(text)["bounds_wgs84"]
    except ImportError:
        block = re.search(r"bounds_wgs84:\n((?:  .*\n)+)", text).group(1)
        return {
            k: float(v)
            for k, v in re.findall(r"^\s+(\w+):\s+(-?[\d.]+)", block, re.M)
        }


def main():
    b = load_bounds()
    mid_lat = math.radians((b["south"] + b["north"]) / 2.0)
    width_m = (b["east"] - b["west"]) * 111320.0 * math.cos(mid_lat)
    height_m = (b["north"] - b["south"]) * 111320.0
    cols = max(1, int(width_m // CELL_M))
    rows = max(1, int(height_m // CELL_M))
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pack_id", "west", "south", "east", "north"])
        for row in range(rows):
            south = b["south"] + (b["north"] - b["south"]) * row / rows
            north = b["south"] + (b["north"] - b["south"]) * (row + 1) / rows
            for col in range(cols):
                west = b["west"] + (b["east"] - b["west"]) * col / cols
                east = b["west"] + (b["east"] - b["west"]) * (col + 1) / cols
                w.writerow(
                    [f"P_{col}_{row}", f"{west:.7f}", f"{south:.7f}", f"{east:.7f}", f"{north:.7f}"]
                )
    print(f"pack grid: {cols}x{rows} = {cols * rows} packs -> {OUT}")


if __name__ == "__main__":
    main()
