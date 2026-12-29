#!/usr/bin/env python3
"""Compile the fused records into DCP1 packs, one file per grid row (3.4.1, 3.4.2).

Input:  data/fused/roads.json and data/fused/buildings.json (tools/fuse/run.py)
        config/pack_grid.csv (tools/pack/grid.py)
Output: out/packs/pilot/P_<col>_<row>.dcp and out/packs/pilot/manifest.json

Incremental (3.4.2): the manifest stores a sha256 of each pack's inputs - the
two fused files plus that grid row. A pack whose inputs have not changed and
whose file is still there is skipped, and the run prints "0 rebuilt".

The fused records say whether they came from the labelled synthetic set
(D-016); if so the pack header carries `"synthetic": true`, so a pack can never
pass itself off as the pilot extract.

Usage:
    python3 tools/pack/compile.py --pilot
    python3 tools/pack/compile.py --pilot --force     # rebuild everything
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dcp1  # noqa: E402
import utm  # noqa: E402

FUSED_DIR = ROOT / "data" / "fused"
GRID = ROOT / "config" / "pack_grid.csv"
OUT_DIR = ROOT / "out" / "packs" / "pilot"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_grid(path: Path):
    rows = []
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    for line in lines[1:]:
        pack_id, west, south, east, north = line.split(",")
        rows.append({
            "pack_id": pack_id,
            "west": float(west),
            "south": float(south),
            "east": float(east),
            "north": float(north),
            "row_sha256": sha256_bytes(line.encode("utf-8")),
        })
    return rows


def load_fused(path: Path):
    if not path.is_file():
        return None
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def as_dcp1_records(records):
    """Fused records use xy_mm; the DCP1 writer wants xy tuples of ints."""
    out = []
    for record in records:
        converted = dict(record)
        converted["xy"] = [(int(x), int(y)) for x, y in record.get("xy_mm") or []]
        for key in ("xy_mm", "pack_id", "centroid", "synthetic"):
            converted.pop(key, None)
        out.append(converted)
    return out


def compile_packs(grid_path: Path, fused_dir: Path, out_dir: Path, force: bool = False):
    rows = read_grid(grid_path)
    roads_doc = load_fused(fused_dir / "roads.json")
    buildings_doc = load_fused(fused_dir / "buildings.json")
    if roads_doc is None or buildings_doc is None:
        missing = [str(p) for p in (fused_dir / "roads.json", fused_dir / "buildings.json") if not p.is_file()]
        return None, f"missing fused input: {', '.join(missing)} (run tools/fuse/run.py --pilot)"

    synthetic = bool(roads_doc.get("synthetic") or buildings_doc.get("synthetic"))
    roads_sha = sha256_bytes((fused_dir / "roads.json").read_bytes())
    buildings_sha = sha256_bytes((fused_dir / "buildings.json").read_bytes())

    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    manifest = {"packs": {}}
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            manifest = {"packs": {}}
    manifest.setdefault("packs", {})

    roads_by_pack: dict = {}
    for record in roads_doc.get("records", []):
        roads_by_pack.setdefault(record.get("pack_id"), []).append(record)
    buildings_by_pack: dict = {}
    for record in buildings_doc.get("records", []):
        buildings_by_pack.setdefault(record.get("pack_id"), []).append(record)

    built = rebuilt = skipped = 0
    counts = {}
    for row in rows:
        pack_id = row["pack_id"]
        pack_path = out_dir / f"{pack_id}.dcp"
        pack_roads = roads_by_pack.get(pack_id, [])
        pack_buildings = buildings_by_pack.get(pack_id, [])
        # Hash this pack's own records, not the two whole input files. A change
        # in one cell must rebuild that cell, not every cell in the grid.
        inputs_sha = sha256_bytes(json.dumps(
            {
                "grid": row,
                "roads": pack_roads,
                "buildings": pack_buildings,
                "synthetic": synthetic,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8"))
        previous = manifest["packs"].get(pack_id) or {}
        # Older manifests did not carry enough information to make a safe
        # incremental decision. Rebuild those entries once.
        complete = bool(previous) and "bounds_mm" in previous and "records" in previous
        if not force and complete and previous.get("inputs_sha256") == inputs_sha and pack_path.is_file():
            skipped += 1
            # Skipped packs still contribute to the summary's record counts.
            counts[pack_id] = previous["records"]
            continue

        roads = as_dcp1_records(pack_roads)
        buildings = as_dcp1_records(pack_buildings)
        header = dcp1.write_pack(
            pack_path,
            pack_id,
            {"road": roads, "building": buildings},
            {"west": row["west"], "east": row["east"], "south": row["south"], "north": row["north"]},
            extra_header={"synthetic": True} if synthetic else None,
        )
        if previous:
            rebuilt += 1
        else:
            built += 1
        counts[pack_id] = header["record_counts"]
        # A lon/lat cell is slightly rotated in UTM (grid convergence), so the
        # pack's millimetre rectangle is the enclosing rectangle of all four
        # corners. Neighbouring packs therefore overlap by a few metres at their
        # edges instead of leaving a gap; see the note in the manifest.
        corners = [utm.to_utm18n_mm(lon, lat)
                   for lon in (row["west"], row["east"])
                   for lat in (row["south"], row["north"])]
        west_mm = min(c[0] for c in corners)
        east_mm = max(c[0] for c in corners)
        south_mm = min(c[1] for c in corners)
        north_mm = max(c[1] for c in corners)
        manifest["packs"][pack_id] = {
            "inputs_sha256": inputs_sha,
            "pack_sha256": sha256_bytes(pack_path.read_bytes()),
            "bytes": pack_path.stat().st_size,
            "records": header["record_counts"],
            # the pack index reads these; bounds in degrees for the record, the
            # same bounds in millimetres for distance queries in the game
            "bounds_wgs84": {key: row[key] for key in ("west", "south", "east", "north")},
            "bounds_mm": [min(west_mm, east_mm), min(south_mm, north_mm),
                          max(west_mm, east_mm), max(south_mm, north_mm)],
            "centre_mm": [(west_mm + east_mm) // 2, (south_mm + north_mm) // 2],
        }

    manifest.update({
        "generated_by": "tools/pack/compile.py",
        "bounds_note": ("bounds_mm is the enclosing UTM rectangle of the cell's four "
                        "corners, so neighbours overlap by a few metres at the edges; "
                        "bounds_wgs84 is exact"),
        "synthetic": synthetic,
        "grid": grid_path.name,
        "inputs": {"roads.json": roads_sha, "buildings.json": buildings_sha},
        "pack_count": len(rows),
    })
    manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=1) + "\n", encoding="utf-8")

    report = {
        "packs": len(rows), "built": built, "rebuilt": rebuilt, "skipped": skipped,
        "synthetic": synthetic, "out_dir": str(out_dir), "counts": counts,
    }
    return report, None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", action="store_true", help="use the pilot paths")
    ap.add_argument("--grid", default=str(GRID))
    ap.add_argument("--fused-dir", default=str(FUSED_DIR))
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    ap.add_argument("--force", action="store_true", help="rebuild packs whose inputs did not change")
    args = ap.parse_args(argv)

    report, error = compile_packs(Path(args.grid), Path(args.fused_dir), Path(args.out_dir), args.force)
    if error:
        print(f"compile: {error}", file=sys.stderr)
        return 2

    total_records = {"road": 0, "building": 0}
    for count in report["counts"].values():
        for kind, value in count.items():
            total_records[kind] = total_records.get(kind, 0) + value
    print(f"compile: {report['packs']} packs, {total_records.get('road', 0)} roads, "
          f"{total_records.get('building', 0)} buildings"
          + (" [synthetic data, D-016]" if report["synthetic"] else ""))
    print(f"compile: {report['rebuilt']} rebuilt")
    print(f"compile: {report['built']} new, {report['skipped']} skipped, wrote {report['out_dir']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
