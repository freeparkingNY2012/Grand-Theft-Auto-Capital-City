#!/usr/bin/env python3
"""Step 3.4.1/3.4.2: compile fused records into one DCP1 pack per grid row.

Reads config/pack_grid.csv and data/fused/{roads,buildings}.json (records
already carry pack_id from the fusion step), writes
out/packs/pilot/<pack_id>.dcp1 plus manifest.json. The manifest stores a
sha256 of each pack's input records; a pack whose input hash is unchanged
(local manifest entry + file present) is skipped, so a second run prints
"0 rebuilt" (step 3.4.2).

Usage: python3 tools/pack/compile.py --pilot
"""

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pack"))
import dcp1  # noqa: E402


def _writer_record(rec):
    out = {"type": rec["type"], "id": rec["id"], "name": rec["name"],
           "src": rec["src"]}
    if rec["type"] == "road":
        out.update({"highway": rec["highway"], "lanes": rec["lanes"],
                    "oneway": rec["oneway"], "maxspeed_kmh": rec["maxspeed_kmh"],
                    "length_m": rec["length_m"], "nodes": rec["nodes"]})
    else:
        out.update({"height_m": rec["height_m"], "levels": rec["levels"],
                    "area_m2": rec["area_m2"], "ring": rec["ring"]})
    return out


def _input_sha(records):
    blob = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()


def main():
    if "--pilot" not in sys.argv:
        print("usage: python3 tools/pack/compile.py --pilot")
        return 2
    with open(ROOT / "config" / "pack_grid.csv", newline="") as f:
        grid = list(csv.DictReader(f))
    fused = (json.loads((ROOT / "data" / "fused" / "roads.json").read_text())
             + json.loads((ROOT / "data" / "fused" / "buildings.json").read_text()))
    out_dir = ROOT / "out" / "packs" / "pilot"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    old = {}
    if manifest_path.exists():
        old = {p["pack_id"]: p for p in json.loads(manifest_path.read_text()).get("packs", [])}
    entries = []
    rebuilt = 0
    for cell in grid:
        pack_id = cell["pack_id"]
        bounds = {"west": float(cell["west"]), "south": float(cell["south"]),
                  "east": float(cell["east"]), "north": float(cell["north"])}
        records = [r for r in fused if r.get("pack_id") == pack_id]
        digest = _input_sha(records)
        path = out_dir / f"{pack_id}.dcp1"
        if old.get(pack_id, {}).get("input_sha256") == digest and path.exists():
            entries.append(old[pack_id])
            continue
        writer_records = [_writer_record(r) for r in records]
        header = dcp1.write_pack(str(path), pack_id, writer_records, bounds=bounds)
        entries.append({
            "pack_id": pack_id, "path": f"out/packs/pilot/{pack_id}.dcp1",
            "bounds": bounds, "record_counts": header["record_counts"],
            "body_sha256": header["body_sha256"], "input_sha256": digest,
        })
        rebuilt += 1
    manifest_path.write_text(json.dumps({"packs": entries}, indent=1, sort_keys=True))
    print(f"{rebuilt} rebuilt, {len(entries) - rebuilt} skipped, {len(entries)} packs in out/packs/pilot/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
