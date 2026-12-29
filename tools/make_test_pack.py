#!/usr/bin/env python3
"""Build synthetic clean map data for the pilot box (D-016).

The real DC extract is not available in this sandbox (1.2.2 runs on a
runner). This script writes synthetic roads.geojson and buildings.geojson
into data/clean/ so the fusion and pack pipeline (3.2, 3.3, 3.4, 4.1) can be
developed and tested. The data is synthetic: coordinates are placed on a
grid inside config/pilot.yaml, tagged with src=OSM/PROC so the fusion
fallbacks are exercised.

Standard library only.
"""
import csv
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))
import grid  # noqa: E402  (reuse the UTM projection)

CLEAN = os.path.join(ROOT, "data", "clean")


def read_pilot_bounds_utm():
    """Return (min_e, min_n, max_e, max_n) in EPSG:32618 for the pilot box."""
    west, south, east, north = grid.read_bounds(grid.PILOT)
    sw = grid.utm_forward(south, west)
    se = grid.utm_forward(south, east)
    nw = grid.utm_forward(north, west)
    min_e = sw[0]
    max_e = se[0]
    min_n = sw[1]
    max_n = nw[1]
    return min_e, min_n, max_e, max_n


def make_roads(min_e, min_n, max_e, max_n):
    """Synthetic roads: a grid of east-west and north-south lines."""
    roads = []
    rid = 1
    # East-west roads every 250 m.
    y = min_n + 100
    while y < max_n:
        for x in range(int(min_e) + 100, int(max_e), 250):
            roads.append({
                "type": "Feature",
                "geometry": {"type": "LineString",
                             "coordinates": [[x, y], [x + 200, y]]},
                "properties": {
                    "id": rid, "highway": "residential",
                    "name": f"EW {rid}", "lanes": 2,
                    "oneway": False, "maxspeed": 13.0,
                    "width": 6.0, "src": "OSM",
                },
            })
            rid += 1
        y += 250
    # A few roads with no lanes (to exercise the fallback).
    for x in range(int(min_e) + 100, int(max_e), 500):
        roads.append({
            "type": "Feature",
            "geometry": {"type": "LineString",
                         "coordinates": [[x, min_n + 50], [x, min_n + 200]]},
            "properties": {
                "id": rid, "highway": "secondary",
                "name": f"NS {rid}", "oneway": True,
                "maxspeed": 20.0, "width": 8.0, "src": "OSM",
                # no lanes -> fallback
            },
        })
        rid += 1
    return roads


def make_buildings(min_e, min_n, max_e, max_n):
    """Synthetic buildings: a grid of small squares."""
    buildings = []
    bid = 1
    x = min_e + 150
    while x < max_e - 50:
        y = min_n + 150
        while y < max_n - 50:
            has_height = (bid % 3 != 0)  # some have no height (fallback)
            props = {
                "id": bid, "name": f"B{bid}", "src": "OSM",
            }
            if has_height:
                props["height"] = 10.0 + (bid % 5) * 3.0
                props["building:levels"] = int(props["height"] / 3.2)
            buildings.append({
                "type": "Feature",
                "geometry": {"type": "Polygon",
                             "coordinates": [[
                                 [x, y], [x + 40, y], [x + 40, y + 40],
                                 [x, y + 40], [x, y]]]},
                "properties": props,
            })
            bid += 1
            y += 80
        x += 80
    return buildings


def main():
    os.makedirs(CLEAN, exist_ok=True)
    min_e, min_n, max_e, max_n = read_pilot_bounds_utm()
    roads = make_roads(min_e, min_n, max_e, max_n)
    buildings = make_buildings(min_e, min_n, max_e, max_n)
    with open(os.path.join(CLEAN, "roads.geojson"), "w") as fh:
        json.dump({"type": "FeatureCollection", "features": roads}, fh)
    with open(os.path.join(CLEAN, "buildings.geojson"), "w") as fh:
        json.dump({"type": "FeatureCollection", "features": buildings}, fh)
    print(f"synthetic data: {len(roads)} roads, {len(buildings)} buildings "
          f"-> {CLEAN}")


if __name__ == "__main__":
    main()
