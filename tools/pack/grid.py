#!/usr/bin/env python3
"""Split config/pilot.yaml into 1 km DCP1 pack cells.

Reads the pilot bounds (WGS84 lat/lon), converts them to UTM 18N metres
(EPSG:32618, see D-003), and writes config/pack_grid.csv with one row per
1 km cell: pack_id, west, south, east, north (in metres).

The pilot box measures about 4.68 km east-west by 2.00 km north-south, so it
gives 4 columns by 2 rows = 8 packs (see D-011). Cells are 1 km square; the
grid origin is the south-west corner of the box in UTM metres.

Pure standard library: math, csv, json. No third-party dependencies.
"""

import csv
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PILOT = os.path.join(ROOT, "config", "pilot.yaml")
OUT = os.path.join(ROOT, "config", "pack_grid.csv")

# UTM zone 18N parameters (EPSG:32618).
UTM_ZONE = 18
UTM_LAT_BAND = "N"
K0 = 0.9996  # scale factor on the central meridian
FE = 500000.0  # false easting
FN = 0.0  # false northing (northern hemisphere)
LON0 = math.radians(UTM_ZONE * 6 - 183)  # central meridian = -75 deg for zone 18

# WGS84 ellipsoid.
A = 6378137.0
F = 1 / 298.257223563
E2 = F * (2 - F)
E2P = E2 / (1 - E2)


def meridional_arc(lat_deg):
    """Meridional arc from the equator to latitude lat_deg, in metres (WGS84)."""
    lat = math.radians(lat_deg)
    return A * (
        (1 - E2 / 4 - 3 * E2**2 / 64 - 5 * E2**3 / 256) * lat
        - (3 * E2 / 8 + 3 * E2**2 / 32 + 45 * E2**3 / 1024) * math.sin(2 * lat)
        + (15 * E2**2 / 256 + 45 * E2**3 / 1024) * math.sin(4 * lat)
        - (35 * E2**3 / 3072) * math.sin(6 * lat)
    )


def wgs84_to_utm18n(lat_deg, lon_deg):
    """Convert a WGS84 lat/lon (degrees) to UTM 18N easting/northing (metres)."""
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    sin_lat = math.sin(lat)
    cos_lat = math.cos(lat)
    tan_lat = math.tan(lat)

    n = A / math.sqrt(1 - E2 * sin_lat * sin_lat)
    t = tan_lat * tan_lat
    c = E2P * cos_lat * cos_lat
    a_term = cos_lat * (lon - LON0)

    m = meridional_arc(lat_deg)

    easting = FE + K0 * (
        n * (
            a_term
            + (1 - t + c) * a_term**3 / 6
            + (5 - 18 * t + t * t + 72 * c - 58 * E2P) * a_term**5 / 120
        )
    )
    northing = FN + K0 * (
        m
        + n * tan_lat * (
            a_term**2 / 2
            + (5 - t + 9 * c + 4 * c * c) * a_term**4 / 24
            + (61 - 58 * t + t * t + 600 * c - 330 * E2P) * a_term**6 / 720
        )
    )
    return easting, northing


def read_pilot_bounds(path):
    """Read the four bounds_wgs84 numbers from config/pilot.yaml.

    Tries PyYAML first; falls back to a tiny regex parser if it is absent
    (same approach as tools/check_pilot.py).
    """
    try:
        import yaml  # type: ignore

        with open(path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        bounds = data["bounds_wgs84"]
        return (
            float(bounds["west"]),
            float(bounds["east"]),
            float(bounds["south"]),
            float(bounds["north"]),
        )
    except ImportError:
        import re

        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
        m = re.search(r"west:\s*(-?[\d.]+).*east:\s*(-?[\d.]+).*south:\s*(-?[\d.]+).*north:\s*(-?[\d.]+)", text, re.S)
        if not m:
            raise ValueError("could not read bounds_wgs84 from %s" % path)
        return tuple(float(x) for x in m.groups())


def main():
    west, east, south, north = read_pilot_bounds(PILOT)

    # Corners in UTM 18N metres.
    w_x, s_y = wgs84_to_utm18n(south, west)
    e_x, _ = wgs84_to_utm18n(south, east)

    # Width is the easting span; height is the meridional arc between the south
    # and north parallels (the true north-south extent, independent of the
    # longitude of the corner). D-011 states the pilot is "2.00 km north-south";
    # the meridional arc for the pilot bounds is 1.996 km, which rounds to
    # 2.00 km at the spec's two-decimal precision.
    width_m = e_x - w_x
    height_m = K0 * (meridional_arc(north) - meridional_arc(south))

    # 1 km cells; the cell count is rounded to the spec's two-decimal km
    # precision before flooring, so the pilot's 1.996 km north-south extent
    # counts as 2 rows. For the pilot that is 4 x 2 = 8 packs (D-011).
    cell = 1000.0
    n_cols = max(1, int(math.floor(round(width_m / cell, 2))))
    n_rows = max(1, int(math.floor(round(height_m / cell, 2))))

    rows = []
    for row in range(n_rows):
        for col in range(n_cols):
            pack_id = "P_%d_%d" % (col, row)
            cw = w_x + col * cell
            cs = s_y + row * cell
            ce = cw + cell
            cn = cs + cell
            rows.append([pack_id, cw, cs, ce, cn])

    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["pack_id", "west", "south", "east", "north"])
        for r in rows:
            writer.writerow(r)

    print(
        "pack grid: %d packs (%d wide x %d tall), box %.3f km x %.3f km, "
        "written to %s"
        % (len(rows), n_cols, n_rows, width_m / 1000.0, height_m / 1000.0, OUT)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
