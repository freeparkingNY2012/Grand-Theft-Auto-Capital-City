#!/usr/bin/env python3
"""SYNTHETIC test data (D-016). Never pilot data, never real map data.

Two modes:
  --geojson DIR   write roads.geojson and buildings.geojson shaped like the
                  cleaned pilot data (WGS84 lon/lat, OSM tag names), inside the
                  pilot box. Every feature has "synthetic": true.
                  Used by the phase 3 pipeline checks (tools/fuse, tools/pack).
  --dcp1 FILE     write one DCP1 pack with synthetic records (parity test, 2.6.1).

Deterministic: the same --seed gives the same bytes.
Usage:
  python3 tools/make_test_pack.py --geojson out/synthetic/clean
  python3 tools/make_test_pack.py --dcp1 out/synthetic/parity.dcp1
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pack"))

from check_pilot import load_pilot  # noqa: E402
import dcp1  # noqa: E402

HIGHWAYS = ["primary", "secondary", "tertiary", "residential", "service"]


def pilot_box():
    pilot, _ = load_pilot(str(ROOT / "config" / "pilot.yaml"))
    b = pilot["bounds_wgs84"]
    return float(b["west"]), float(b["south"]), float(b["east"]), float(b["north"])


def make_geojson(out_dir: Path, seed: int, n_roads: int, n_buildings: int) -> None:
    rng = random.Random("%d:geojson" % seed)
    w, s, e, n = pilot_box()
    roads, buildings = [], []
    for i in range(n_roads):
        x, y = rng.uniform(w, e), rng.uniform(s, n)
        pts = [[x, y]]
        for _ in range(rng.randint(2, 5)):
            x = min(max(x + rng.uniform(-0.002, 0.002), w), e)
            y = min(max(y + rng.uniform(-0.0015, 0.0015), s), n)
            pts.append([x, y])
        props = {"highway": rng.choice(HIGHWAYS), "name": "SYN Road %d" % i, "synthetic": True}
        if rng.random() < 0.6:
            props["lanes"] = str(rng.choice([1, 2, 3, 4]))
        if rng.random() < 0.2:
            props["oneway"] = "yes"
        roads.append({"type": "Feature", "properties": props,
                      "geometry": {"type": "LineString", "coordinates": pts}})
    for i in range(n_buildings):
        cx, cy = rng.uniform(w, e), rng.uniform(s, n)
        hw, hh = rng.uniform(0.00005, 0.00015), rng.uniform(0.00004, 0.0001)
        ring = [[cx - hw, cy - hh], [cx + hw, cy - hh], [cx + hw, cy + hh],
                [cx - hw, cy + hh], [cx - hw, cy - hh]]
        props = {"building": "yes", "name": "SYN Building %d" % i, "synthetic": True}
        r = rng.random()
        if r < 0.4:
            props["height"] = str(round(rng.uniform(5, 60), 1))
        elif r < 0.7:
            props["building:levels"] = str(rng.randint(1, 12))
        # else: neither tag, so phase 3 must fill the height (src PROC)
        buildings.append({"type": "Feature", "properties": props,
                          "geometry": {"type": "Polygon", "coordinates": [ring]}})
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, feats in (("roads.geojson", roads), ("buildings.geojson", buildings)):
        doc = {"type": "FeatureCollection", "synthetic": True,
               "note": "SYNTHETIC test data (D-016). Not map data.", "features": feats}
        (out_dir / name).write_text(json.dumps(doc, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print("synthetic geojson: %d roads, %d buildings in %s" % (n_roads, n_buildings, out_dir))


def make_dcp1(path: Path, seed: int) -> None:
    rng = random.Random("%d:dcp1" % seed)
    x0, y0 = 321926.565, 4305796.248
    roads, buildings = [], []
    for i in range(6):
        pts = ["%.3f %.3f" % (x0 + rng.uniform(0, 1000), y0 + rng.uniform(0, 1000)) for _ in range(3)]
        roads.append({"id": 9000 + i, "name": "SYN Road %d" % i, "class": rng.choice(HIGHWAYS),
                      "centreline": ";".join(pts), "lanes": rng.choice([-1, 2, 4]),
                      "width_m": round(rng.uniform(3, 14), 2),
                      "src_lanes": dcp1.SRC_CODES["OSM"] if i % 2 else dcp1.SRC_CODES["NONE"],
                      "src_width": dcp1.SRC_CODES["PROC"]})
    for i in range(10):
        cx, cy = x0 + rng.uniform(50, 950), y0 + rng.uniform(50, 950)
        ring = [(cx - 8, cy - 8), (cx + 8, cy - 8), (cx + 8, cy + 8), (cx - 8, cy + 8), (cx - 8, cy - 8)]
        buildings.append({"id": 7000 + i, "name": "", "height_m": round(rng.uniform(5, 40), 2),
                          "levels": -1, "footprint": ";".join("%.3f %.3f" % p for p in ring),
                          "src_height": dcp1.SRC_CODES["PROC"]})
    records = {"bounds": {"west": x0, "south": y0, "east": x0 + 1000, "north": y0 + 1000},
               "road": roads, "building": buildings}
    path.parent.mkdir(parents=True, exist_ok=True)
    size = dcp1.write_pack(str(path), "SYN_PARITY", records)
    print("synthetic dcp1: %s (%d bytes, 6 roads, 10 buildings)" % (path, size))


def main() -> int:
    ap = argparse.ArgumentParser(description="SYNTHETIC test data only (D-016).")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--geojson", type=Path, help="directory for synthetic roads/buildings GeoJSON")
    g.add_argument("--dcp1", type=Path, help="file for one synthetic DCP1 pack")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--roads", type=int, default=60)
    ap.add_argument("--buildings", type=int, default=120)
    a = ap.parse_args()
    if a.geojson:
        make_geojson(a.geojson, a.seed, a.roads, a.buildings)
    else:
        make_dcp1(a.dcp1, a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
