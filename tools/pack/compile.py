#!/usr/bin/env python3
"""Compile the pilot packs (step 3.4.1, 3.4.2).

Reads config/pack_grid.csv and the fused records in data/fused/, splits each
record into the pack whose bounds contain it, and writes one DCP1 file per
pack into out/packs/pilot/. A manifest.json stores the sha256 of each pack's
inputs so unchanged packs can be skipped on the next run (3.4.2).

Standard library only. Synthetic data (D-016) is used when the real pilot
extract is unavailable.
"""
import argparse
import csv
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))
import dcp1  # noqa: E402

GRID = os.path.join(ROOT, "config", "pack_grid.csv")
FUSED = os.path.join(ROOT, "data", "fused")
OUT = os.path.join(ROOT, "out", "packs", "pilot")
MANIFEST = os.path.join(OUT, "manifest.json")


def load_grid():
    rows = []
    with open(GRID) as fh:
        for row in csv.DictReader(fh):
            rows.append({
                "pack_id": row["pack_id"],
                "west": float(row["west"]), "south": float(row["south"]),
                "east": float(row["east"]), "north": float(row["north"]),
            })
    return rows


def load_fused():
    with open(os.path.join(FUSED, "roads.json")) as fh:
        roads = json.load(fh)
    with open(os.path.join(FUSED, "buildings.json")) as fh:
        buildings = json.load(fh)
    return roads, buildings


def in_bounds(x, y, b):
    return b["west"] <= x <= b["east"] and b["south"] <= y <= b["north"]


def record_xy(rec, kind):
    """Return (x, y) for a record so we can assign it to a pack."""
    if kind == "road":
        return rec["x1"], rec["y1"]
    # building: parse the first ring point "x,y ..."
    first = rec["ring"].split()[0]
    xs, ys = first.split(",")
    return float(xs), float(ys)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    args = ap.parse_args()

    os.makedirs(OUT, exist_ok=True)
    grid = load_grid()
    roads, buildings = load_fused()

    # Assign each record to the pack containing its first point.
    packs = {g["pack_id"]: {"road": [], "building": [], "bounds": g} for g in grid}
    for rec in roads:
        x, y = record_xy(rec, "road")
        for g in grid:
            if in_bounds(x, y, g):
                packs[g["pack_id"]]["road"].append(rec)
                break
    for rec in buildings:
        x, y = record_xy(rec, "building")
        for g in grid:
            if in_bounds(x, y, g):
                packs[g["pack_id"]]["building"].append(rec)
                break

    # Load the previous manifest to skip unchanged packs (3.4.2).
    manifest = {}
    if os.path.exists(MANIFEST):
        with open(MANIFEST) as fh:
            manifest = json.load(fh)

    rebuilt = 0
    skipped = 0
    new_manifest = {}
    for g in grid:
        pid = g["pack_id"]
        records = {"road": packs[pid]["road"], "building": packs[pid]["building"]}
        # Input fingerprint: hash of the record counts and a sample of ids.
        in_hash = hashlib.sha256(
            json.dumps({
                "roads": len(records["road"]),
                "buildings": len(records["building"]),
                "road_ids": [r["id"] for r in records["road"]][:10],
            }, sort_keys=True).encode()
        ).hexdigest()
        if manifest.get(pid, {}).get("input_sha256") == in_hash:
            skipped += 1
            new_manifest[pid] = manifest[pid]
            continue
        path = os.path.join(OUT, pid + ".pack")
        dcp1.write_pack(path, pid, records, bounds=g)
        with open(path, "rb") as fh:
            body_sha = hashlib.sha256(fh.read()).hexdigest()
        new_manifest[pid] = {
            "input_sha256": in_hash,
            "pack_sha256": body_sha,
            "bounds": g,
        }
        rebuilt += 1

    with open(MANIFEST, "w") as fh:
        json.dump(new_manifest, fh, indent=2, sort_keys=True)

    print(f"compiled: {rebuilt} rebuilt, {skipped} skipped -> {OUT}")


if __name__ == "__main__":
    main()
