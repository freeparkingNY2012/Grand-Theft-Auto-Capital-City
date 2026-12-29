#!/usr/bin/env python3
"""Split config/pilot.yaml into 1 km pack cells and write config/pack_grid.csv.

The pilot box is given in WGS84 lon/lat. Packs are 1 km squares in EPSG:32618
(UTM zone 18N) metres, so this script projects the box corners to UTM, splits
the bounding box into 1 km cells, and writes a CSV:

    pack_id,west,south,east,north

Pack ids look like P_<col>_<row>, col 0 is the westernmost cell, row 0 the
southernmost. Bounds are in EPSG:32618 metres, matching docs/tech/DCP1.md.

Standard library only (math, csv, re). PyYAML is used if present, otherwise a
small parser reads the four bounds_wgs84 numbers from the file.
"""
import csv
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PILOT = os.path.join(ROOT, "config", "pilot.yaml")
OUT = os.path.join(ROOT, "config", "pack_grid.csv")
CELL = 1000.0  # 1 km

# WGS84 ellipsoid
A = 6378137.0
F = 1 / 298.257223563
E2 = F * (2 - F)                 # first eccentricity squared
EP2 = E2 / (1 - E2)              # second eccentricity squared
K0 = 0.9996                       # UTM scale factor
LON0 = math.radians(-75.0)       # UTM zone 18N central meridian
FE = 500000.0                     # false easting
FN = 0.0                          # false northing (north hemisphere)


def utm_forward(lat_deg, lon_deg):
    """WGS84 -> EPSG:32618 (UTM 18N) easting, northing in metres."""
    phi = math.radians(lat_deg)
    lam = math.radians(lon_deg)
    n = A / math.sqrt(1 - E2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = EP2 * math.cos(phi) ** 2
    a = math.cos(phi) * (lam - LON0)
    m = A * (
        (1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256) * phi
        - (3 * E2 / 8 + 3 * E2 ** 2 / 32 + 45 * E2 ** 3 / 1024) * math.sin(2 * phi)
        + (15 * E2 ** 2 / 256 + 45 * E2 ** 3 / 1024) * math.sin(4 * phi)
        - (35 * E2 ** 3 / 3072) * math.sin(6 * phi)
    )
    easting = FE + K0 * n * (
        a + (1 - t + c) * a ** 3 / 6
        + (5 - 18 * t + t ** 2 + 72 * c - 58 * EP2) * a ** 5 / 120
    )
    northing = FN + K0 * (
        m + n * t * a ** 2 / 2
        + n * (5 - t + 9 * c + 4 * c ** 2) * a ** 4 / 24
        + n * (61 - 58 * t + t ** 2 + 600 * c - 330 * EP2) * a ** 6 / 720
    )
    return easting, northing


def read_bounds(path):
    """Return (west, south, east, north) WGS84 from pilot.yaml."""
    with open(path) as fh:
        text = fh.read()
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text)
        b = data["bounds_wgs84"]
        return (float(b["west"]), float(b["south"]),
                float(b["east"]), float(b["north"]))
    except Exception:
        # Fallback: pull the four numbers out of the bounds_wgs84 block.
        m = re.search(
            r"bounds_wgs84:\s*\n"
            r"\s*west:\s*(-?[\d.]+)\s*\n"
            r"\s*east:\s*(-?[\d.]+)\s*\n"
            r"\s*south:\s*(-?[\d.]+)\s*\n"
            r"\s*north:\s*(-?[\d.]+)",
            text,
        )
        if not m:
            print("grid: could not parse bounds_wgs84 from", path, file=sys.stderr)
            sys.exit(1)
        return (float(m.group(1)), float(m.group(3)),
                float(m.group(2)), float(m.group(4)))


def main():
    west, south, east, north = read_bounds(PILOT)
    # Project the south-west corner (grid origin) and the two edges that
    # define the box's extent: the south edge (east-west) and the west edge
    # (north-south). Measuring along the box's own edges, not the bounding
    # box of all four corners, avoids the UTM shear that would inflate the
    # north-south extent and add a spurious row.
    sw = utm_forward(south, west)
    se = utm_forward(south, east)
    nw = utm_forward(north, west)

    min_e, min_n = sw
    ew_extent = se[0] - sw[0]   # east-west extent along the south edge
    ns_extent = nw[1] - sw[1]   # north-south extent along the west edge

    cols = int(math.ceil(ew_extent / CELL))
    rows = int(math.ceil(ns_extent / CELL))

    rows_out = []
    for row in range(rows):
        for col in range(cols):
            w = min_e + col * CELL
            s = min_n + row * CELL
            rows_out.append((f"P_{col}_{row}",
                             round(w, 3), round(s, 3),
                             round(w + CELL, 3), round(s + CELL, 3)))

    with open(OUT, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["pack_id", "west", "south", "east", "north"])
        writer.writerows(rows_out)

    print(f"grid: {len(rows_out)} packs ({cols} wide x {rows} tall) "
          f"-> {OUT}")


if __name__ == "__main__":
    main()
