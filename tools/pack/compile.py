#!/usr/bin/env python3
"""Compile fused pilot records into DCP1 packs (steps 3.4.1, 3.4.2).

Reads data/fused/roads.json and data/fused/buildings.json (tools/fuse/run.py
output), assigns each record to the pack cell containing its geometry
centroid (from config/pack_grid.csv), and writes one DCP1 file per grid row
into out/packs/pilot/.

Incremental (3.4.2): out/packs/pilot/manifest.json stores the sha256 of each
pack's input slice. On a later run a pack whose input hash is unchanged (and
whose .dcp file still exists) is skipped. The summary line always prints
"<n> rebuilt".

Run: python3 tools/pack/compile.py --pilot
Exit 2 with a needs-data message when the fused files are absent.
"""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dcp1  # noqa: E402


def load_grid(path):
    with Path(path).open(newline="") as fh:
        return [
            {"pack_id": r["pack_id"], "west": float(r["west"]), "south": float(r["south"]),
             "east": float(r["east"]), "north": float(r["north"])}
            for r in csv.DictReader(fh)
        ]


def centroid(geom):
    pts = []
    for pair in str(geom or "").split(";"):
        if not pair:
            continue
        lon, lat = pair.split(",")
        pts.append((float(lon), float(lat)))
    if not pts:
        return None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def pack_inputs(records, grid):
    """{pack_id: {"road": [...], "building": [...]}} by geometry centroid."""
    by_pack = {row["pack_id"]: {"road": [], "building": []} for row in grid}
    skipped = 0
    for type_name, key in (("road", "road"), ("building", "building")):
        for record in records.get(key, []):
            centre = centroid(record.get("geom", ""))
            placed = False
            if centre:
                for row in grid:
                    if row["west"] <= centre[0] <= row["east"] and row["south"] <= centre[1] <= row["north"]:
                        by_pack[row["pack_id"]][type_name].append(record)
                        placed = True
                        break
            if not placed:
                skipped += 1
    return by_pack, skipped


def input_hash(pack_records):
    raw = json.dumps(pack_records, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="compile the pilot packs (default paths)")
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "fused"))
    parser.add_argument("--out-dir", default=str(ROOT / "out" / "packs" / "pilot"))
    parser.add_argument("--grid", default=str(ROOT / "config" / "pack_grid.csv"))
    args = parser.parse_args()

    roads_path = Path(args.data_dir) / "roads.json"
    buildings_path = Path(args.data_dir) / "buildings.json"
    for path in (roads_path, buildings_path):
        if not path.exists():
            print(f"compile: no {path}; build it first (step 3.2.1)", file=sys.stderr)
            return 2
    grid = load_grid(args.grid)
    records = {
        "road": json.loads(roads_path.read_text(encoding="utf-8")),
        "building": json.loads(buildings_path.read_text(encoding="utf-8")),
    }
    by_pack, skipped = pack_inputs(records, grid)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    old_manifest = {}
    if manifest_path.exists():
        try:
            old_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except ValueError:
            old_manifest = {}

    rebuilt = 0
    manifest = {}
    for row in grid:
        pack_id = row["pack_id"]
        pack_records = by_pack[pack_id]
        digest = input_hash(pack_records)
        manifest[pack_id] = digest
        out_path = out_dir / f"{pack_id}.dcp"
        if old_manifest.get(pack_id) == digest and out_path.exists():
            continue
        bounds = {k: row[k] for k in ("west", "south", "east", "north")}
        dcp1.write_pack(out_path, pack_id, pack_records, bounds=bounds)
        rebuilt += 1
    manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"compiled pilot packs: {rebuilt} rebuilt, {len(grid) - rebuilt} skipped, {skipped} records outside grid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
