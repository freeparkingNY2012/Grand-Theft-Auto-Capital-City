#!/usr/bin/env python3
"""Fuse cleaned records into per-feature records with a src tag on every field (step 3.2.1).

Reads roads.geojson and buildings.geojson (WGS84, as written by tools/data/extract_pilot.py),
applies config/fusion.yaml, projects geometry to UTM 18N metres (EPSG:32618), assigns each
feature to its 1 km pack cell (config/pack_grid.csv), and writes JSON records.

Modes:
  --pilot          input data/clean/, output data/fused/  (REAL pilot data; needs the extract)
  --input DIR      input DIR (e.g. out/synthetic/clean), output DIR/../fused  (synthetic test data, D-016)
  --out DIR        override the output folder
  --twice          run the fusion twice in memory and print "identical" (step 3.3.1 check) or "DIFFERENT"

Procedural heights (3.3.1): a building with no height and no levels gets a value between
6 and 30 m from a seed = sha256(pack_id); the same pack gives the same heights every run.
"""
import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

from utm import lonlat_to_utm18n  # noqa: E402

RULES = ROOT / "config" / "fusion.yaml"
GRID = ROOT / "config" / "pack_grid.csv"
LANES_DEFAULT = 2
LANE_WIDTH_M = 3.5
LEVEL_HEIGHT_M = 3.2


def load_rules(path: Path = RULES) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_grid(path: Path = GRID) -> list:
    with open(path, newline="", encoding="utf-8") as fh:
        return [{"pack_id": r["pack_id"], "west": float(r["west"]), "south": float(r["south"]),
                 "east": float(r["east"]), "north": float(r["north"])} for r in csv.DictReader(fh)]


def pack_for(x: float, y: float, grid: list) -> str:
    for cell in grid:
        if cell["west"] <= x < cell["east"] + 1e-6 and cell["south"] <= y < cell["north"] + 1e-6:
            return cell["pack_id"]
    # Points on the outer east or north edge belong to the last cell that contains them.
    best = min(grid, key=lambda c: max(c["west"] - x, x - c["east"], c["south"] - y, y - c["north"], 0.0))
    return best["pack_id"]


def _float(v):
    try:
        f = float(str(v).strip())
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def _int(v):
    f = _float(v)
    return int(f) if f is not None and f == int(f) else None


def seeded_uniform(pack_id: str, feature_key: str, lo: float, hi: float) -> float:
    digest = hashlib.sha256(("%s|%s" % (pack_id, feature_key)).encode("utf-8")).digest()
    u = int.from_bytes(digest[:8], "big") / 2 ** 64
    return round(lo + (hi - lo) * u, 2)


def _ring_utm(coords):
    return [list(lonlat_to_utm18n(float(x), float(y))) for x, y in coords]


def fuse_building(feat: dict, index: int, grid: list, rules: dict) -> dict:
    p = feat.get("properties") or {}
    ring = feat["geometry"]["coordinates"][0]
    pts = _ring_utm(ring)
    cx = sum(x for x, _ in pts) / len(pts)
    cy = sum(y for _, y in pts) / len(pts)
    pack = pack_for(cx, cy, grid)
    fields = {}
    h = _float(p.get("height"))
    lv = _int(p.get("building:levels"))
    if h is not None and h > 0:
        fields["height_m"] = {"v": round(h, 2), "src": "OSM"}
    elif lv is not None and lv > 0:
        fields["height_m"] = {"v": round(lv * LEVEL_HEIGHT_M, 2), "src": "OSM"}
    else:
        lo, hi = rules["fields"]["height_m"]["fallback"]["min"], rules["fields"]["height_m"]["fallback"]["max"]
        fields["height_m"] = {"v": seeded_uniform(pack, "b%d" % index, lo, hi), "src": "PROC"}
    fields["levels"] = {"v": lv if lv is not None and lv > 0 else -1, "src": "OSM" if lv else "NONE"}
    name = (p.get("name") or "").strip()
    fields["name"] = {"v": name, "src": "OSM" if name else "NONE"}
    return {"kind": "building", "index": index, "pack_id": pack,
            "id": int(p.get("osm_id", index)), "geometry": pts, "fields": fields,
            "synthetic": bool(p.get("synthetic", False))}


def fuse_road(feat: dict, index: int, grid: list, rules: dict) -> dict:
    p = feat.get("properties") or {}
    pts = _ring_utm(feat["geometry"]["coordinates"])
    mx = sum(x for x, _ in pts) / len(pts)
    my = sum(y for _, y in pts) / len(pts)
    pack = pack_for(mx, my, grid)
    fields = {}
    hw = (p.get("highway") or "").strip()
    fields["road_class"] = {"v": hw or "unclassified", "src": "OSM" if hw else "PROC"}
    ln = _int(p.get("lanes"))
    if ln is not None and ln > 0:
        fields["lanes"] = {"v": ln, "src": "OSM"}
    else:
        fields["lanes"] = {"v": LANES_DEFAULT, "src": "PROC"}
    fields["width_m"] = {"v": round(fields["lanes"]["v"] * LANE_WIDTH_M, 2), "src": "PROC"}
    name = (p.get("name") or "").strip()
    fields["name"] = {"v": name, "src": "OSM" if name else "NONE"}
    return {"kind": "road", "index": index, "pack_id": pack,
            "id": int(p.get("osm_id", index)), "geometry": pts, "fields": fields,
            "synthetic": bool(p.get("synthetic", False))}


def fuse_dir(clean: Path, rules: dict, grid: list) -> dict:
    roads = json.loads((clean / "roads.geojson").read_text(encoding="utf-8"))["features"]
    blds = json.loads((clean / "buildings.geojson").read_text(encoding="utf-8"))["features"]
    return {
        "roads": [fuse_road(f, i, grid, rules) for i, f in enumerate(roads)],
        "buildings": [fuse_building(f, i, grid, rules) for i, f in enumerate(blds)],
    }


def _dump(records: dict) -> str:
    return json.dumps(records, sort_keys=True, separators=(",", ":"))


def main(argv) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--pilot", action="store_true", help="read data/clean (real pilot data)")
    src.add_argument("--input", type=Path, help="read this folder (synthetic test data, D-016)")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--twice", action="store_true")
    a = ap.parse_args(argv)
    clean = ROOT / "data" / "clean" if a.pilot else a.input
    out = a.out or (ROOT / "data" / "fused" if a.pilot else clean.parent / "fused")
    rules, grid = load_rules(), load_grid()
    if not (clean / "roads.geojson").is_file() or not (clean / "buildings.geojson").is_file():
        print("fuse: no roads.geojson / buildings.geojson in %s (build them first)" % clean, file=sys.stderr)
        return 2
    first = _dump(fuse_dir(clean, rules, grid))
    if a.twice:
        second = _dump(fuse_dir(clean, rules, grid))
        print("identical" if first == second else "DIFFERENT")
        return 0 if first == second else 1
    out.mkdir(parents=True, exist_ok=True)
    recs = json.loads(first)
    (out / "roads.json").write_text(json.dumps(recs["roads"], sort_keys=True) + "\n", encoding="utf-8")
    (out / "buildings.json").write_text(json.dumps(recs["buildings"], sort_keys=True) + "\n", encoding="utf-8")
    print("fused: %d roads, %d buildings -> %s" % (len(recs["roads"]), len(recs["buildings"]), out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
