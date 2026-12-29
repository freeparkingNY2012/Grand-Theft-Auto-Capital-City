#!/usr/bin/env python3
"""Compile fused records into DCP1 packs, one per row of config/pack_grid.csv (step 3.4.1).

Modes:
  --pilot          fused input data/fused/, output out/packs/pilot/   (REAL pilot data; needs the extract)
  --fused DIR      fused input DIR (e.g. out/synthetic/fused), output out/packs/synthetic/   (synthetic, D-016)
  --out DIR        override the output folder

Writes <pack_id>.dcp1 per grid cell and manifest.json (sha256 of each file, counts, and
input_sha256 = sha256 of the fused records of that pack). A second run skips every pack whose
input_sha256 and file are unchanged (step 3.4.2); it prints "N rebuilt, M unchanged".
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dcp1  # noqa: E402
import run as fuse  # noqa: E402

COMPILER_VERSION = "compile-1"


def _cs(f: dict) -> int:
    return dcp1.SRC_CODES[f["src"]]


def _pts(points) -> str:
    return ";".join("%.3f %.3f" % (x, y) for x, y in points)


def road_row(r: dict) -> dict:
    f = r["fields"]
    return {"id": r["id"], "name": f["name"]["v"], "class": f["road_class"]["v"],
            "centreline": _pts(r["geometry"]), "lanes": f["lanes"]["v"],
            "width_m": float(f["width_m"]["v"]),
            "src_lanes": _cs(f["lanes"]), "src_width": _cs(f["width_m"])}


def building_row(b: dict) -> dict:
    f = b["fields"]
    return {"id": b["id"], "name": f["name"]["v"], "height_m": float(f["height_m"]["v"]),
            "levels": f["levels"]["v"], "footprint": _pts(b["geometry"]),
            "src_height": _cs(f["height_m"])}


def pack_records(pack_id: str, bounds: dict, roads: list, blds: list) -> dict:
    return {"bounds": bounds,
            "road": [road_row(r) for r in roads if r["pack_id"] == pack_id],
            "building": [building_row(b) for b in blds if b["pack_id"] == pack_id]}


def input_digest(roads: list, blds: list, pack_id: str) -> str:
    mine = [r for r in roads if r["pack_id"] == pack_id] + [b for b in blds if b["pack_id"] == pack_id]
    blob = json.dumps(mine, sort_keys=True, separators=(",", ":")) + COMPILER_VERSION
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def main(argv) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--pilot", action="store_true")
    src.add_argument("--fused", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    fused_dir = ROOT / "data" / "fused" if a.pilot else a.fused
    out = a.out or (ROOT / "out" / "packs" / ("pilot" if a.pilot else "synthetic"))
    synthetic = not a.pilot
    if not (fused_dir / "roads.json").is_file() or not (fused_dir / "buildings.json").is_file():
        print("compile: no roads.json / buildings.json in %s (run tools/fuse/run.py first)" % fused_dir,
              file=sys.stderr)
        return 2
    roads = json.loads((fused_dir / "roads.json").read_text(encoding="utf-8"))
    blds = json.loads((fused_dir / "buildings.json").read_text(encoding="utf-8"))
    grid = fuse.load_grid()
    out.mkdir(parents=True, exist_ok=True)
    old = {}
    mpath = out / "manifest.json"
    if mpath.is_file():
        old = {p["pack_id"]: p for p in json.loads(mpath.read_text(encoding="utf-8")).get("packs", [])}
    rebuilt = kept = 0
    entries = []
    for cell in grid:
        pid = cell["pack_id"]
        bounds = {k: cell[k] for k in ("west", "south", "east", "north")}
        dig = input_digest(roads, blds, pid)
        target = out / (pid + ".dcp1")
        prev = old.get(pid)
        if prev and prev.get("input_sha256") == dig and target.is_file():
            kept += 1
            entries.append(prev)
            continue
        recs = pack_records(pid, bounds, roads, blds)
        dcp1.write_pack(str(target), pid, recs)
        data = target.read_bytes()
        rebuilt += 1
        entries.append({"pack_id": pid, "file": target.name, "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "counts": {"road": len(recs["road"]), "building": len(recs["building"])},
                        "input_sha256": dig, "synthetic": synthetic, "bounds": bounds})
    manifest = {"grid": "config/pack_grid.csv", "compiler": COMPILER_VERSION,
                "synthetic": synthetic, "packs": entries}
    mpath.write_text(json.dumps(manifest, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print("compile: %d packs in %s" % (len(entries), out))
    print("%d rebuilt, %d unchanged" % (rebuilt, kept))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
