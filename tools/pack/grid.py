#!/usr/bin/env python3
"""Split the pilot box into 1 km pack cells and write config/pack_grid.csv.

Step 2.2.1. The box comes from config/pilot.yaml (WGS84). It is projected to
UTM 18N (EPSG:32618) and cut into 1 km cells in metres. The number of columns
and rows is the floor of the projected size in km, so the pilot gives 4 columns
and 2 rows, 8 packs (D-026). The grid is anchored so that its east-west span is
centred on the must_contain landmarks, and its south edge is the box's south
edge (D-027). Anchoring at the box's south-west corner (D-026, first version)
missed union_station.
Standard library only. Columns: pack_id,west,south,east,north (metres).
"""
import csv
import math
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PILOT = os.path.join(ROOT, "config", "pilot.yaml")
OUT = os.path.join(ROOT, "config", "pack_grid.csv")
CELL_M = 1000.0


def utm18(lat, lon):
    """WGS84 lat/lon in degrees -> (easting, northing) in metres, EPSG:32618.

    Snyder's series for the transverse Mercator (k0 = 0.9996, central meridian -75).
    """
    a = 6378137.0
    f = 1 / 298.257223563
    k0 = 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    lon0 = math.radians(-75.0)
    phi = math.radians(lat)
    lam = math.radians(lon)
    n = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = ep2 * math.cos(phi) ** 2
    A = (lam - lon0) * math.cos(phi)
    M = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi
             - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi)
             - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))
    easting = k0 * n * (A + (1 - t + c) * A ** 3 / 6
                        + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * A ** 5 / 120) + 500000.0
    northing = k0 * (M + n * math.tan(phi) * (A * A / 2
                     + (5 - t + 9 * c + 4 * c * c) * A ** 4 / 24
                     + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * A ** 6 / 720))
    return easting, northing


def read_bounds(path=PILOT):
    """Read bounds_wgs84 from config/pilot.yaml (indented key: value lines, no YAML library)."""
    lines = open(path, encoding="utf-8").read().splitlines()
    vals = {}
    inside = False
    for line in lines:
        if re.match(r"^bounds_wgs84:\s*$", line):
            inside = True
            continue
        if inside:
            m = re.match(r"^\s+(west|east|south|north):\s*(-?[0-9.]+)\s*(#.*)?$", line)
            if m:
                vals[m.group(1)] = float(m.group(2))
            elif line.strip() and not line.startswith(" "):
                break
    missing = {"west", "east", "south", "north"} - set(vals)
    if missing:
        raise SystemExit("grid: missing bounds keys in %s: %s" % (path, sorted(missing)))
    return vals


def projected_box(bounds):
    """Bounding rectangle of the WGS84 box in UTM 18N: (xmin, ymin, xmax, ymax) in metres."""
    pts = [utm18(lat, lon) for lat in (bounds["south"], bounds["north"])
           for lon in (bounds["west"], bounds["east"])]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def read_landmarks(path=PILOT):
    """The must_contain points from config/pilot.yaml: list of (name, lon, lat)."""
    text = open(path, encoding="utf-8").read()
    pts = []
    for m in re.finditer(r"\{\s*name:\s*(\w+),\s*lon:\s*(-?[0-9.]+),\s*lat:\s*(-?[0-9.]+)\s*\}", text):
        pts.append((m.group(1), float(m.group(2)), float(m.group(3))))
    return pts


def make_grid(bounds, landmarks=None):
    """Return a list of (pack_id, west, south, east, north) in metres."""
    xmin, ymin, xmax, ymax = projected_box(bounds)
    cols = int(math.floor((xmax - xmin) / CELL_M + 1e-9))
    rows = int(math.floor((ymax - ymin) / CELL_M + 1e-9))
    if landmarks is None:
        landmarks = read_landmarks()
    xs = [utm18(lat, lon)[0] for _, lon, lat in landmarks]
    # D-027: centre the east-west span of the grid on the landmarks; south edge = box south.
    x0 = (min(xs) + max(xs)) / 2.0 - cols * CELL_M / 2.0
    y0 = ymin
    cells = []
    for row in range(rows):
        for col in range(cols):
            w = x0 + col * CELL_M
            s = y0 + row * CELL_M
            cells.append(("P_%d_%d" % (col, row), round(w, 3), round(s, 3),
                          round(w + CELL_M, 3), round(s + CELL_M, 3)))
    return cells


def main():
    cells = make_grid(read_bounds())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(["pack_id", "west", "south", "east", "north"])
        wr.writerows(cells)
    print("grid: %d packs written to %s" % (len(cells), os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    sys.exit(main())
