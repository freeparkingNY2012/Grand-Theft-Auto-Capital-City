#!/usr/bin/env python3
"""Split the pilot box into 1 km pack cells and write config/pack_grid.csv.

Usage: python3 tools/pack/grid.py
Reads config/pilot.yaml (via tools/check_pilot.py's parser, so both the PyYAML
and the built-in fallback paths are the same code), converts the box corners to
UTM 18N metres (EPSG:32618, the CRS of config/region.yaml), and cuts the UTM
bounding box into 1000 m square cells. Cells at the east and north edges are
clipped to the box, so no cell extends past it.

Output: config/pack_grid.csv with columns pack_id,west,south,east,north (metres,
UTM 18N). Pack ids are P_<col>_<row>, counted from the south-west corner.
Prints the number of cells and exits 0.
"""

from __future__ import annotations

import csv
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from check_pilot import load_pilot  # noqa: E402

CELL_M = 1000.0
ZONE = 18
OUT = os.path.join(ROOT, "config", "pack_grid.csv")


def latlon_to_utm18n(lat: float, lon: float) -> tuple[float, float]:
    """WGS84 lat/lon (degrees) to UTM zone 18N easting/northing (metres).

    Standard transverse Mercator series (Snyder, USGS PP 1395). Accurate to well
    under a metre inside a few km of the central meridian, which is all the pilot
    needs.
    """
    a = 6378137.0
    f = 1 / 298.257223563
    k0 = 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    lon0 = math.radians(ZONE * 6 - 183)
    phi = math.radians(lat)
    lam = math.radians(lon)

    n = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = ep2 * math.cos(phi) ** 2
    aa = (lam - lon0) * math.cos(phi)
    m = a * (
        (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256) * phi
        - (3 * e2 / 8 + 3 * e2**2 / 32 + 45 * e2**3 / 1024) * math.sin(2 * phi)
        + (15 * e2**2 / 256 + 45 * e2**3 / 1024) * math.sin(4 * phi)
        - (35 * e2**3 / 3072) * math.sin(6 * phi)
    )
    easting = k0 * n * (
        aa
        + (1 - t + c) * aa**3 / 6
        + (5 - 18 * t + t**2 + 72 * c - 58 * ep2) * aa**5 / 120
    ) + 500000.0
    northing = k0 * (
        m
        + n
        * math.tan(phi)
        * (
            aa**2 / 2
            + (5 - t + 9 * c + 4 * c**2) * aa**4 / 24
            + (61 - 58 * t + t**2 + 600 * c - 330 * ep2) * aa**6 / 720
        )
    )
    return easting, northing


def _clip(subject: list[tuple[float, float]], clip: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Sutherland-Hodgman: clip polygon `subject` by convex, counter-clockwise `clip`."""
    out = subject
    for i in range(len(clip)):
        ax, ay = clip[i]
        bx, by = clip[(i + 1) % len(clip)]

        def inside(p: tuple[float, float]) -> bool:
            return (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= 0

        def cross(p: tuple[float, float], q: tuple[float, float]) -> tuple[float, float]:
            x1, y1 = p
            x2, y2 = q
            dx1, dy1 = x2 - x1, y2 - y1
            dx2, dy2 = bx - ax, by - ay
            denom = dx1 * dy2 - dy1 * dx2
            t = ((ax - x1) * dy2 - (ay - y1) * dx2) / denom
            return (x1 + t * dx1, y1 + t * dy1)

        inp, out = out, []
        if not inp:
            break
        prev = inp[-1]
        for cur in inp:
            if inside(cur):
                if not inside(prev):
                    out.append(cross(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(cross(prev, cur))
            prev = cur
    return out


def _area(poly: list[tuple[float, float]]) -> float:
    return 0.5 * sum(
        poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
        for i in range(len(poly))
    )


def build_cells(west: float, south: float, east: float, north: float) -> list[dict]:
    """Return the 1 km cells that overlap the box, in UTM metres.

    The box is a quadrilateral in UTM (the UTM grid is rotated against lat/lon
    lines by the grid convergence, about 1.3 degrees at this longitude). Cells
    are cut on the UTM grid over the quadrilateral's bounding box; a cell is kept
    only if it overlaps the quadrilateral. Each kept cell is written as its
    axis-aligned rectangle.
    """
    sw = latlon_to_utm18n(south, west)
    se = latlon_to_utm18n(south, east)
    ne = latlon_to_utm18n(north, east)
    nw = latlon_to_utm18n(north, west)
    quad = [sw, se, ne, nw]
    if _area(quad) < 0:  # clipper needs counter-clockwise
        quad.reverse()

    xs = [x for x, _ in quad]
    ys = [y for _, y in quad]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cols = math.ceil((x1 - x0) / CELL_M)
    rows = math.ceil((y1 - y0) / CELL_M)
    cells = []
    for col in range(cols):
        for row in range(rows):
            cx0, cy0 = x0 + col * CELL_M, y0 + row * CELL_M
            cell = [(cx0, cy0), (cx0 + CELL_M, cy0), (cx0 + CELL_M, cy0 + CELL_M), (cx0, cy0 + CELL_M)]
            overlap = _clip(cell, quad)
            if len(overlap) < 3 or abs(_area(overlap)) < 1.0:  # under 1 m^2 counts as touching only
                continue
            cells.append(
                {
                    "pack_id": f"P_{col}_{row}",
                    "west": cx0,
                    "south": cy0,
                    "east": cx0 + CELL_M,
                    "north": cy0 + CELL_M,
                }
            )
    return cells


def main() -> int:
    pilot, parser = load_pilot()
    b = pilot["bounds_wgs84"]
    cells = build_cells(float(b["west"]), float(b["south"]), float(b["east"]), float(b["north"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pack_id", "west", "south", "east", "north"])
        for c in cells:
            w.writerow([c["pack_id"], f"{c['west']:.2f}", f"{c['south']:.2f}", f"{c['east']:.2f}", f"{c['north']:.2f}"])
    print(f"pack_grid: parser={parser} cells={len(cells)} -> {os.path.relpath(OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
