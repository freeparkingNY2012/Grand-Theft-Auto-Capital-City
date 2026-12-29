#!/usr/bin/env python3
"""Fuse the cleaned pilot data into records (steps 3.2.1 and 3.3.1).

Usage:
  python3 tools/fuse/run.py --pilot            # writes data/fused/roads.json, buildings.json
  python3 tools/fuse/run.py --pilot --twice    # runs twice in temp dirs, prints "identical" if equal

Reads data/clean/roads.geojson and data/clean/buildings.geojson, which tools/data/extract_pilot.py
writes. Those files come from the pilot extract, which is downloaded on the GitHub runner (D-012),
not in the sandbox. Without them this exits 2 and says so; it never invents data.
"""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(__file__))

import fuse  # noqa: E402

CLEAN = os.path.join(ROOT, "data", "clean")
FUSED = os.path.join(ROOT, "data", "fused")
PACK_ID = "pilot"


def _read_features(name: str) -> list[dict]:
    path = os.path.join(CLEAN, name)
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("features", [])


def fuse_all(out_dir: str) -> tuple[int, int]:
    """Fuse buildings and roads into out_dir. Returns (buildings, roads)."""
    buildings = []
    for feat in _read_features("buildings.geojson"):
        props = feat.get("properties", {}) or {}
        bid = str(feat.get("id", props.get("id", len(buildings))))
        tags = {k: str(v) for k, v in props.items() if v is not None}
        rec = fuse.fuse_building(tags, PACK_ID, bid)
        rec["points"] = feat.get("geometry", {}).get("coordinates", [])
        buildings.append(rec)

    roads = []
    for feat in _read_features("roads.geojson"):
        props = feat.get("properties", {}) or {}
        rid = str(feat.get("id", props.get("id", len(roads))))
        roads.append(
            {
                "id": rid,
                "name": props.get("name", "") or "",
                "road_class": props.get("highway", "") or "unclassified",
                "lanes": int(props["lanes"]) if str(props.get("lanes", "")).isdigit() else 0,
                "src": "OSM",
                "points": feat.get("geometry", {}).get("coordinates", []),
            }
        )

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "buildings.json"), "w", encoding="utf-8") as fh:
        json.dump(buildings, fh, sort_keys=True, indent=1)
    with open(os.path.join(out_dir, "roads.json"), "w", encoding="utf-8") as fh:
        json.dump(roads, fh, sort_keys=True, indent=1)
    return len(buildings), len(roads)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true", help="use the pilot extract in data/clean")
    ap.add_argument("--twice", action="store_true", help="run twice and compare the output")
    args = ap.parse_args()
    if not args.pilot:
        ap.error("pass --pilot")
    try:
        if args.twice:
            with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
                fuse_all(a)
                fuse_all(b)
                same = all(filecmp.cmp(os.path.join(a, f), os.path.join(b, f), shallow=False)
                           for f in ("buildings.json", "roads.json"))
            print("identical" if same else "DIFFERENT")
            return 0 if same else 1
        nb, nr = fuse_all(FUSED)
        print(f"fused: buildings={nb} roads={nr} -> {os.path.relpath(FUSED, ROOT)}")
        return 0
    except FileNotFoundError as exc:
        print(f"run.py: needs {os.path.relpath(str(exc), ROOT)}; it is written by the pilot extract on the "
              f"GitHub runner (D-012), not in this sandbox. Nothing was written.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
