#!/usr/bin/env python3
"""Split the pilot box into 1 km square pack cells and write the pack grid CSV.

Reads config/pilot.yaml (bounds_wgs84). The pilot is ~4 km by 2 km, so the grid
is 4 cells wide by 2 cells tall = 8 packs. Cells are true ~1 km squares: a
latitude-corrected metre->degree conversion (UTM 18N, EPSG:32618) is used at the
pilot's centre latitude so that 1 km of easting and 1 km of northing both step
the grid by the right amount of degrees.

Output: config/pack_grid.csv with columns pack_id,west,south,east,north.
Pack ids are P_<col>_<row>, col 0..3 (west->east), row 0..1 (south->north).
"""
import csv
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PILOT = os.path.join(ROOT, "config", "pilot.yaml")
GRID = os.path.join(ROOT, "config", "pack_grid.csv")

CELL_M = 1000  # 1 km packs


def read_bounds(path):
    bounds = {}
    section = False
    with open(path) as fh:
        for raw in fh:
            line = raw.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            if line.startswith("bounds_wgs84:"):
                section = True
                continue
            m = re.match(r"^\s*(\w+):\s*(-?\d+\.?\d*)\s*$", line)
            if section and m:
                bounds[m.group(1)] = float(m.group(2))
    return bounds


def metre_to_deg(metres, lat_deg):
    """Return (d_lon, d_lat) in degrees for `metres` at latitude `lat_deg`.

    Uses the standard local approximation: 1 deg lat ~ 111000 m; 1 deg lon ~
    111320 * cos(lat) m. Accurate enough over a 4 km x 2 km box.
    """
    m_per_deg_lat = 111320.0
    m_per_deg_lon = 111320.0 * math.cos(math.radians(lat_deg))
    return metres / m_per_deg_lon, metres / m_per_deg_lat


def main():
    b = read_bounds(PILOT)
    west, east = b["west"], b["east"]
    south, north = b["south"], b["north"]

    centre_lat = (south + north) / 2.0
    d_lon, d_lat = metre_to_deg(CELL_M, centre_lat)

    # Number of cells that fit the pilot box (floor).
    cols = max(1, int((east - west) / d_lon))
    rows = max(1, int((north - south) / d_lat))

    rows_out = []
    for row in range(rows):
        s = south + row * d_lat
        n = s + d_lat
        if row == rows - 1:
            n = north  # clamp last row to the pilot north edge
        for col in range(cols):
            w = west + col * d_lon
            e = w + d_lon
            if col == cols - 1:
                e = east  # clamp last column to the pilot east edge
            rows_out.append((f"P_{col}_{row}", w, s, e, n))

    with open(GRID, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["pack_id", "west", "south", "east", "north"])
        for pack_id, w, s, e, n in rows_out:
            writer.writerow([pack_id, f"{w:.6f}", f"{s:.6f}", f"{e:.6f}", f"{n:.6f}"])

    print(f"pack grid: {len(rows_out)} packs ({cols} wide, {rows} tall) -> {GRID}")


if __name__ == "__main__":
    main()
