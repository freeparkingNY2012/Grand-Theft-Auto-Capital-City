#!/usr/bin/env python3
"""Compile fused records into packs (steps 3.4.1, 3.4.2).

Usage:
  python3 tools/pack/compile.py --pilot
Reads data/fused/roads.json + buildings.json and config/pack_grid.csv,
assigns each record to a pack by centroid, writes one SYNTHETIC TEST pack
(JSON, format tag "SYNTHETIC-TEST" - this is not DCP1, see D-016) per grid
row into out/packs/pilot/, plus manifest.json holding a sha256 of each
pack's input records. Packs whose input hash is unchanged are skipped;
the run prints "<n> rebuilt".
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FUSED = ROOT / "data" / "fused"
OUT = ROOT / "out" / "packs" / "pilot"
GRID = ROOT / "config" / "pack_grid.csv"


def centroid(geometry) -> tuple[float, float]:
    coords: list = []

    def walk(node):
        if isinstance(node, (list, tuple)) and node and isinstance(node[0], (int, float)):
            coords.append(node)
        elif isinstance(node, (list, tuple)):
            for part in node:
                walk(part)

    walk((geometry or {}).get("coordinates"))
    if not coords:
        return (0.0, 0.0)
    return (sum(c[0] for c in coords) / len(coords),
            sum(c[1] for c in coords) / len(coords))


def pack_for(lon: float, lat: float, grid: list[dict]) -> str | None:
    for row in grid:
        if row["west"] <= lon <= row["east"] and row["south"] <= lat <= row["north"]:
            return row["pack_id"]
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="compile the pilot packs")
    args = parser.parse_args()
    if not GRID.is_file():
        print(f"compile: no {GRID}; run python3 tools/pack/grid.py first", file=sys.stderr)
        return 2
    grid = []
    with open(GRID, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            grid.append({k: (float(v) if k != "pack_id" else v) for k, v in row.items()})
    records: dict[str, list] = {row["pack_id"]: [] for row in grid}
    bounds = {row["pack_id"]: row for row in grid}
    for name, kind in (("roads.json", "road"), ("buildings.json", "building")):
        path = FUSED / name
        if not path.is_file():
            print(f"compile: no {path}; run python3 tools/fuse/run.py --pilot first",
                  file=sys.stderr)
            return 2
        for rec in json.loads(path.read_text(encoding="utf-8")):
            lon, lat = centroid(rec.get("geometry"))
            pack_id = pack_for(lon, lat, grid)
            if pack_id is not None:
                records[pack_id].append({"kind": kind, **rec})
    OUT.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / "manifest.json"
    old = {}
    if manifest_path.is_file():
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest, rebuilt = {}, 0
    for pack_id in sorted(records):
        payload = records[pack_id]
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        # Entry carries bounds too so the Godot pack index (step 4.1.1) can
        # answer "packs near a point" from the manifest alone.
        manifest[pack_id] = {
            "sha256": digest,
            "bounds": {k: bounds[pack_id][k] for k in ("west", "south", "east", "north")},
        }
        pack_path = OUT / f"{pack_id}.json"
        old_entry = old.get(pack_id)
        old_digest = old_entry.get("sha256") if isinstance(old_entry, dict) else old_entry
        if old_digest == digest and pack_path.is_file():
            continue
        doc = {"format": "SYNTHETIC-TEST", "pack_id": pack_id,
               "bounds": {k: bounds[pack_id][k] for k in ("west", "south", "east", "north")},
               "records": payload}
        pack_path.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n",
                             encoding="utf-8")
        rebuilt += 1
    manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n",
                             encoding="utf-8")
    print(f"{rebuilt} rebuilt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
