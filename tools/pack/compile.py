#!/usr/bin/env python3
"""Compile fused records into DCP1 pilot packs (steps 3.4.1, 3.4.2).

Reads data/fused/{roads,buildings}.json (tools/fuse/run.py output), groups
records by the pack_grid cell they belong to (record `pack_id`, falling back
to centroid-in-cell), and writes one DCP1 file per grid row into
out/packs/pilot/ plus manifest.json there.

Incremental (3.4.2): the manifest stores a sha256 of each pack's input
records. A pack whose inputs are unchanged (and whose file still exists)
is skipped, so a second run prints `0 rebuilt`.

Usage: python3 tools/pack/compile.py --pilot
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))
import dcp1  # noqa: E402


def load_grid(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return [
            {"pack_id": r["pack_id"], "west": float(r["west"]),
             "south": float(r["south"]), "east": float(r["east"]),
             "north": float(r["north"])}
            for r in csv.DictReader(fh)
        ]


def cell_of(centroid, grid):
    lon, lat = centroid
    for cell in grid:
        if cell["west"] <= lon <= cell["east"] and cell["south"] <= lat <= cell["north"]:
            return cell["pack_id"]
    return None


def to_pack_record(rec, rtype):
    out = {"osm_id": rec.get("osm_id", 0), "xy": rec.get("xy_mm") or rec.get("xy") or []}
    for field, _kind in dcp1.FIELDS[rtype]:
        if field not in ("osm_id", "n_points", "x_mm", "y_mm"):
            out[field] = rec.get(field)
    return out


def input_sha(records):
    blob = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", action="store_true", help="use the pilot paths")
    ap.add_argument("--fused-dir", default=str(ROOT / "data/fused"))
    ap.add_argument("--grid", default=str(ROOT / "config/pack_grid.csv"))
    ap.add_argument("--out", default=str(ROOT / "out/packs/pilot"))
    args = ap.parse_args()
    if not args.pilot:
        ap.error("--pilot is required (only the pilot compile exists)")

    grid = load_grid(args.grid)
    fused = {}
    synthetic = False
    for mode, rtype in (("roads", "road"), ("buildings", "building")):
        path = Path(args.fused_dir) / f"{mode}.json"
        if not path.is_file():
            print(f"compile: no fused records at {path}; run tools/fuse/run.py --pilot first",
                  file=sys.stderr)
            return 2
        doc = json.loads(path.read_text(encoding="utf-8"))
        synthetic = synthetic or bool(doc.get("synthetic"))
        fused[rtype] = doc.get("records", [])

    grouped = {c["pack_id"]: {"road": [], "building": []} for c in grid}
    for rtype, records in fused.items():
        for rec in records:
            pid = rec.get("pack_id") or cell_of(rec.get("centroid", [0, 0]), grid)
            if pid in grouped:
                grouped[pid][rtype].append(rec)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    old = {}
    if manifest_path.is_file():
        try:
            old = json.loads(manifest_path.read_text(encoding="utf-8")).get("packs", {})
        except (ValueError, AttributeError):
            old = {}

    manifest = {"synthetic": synthetic, "packs": {}}
    rebuilt = skipped = 0
    for cell in grid:
        pid = cell["pack_id"]
        raw = grouped[pid]
        digest = input_sha(raw)
        fname = f"{pid}.dcp"
        manifest["packs"][pid] = {
            "file": fname,
            "input_sha256": digest,
            "counts": {t: len(raw[t]) for t in raw},
            "bounds_wgs84": {k: cell[k] for k in ("west", "south", "east", "north")},
        }
        if old.get(pid, {}).get("input_sha256") == digest and (out_dir / fname).is_file():
            skipped += 1
            continue
        records = {t: [to_pack_record(r, t) for r in raw[t]] for t in raw}
        dcp1.write_pack(out_dir / fname, pid, records,
                        {k: cell[k] for k in ("west", "south", "east", "north")})
        rebuilt += 1
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8")
    tag = " [synthetic]" if synthetic else ""
    print(f"compile: {rebuilt} rebuilt, {skipped} skipped ({len(grid)} packs){tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
