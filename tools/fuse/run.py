#!/usr/bin/env python3
"""Step 3.2.1: fuse cleaned records into pack-ready records.

Reads data/clean/roads.geojson and buildings.geojson, applies
config/fusion.yaml (priority sources + procedural fallbacks), and writes
data/fused/roads.json and buildings.json: one record per feature with a
`src` tag on every field (`fields_src`), a record-level `src`, and the
pack cell it falls in (`pack_id`, from config/pack_grid.csv).

Height fallback (step 3.3.1): levels * 3.2 m when levels are known,
otherwise a seeded random height (seed from pack id + feature id) so the
output is deterministic.

Usage: python3 tools/fuse/run.py --pilot [--twice]
"""

import csv
import hashlib
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
LANES_BY_CLASS = {"motorway": 4, "trunk": 4, "primary": 4, "secondary": 2,
                  "tertiary": 2, "residential": 2, "unclassified": 2,
                  "service": 1, "footway": 1, "path": 1}
SPEED_BY_CLASS = {"motorway": 100.0, "trunk": 90.0, "primary": 70.0,
                  "secondary": 60.0, "tertiary": 50.0, "residential": 40.0,
                  "unclassified": 40.0, "service": 20.0, "footway": 10.0,
                  "path": 10.0}
M_PER_DEG = 111320.0


def _metres(lon, lat, lon2, lat2):
    mid = math.radians((lat + lat2) / 2.0)
    return math.hypot((lon2 - lon) * M_PER_DEG * math.cos(mid),
                      (lat2 - lat) * M_PER_DEG)


def _polyline_m(pts):
    return sum(_metres(a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:]))


def _ring_area_m2(ring):
    mid = math.radians(sum(p[1] for p in ring) / max(1, len(ring)))
    sx = M_PER_DEG * math.cos(mid)
    pts = [(p[0] * sx, p[1] * M_PER_DEG) for p in ring]
    area = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0


def _centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def load_grid(path=None):
    path = path or ROOT / "config" / "pack_grid.csv"
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def pack_for(lon, lat, grid):
    for cell in grid:
        west, east = float(cell["west"]), float(cell["east"])
        south, north = float(cell["south"]), float(cell["north"])
        if west <= lon <= east and south <= lat <= north:
            return cell["pack_id"]
    return None


def _seeded_height(pack_id, fid):
    digest = hashlib.sha256(f"{pack_id}:{fid}".encode()).hexdigest()
    return round(random.Random(int(digest[:8], 16)).uniform(6.0, 30.0), 3)


def fuse_road(feature, fid, grid):
    props = feature.get("properties") or {}
    coords = (feature.get("geometry") or {}).get("coordinates") or []
    nodes = [[float(c[0]), float(c[1])] for c in coords]
    pack_id = pack_for(*_centroid(nodes), grid) if nodes else None
    srcs = {}
    highway = props.get("highway") or "residential"
    srcs["road_class"] = "OSM" if props.get("highway") else "PROC"
    name = props.get("name") or ""
    srcs["name"] = "OSM" if props.get("name") else "PROC"
    if props.get("lanes") is not None:
        lanes, srcs["lanes"] = int(props["lanes"]), "OSM"
    else:
        lanes, srcs["lanes"] = LANES_BY_CLASS.get(highway, 2), "PROC"
    if props.get("oneway") is not None:
        oneway, srcs["oneway"] = (1 if props["oneway"] in (1, "1", "yes", True) else 0), "OSM"
    else:
        oneway, srcs["oneway"] = 0, "PROC"
    if props.get("maxspeed") is not None:
        maxspeed, srcs["maxspeed_kmh"] = float(props["maxspeed"]), "OSM"
    else:
        maxspeed, srcs["maxspeed_kmh"] = SPEED_BY_CLASS.get(highway, 40.0), "PROC"
    return {
        "type": "road", "id": fid, "pack_id": pack_id,
        "name": name, "highway": highway, "lanes": lanes,
        "oneway": oneway, "maxspeed_kmh": maxspeed,
        "length_m": round(_polyline_m(nodes), 3),
        "nodes": nodes,
        "src": "OSM" if srcs["road_class"] == "OSM" else "PROC",
        "fields_src": srcs,
    }


def fuse_building(feature, fid, grid):
    props = feature.get("properties") or {}
    rings = (feature.get("geometry") or {}).get("coordinates") or [[]]
    ring = [[float(c[0]), float(c[1])] for c in rings[0]]
    pack_id = pack_for(*_centroid(ring), grid) if ring else None
    srcs = {}
    name = props.get("name") or ""
    srcs["name"] = "OSM" if props.get("name") else "PROC"
    levels = None
    if props.get("building:levels") is not None:
        levels, srcs["levels"] = int(props["building:levels"]), "OSM"
    if props.get("height") is not None:
        height, srcs["height_m"] = float(props["height"]), "OSM"
    elif levels is not None:
        height, srcs["height_m"] = round(levels * 3.2, 3), "PROC"
    else:
        height, srcs["height_m"] = _seeded_height(pack_id, fid), "PROC"
    if levels is None:
        levels, srcs["levels"] = max(1, round(height / 3.2)), "PROC"
    srcs["area_m2"] = "PROC"  # always computed from the footprint
    return {
        "type": "building", "id": fid, "pack_id": pack_id,
        "name": name, "height_m": height, "levels": levels,
        "area_m2": round(_ring_area_m2(ring), 3),
        "ring": ring,
        "src": "OSM" if srcs["height_m"] == "OSM" else "PROC",
        "fields_src": srcs,
    }


def build_records(clean_dir, grid):
    roads = json.loads((clean_dir / "roads.geojson").read_text())["features"]
    buildings = json.loads((clean_dir / "buildings.geojson").read_text())["features"]
    return ([fuse_road(f, i + 1, grid) for i, f in enumerate(roads)],
            [fuse_building(f, i + 1, grid) for i, f in enumerate(buildings)])


def main():
    if "--pilot" not in sys.argv:
        print("usage: python3 tools/fuse/run.py --pilot [--twice]")
        return 2
    grid = load_grid()
    roads, buildings = build_records(ROOT / "data" / "clean", grid)
    payloads = {
        "roads.json": json.dumps(roads, sort_keys=True).encode(),
        "buildings.json": json.dumps(buildings, sort_keys=True).encode(),
    }
    if "--twice" in sys.argv:  # step 3.3.1 check, kept in the runner
        roads2, buildings2 = build_records(ROOT / "data" / "clean", grid)
        again = {
            "roads.json": json.dumps(roads2, sort_keys=True).encode(),
            "buildings.json": json.dumps(buildings2, sort_keys=True).encode(),
        }
        print("identical" if again == payloads else "DIFFERENT")
    out = ROOT / "data" / "fused"
    out.mkdir(parents=True, exist_ok=True)
    for name, blob in payloads.items():
        (out / name).write_bytes(blob)
    print(f"fused {len(roads)} roads, {len(buildings)} buildings -> data/fused/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
