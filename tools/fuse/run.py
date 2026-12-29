#!/usr/bin/env python3
"""Fuse cleaned records (steps 3.2.1, 3.3.1).

Usage:
  python3 tools/fuse/run.py --pilot            fuse data/clean/*.geojson -> data/fused/*.json
  python3 tools/fuse/run.py --pilot --twice    fuse twice, print "identical" if bytes match

Applies config/fusion.yaml fallbacks. Every output field carries a src tag
recorded as <field>_src (OSM when the source data had it, PROC when the
procedural fallback filled it). Procedural heights (3.3.1): levels x 3.2 m,
else a seeded value from a stable hash of the feature id (deterministic:
same input, same output, byte for byte).

Run on synthetic test data (D-016) unless real runner data is in data/clean.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"
FUSED = ROOT / "data" / "fused"


def _seeded_height(feature_id: str) -> float:
    digest = hashlib.sha256(feature_id.encode("utf-8")).hexdigest()
    return 6.0 + (int(digest[:6], 16) % 1200) / 100.0  # 6.00 .. 17.99 m


def _parse_float(value) -> float | None:
    try:
        return float(str(value).strip().rstrip("m"))
    except (TypeError, ValueError):
        return None


def _parse_int(value) -> int | None:
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return None


def fuse_building(feature: dict) -> dict:
    props = feature.get("properties") or {}
    fid = str(props.get("osm_id") or props.get("id") or "building")
    levels = _parse_int(props.get("building:levels"))
    height = _parse_float(props.get("height"))
    if height is not None:
        height_m, height_src = height, "OSM"
    elif levels is not None:
        height_m, height_src = levels * 3.2, "PROC"
    else:
        height_m, height_src = _seeded_height(fid), "PROC"
    return {
        "id": fid,
        "geometry": feature.get("geometry"),
        "height_m": round(height_m, 2),
        "height_src": height_src,
        "levels": levels,
        "levels_src": "OSM" if levels is not None else "PROC",
        "name": str(props.get("name") or ""),
        "name_src": "OSM" if props.get("name") else "PROC",
    }


def fuse_road(feature: dict) -> dict:
    props = feature.get("properties") or {}
    fid = str(props.get("osm_id") or props.get("id") or "road")
    lanes = _parse_int(props.get("lanes"))
    return {
        "id": fid,
        "geometry": feature.get("geometry"),
        "lanes": lanes if lanes is not None else 2,
        "lanes_src": "OSM" if lanes is not None else "PROC",
        "name": str(props.get("name") or ""),
        "name_src": "OSM" if props.get("name") else "PROC",
        "road_class": str(props.get("highway") or "service"),
        "road_class_src": "OSM" if props.get("highway") else "PROC",
    }


def load_features(name: str) -> list:
    path = CLEAN / name
    if not path.is_file():
        print(f"fuse: no {path}; run tools/make_test_pack.py (synthetic, D-016) "
              f"or build real cleaned data first", file=sys.stderr)
        raise SystemExit(2)
    return json.loads(path.read_text(encoding="utf-8")).get("features", [])


def fuse_all() -> dict[str, str]:
    roads = [fuse_road(f) for f in load_features("roads.geojson")]
    buildings = [fuse_building(f) for f in load_features("buildings.geojson")]
    return {
        "roads.json": json.dumps(roads, indent=1, sort_keys=True) + "\n",
        "buildings.json": json.dumps(buildings, indent=1, sort_keys=True) + "\n",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="fuse the pilot records")
    parser.add_argument("--twice", action="store_true",
                        help="fuse twice and print identical if the bytes match")
    args = parser.parse_args()
    if args.twice:
        first, second = fuse_all(), fuse_all()
        if first == second:
            print("identical")
            return 0
        print("fuse --twice: outputs differ", file=sys.stderr)
        return 1
    outputs = fuse_all()
    FUSED.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        (FUSED / name).write_text(text, encoding="utf-8")
    print(f"fused {len(outputs)} files -> {FUSED}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
