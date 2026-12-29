#!/usr/bin/env python3
"""Make labelled synthetic test data (D-016). NOT pilot data.

Two outputs, both deterministic (fixed seed):
  --clean-data  data/clean/roads.geojson + buildings.geojson: synthetic
                features inside config/pilot.yaml, shaped exactly like the
                real pipeline output of tools/data/extract_pilot.py.
                Some features deliberately lack lanes/oneway/maxspeed/
                height/levels so fusion fallbacks get exercised.
  --test-pack   out/packs/test/test_pack.dcp1: a fixed 3-record DCP1 pack
                (2 roads, 1 building) for the Godot reader tests
                (steps 2.5.2, 2.6.1).

Default (no flag) does both. Run from the repo root.
"""

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pack"))
import dcp1  # noqa: E402

WEST, EAST, SOUTH, NORTH = -77.0530, -76.9990, 38.8830, 38.9010
SEED = 20261229

TEST_PACK_RECORDS = [
    {"type": "road", "id": 1, "name": "Alpha St", "highway": "residential",
     "lanes": 2, "oneway": 0, "maxspeed_kmh": 48.0, "length_m": 120.5,
     "nodes": [[-77.010, 38.890], [-77.011, 38.891]], "src": "OSM"},
    {"type": "road", "id": 2, "name": "Beta Ave", "highway": "primary",
     "lanes": 4, "oneway": 1, "maxspeed_kmh": 72.0, "length_m": 240.25,
     "nodes": [[-77.020, 38.880], [-77.021, 38.881], [-77.022, 38.882]],
     "src": "TIGER"},
    {"type": "building", "id": 9, "name": "Synthetic Hall", "height_m": 12.5,
     "levels": 4, "area_m2": 800.0,
     "ring": [[-77.0, 38.8], [-77.001, 38.8], [-77.001, 38.801], [-77.0, 38.801]],
     "src": "COUNTY"},
]


def _line(rng, lon0, lat0, lon1, lat1, points=4):
    pts = []
    for i in range(points):
        t = i / (points - 1)
        pts.append([round(lon0 + (lon1 - lon0) * t + rng.uniform(-0.0004, 0.0004), 7),
                    round(lat0 + (lat1 - lat0) * t + rng.uniform(-0.0004, 0.0004), 7)])
    return pts


def make_clean_data():
    rng = random.Random(SEED)
    roads = []
    # East-west streets
    for i in range(5):
        lat = SOUTH + 0.002 + i * 0.0035
        roads.append({
            "type": "Feature",
            "geometry": {"type": "LineString",
                         "coordinates": _line(rng, WEST + 0.002, lat, EAST - 0.002, lat)},
            "properties": {"highway": "primary" if i == 2 else "residential",
                           "name": f"Synthetic EW {i}",
                           "lanes": 4 if i == 2 else 2,
                           "oneway": 0, "maxspeed": 48},
        })
    # North-south streets
    for i in range(4):
        lon = WEST + 0.008 + i * 0.011
        roads.append({
            "type": "Feature",
            "geometry": {"type": "LineString",
                         "coordinates": _line(rng, lon, SOUTH + 0.001, lon, NORTH - 0.001)},
            "properties": {"highway": "secondary", "name": f"Synthetic NS {i}",
                           "lanes": 2, "oneway": 0},
        })
    # One diagonal with missing optional tags
    roads.append({
        "type": "Feature",
        "geometry": {"type": "LineString",
                     "coordinates": _line(rng, WEST + 0.003, SOUTH + 0.003, EAST - 0.003, NORTH - 0.003, 6)},
        "properties": {"highway": "tertiary", "name": "Synthetic Diagonal"},
    })
    # Short random segments
    for i in range(30):
        lon = rng.uniform(WEST + 0.003, EAST - 0.008)
        lat = rng.uniform(SOUTH + 0.002, NORTH - 0.002)
        props = {"highway": rng.choice(["service", "residential", "footway"])}
        if rng.random() < 0.6:
            props["name"] = f"Synthetic Lane {i}"
        if rng.random() < 0.5:
            props["lanes"] = rng.choice([1, 2])
        roads.append({
            "type": "Feature",
            "geometry": {"type": "LineString",
                         "coordinates": _line(rng, lon, lat, lon + rng.uniform(0.001, 0.005), lat + rng.uniform(-0.001, 0.001), 3)},
            "properties": props,
        })

    buildings = []
    for i in range(60):
        clon = rng.uniform(WEST + 0.003, EAST - 0.004)
        clat = rng.uniform(SOUTH + 0.0015, NORTH - 0.0015)
        dw = rng.uniform(0.0006, 0.0016)
        dh = rng.uniform(0.0005, 0.0012)
        ring = [[round(clon, 7), round(clat, 7)],
                [round(clon + dw, 7), round(clat, 7)],
                [round(clon + dw, 7), round(clat + dh, 7)],
                [round(clon, 7), round(clat + dh, 7)],
                [round(clon, 7), round(clat, 7)]]
        props = {"building": rng.choice(["yes", "apartments", "office"])}
        r = rng.random()
        if r < 0.4:
            props["height"] = round(rng.uniform(8, 60), 1)
        elif r < 0.75:
            props["building:levels"] = rng.randint(1, 12)
        if rng.random() < 0.3:
            props["name"] = f"Synthetic Building {i}"
        buildings.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [ring]},
            "properties": props,
        })

    for name, features in (("roads", roads), ("buildings", buildings)):
        out = ROOT / "data" / "clean" / f"{name}.geojson"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(
            {"type": "FeatureCollection", "features": features}, indent=1))
        print(f"synthetic {name}: {len(features)} features -> {out.relative_to(ROOT)}")


def make_test_pack():
    out = ROOT / "out" / "packs" / "test" / "test_pack.dcp1"
    out.parent.mkdir(parents=True, exist_ok=True)
    header = dcp1.write_pack(str(out), "TEST_0_0", TEST_PACK_RECORDS)
    print(f"test pack: {sum(header['record_counts'].values())} records "
          f"body_sha256={header['body_sha256']} -> {out.relative_to(ROOT)}")
    return header


if __name__ == "__main__":
    args = set(sys.argv[1:])
    if not args or "--clean-data" in args:
        make_clean_data()
    if not args or "--test-pack" in args:
        make_test_pack()
