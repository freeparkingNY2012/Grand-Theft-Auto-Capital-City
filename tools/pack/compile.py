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
sys.path.insert(0, str(ROOT / "tools" / "data"))

import dcp1  # noqa: E402
import utm  # noqa: E402

FUSED_DIR = ROOT / "data" / "fused"
GRID = ROOT / "config" / "pack_grid.csv"
OUT_DIR = ROOT / "out" / "packs" / "pilot"
DEM_DIR = ROOT / "data" / "raw" / "srtm"

# Bumped when the manifest's derived fields (bounds_mm, centre_mm) change
# meaning: the token is part of each pack's inputs_sha256, so a manifest
# written under an older meaning is rebuilt instead of being reused.
BOUNDS_VERSION = "bounds-bbox4-1"


def bounds_mm_for(row):
    """EPSG:32618 millimetre bounding box of a pack [west, south, east, north].

    All four corners are projected, not just SW and NE. A degree cell's
    corners do not project to an axis-aligned rectangle (northing at a given
    latitude varies with longitude by metres over one pack), so a SW/NE-only
    box leaves gaps of tens of metres between neighbouring packs in
    millimetre space -- the grid centre fell 89 mm outside every pack and
    PackIndexTest failed on CI run 52601464237. The four-corner bounding box
    overlaps its neighbours slightly instead of gapping, which is what an
    index and a near-distance query need.
    """
    corners = [
        utm.to_utm18n_mm(row["west"], row["south"]),
        utm.to_utm18n_mm(row["east"], row["south"]),
        utm.to_utm18n_mm(row["west"], row["north"]),
        utm.to_utm18n_mm(row["east"], row["north"]),
    ]
    return [
        min(x for x, _ in corners),
        min(y for _, y in corners),
        max(x for x, _ in corners),
        max(y for _, y in corners),
    ]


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


def load_dem(tiles_dir: Path):
    """(Dem or None, {tile name: sha256}). No tiles -> (None, {}) (step 5.3.3)."""
    if not tiles_dir.is_dir():
        return None, {}
    tiles = sorted(tiles_dir.glob("*.hgt"))
    if not tiles:
        return None, {}
    import dem as dem_mod  # tools/data/dem.py (5.2.3)

    digests = {tile.name: sha256_bytes(tile.read_bytes()) for tile in tiles}
    return dem_mod.Dem.from_dir(tiles_dir), digests


def terrain_record(dem, row):
    """One DCP1 terrain record for a grid row (step 5.3.3, D-043).

    9x9 heights at the tile corners (128 m cells), row-major south to
    north, west to east, in mm. A sample the DEM cannot answer (no tiles,
    or nodata/outside) falls back to a recorded 0; the record's single
    src tag is DEM when every sample came from the DEM, else PROC.
    Returns (record, fallback_count).
    """
    heights = []
    fallbacks = 0
    for r in range(9):
        lat = row["south"] + (row["north"] - row["south"]) * r / 8.0
        for c in range(9):
            lon = row["west"] + (row["east"] - row["west"]) * c / 8.0
            h = dem.elevation(lon, lat) if dem is not None else None
            if h is None:
                heights.append(0)
                fallbacks += 1
            else:
                heights.append(int(round(h * 1000.0)))
    return {
        "osm_id": 0,
        "h_mm": heights,
        "src_h": "DEM" if fallbacks == 0 else "PROC",
    }, fallbacks


def compile_packs(grid_path: Path, fused_dir: Path, out_dir: Path, force: bool = False, tiles_dir: Path = None):
    rows = read_grid(grid_path)
    roads_doc = load_fused(fused_dir / "roads.json")
    buildings_doc = load_fused(fused_dir / "buildings.json")
    if roads_doc is None or buildings_doc is None:
        missing = [str(p) for p in (fused_dir / "roads.json", fused_dir / "buildings.json") if not p.is_file()]
        return None, f"missing fused input: {', '.join(missing)} (run tools/fuse/run.py --pilot)"

    synthetic = bool(roads_doc.get("synthetic") or buildings_doc.get("synthetic"))
    roads_sha = sha256_bytes((fused_dir / "roads.json").read_bytes())
    buildings_sha = sha256_bytes((fused_dir / "buildings.json").read_bytes())
    dem, dem_digests = load_dem(tiles_dir or DEM_DIR)
    # the manifest input hash must cover the DEM tile digests (5.3.3)
    dem_token = ",".join(f"{name}={dem_digests[name]}" for name in sorted(dem_digests)) or "no-dem"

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
    terrain_fallbacks = 0
    counts = {}
    for row in rows:
        pack_id = row["pack_id"]
        pack_path = out_dir / f"{pack_id}.dcp"
        inputs_sha = sha256_bytes(
            f"{row['row_sha256']}:{roads_sha}:{buildings_sha}:{'synthetic' if synthetic else 'data'}:{BOUNDS_VERSION}:{dem_token}".encode("utf-8")
        )
        previous = manifest["packs"].get(pack_id) or {}
        # a manifest written before bounds were added is not reusable
        complete = bool(previous) and "bounds_mm" in previous
        if not force and complete and previous.get("inputs_sha256") == inputs_sha and pack_path.is_file():
            skipped += 1
            continue

        roads = as_dcp1_records(roads_by_pack.get(pack_id, []))
        buildings = as_dcp1_records(buildings_by_pack.get(pack_id, []))
        terrain, fallbacks = terrain_record(dem, row)
        terrain_fallbacks += fallbacks
        header = dcp1.write_pack(
            pack_path,
            pack_id,
            {"road": roads, "building": buildings, "terrain": [terrain]},
            {"west": row["west"], "east": row["east"], "south": row["south"], "north": row["north"]},
            extra_header={"synthetic": True} if synthetic else None,
        )
        if previous:
            rebuilt += 1
        else:
            built += 1
        counts[pack_id] = header["record_counts"]
        bounds_mm = bounds_mm_for(row)
        manifest["packs"][pack_id] = {
            "inputs_sha256": inputs_sha,
            "pack_sha256": sha256_bytes(pack_path.read_bytes()),
            "bytes": pack_path.stat().st_size,
            "records": header["record_counts"],
            # the pack index reads these; bounds in degrees for the record, the
            # same bounds in millimetres for distance queries in the game
            "bounds_wgs84": {key: row[key] for key in ("west", "south", "east", "north")},
            "bounds_mm": bounds_mm,
            "centre_mm": [(bounds_mm[0] + bounds_mm[2]) // 2, (bounds_mm[1] + bounds_mm[3]) // 2],
        }

    manifest.update({
        "generated_by": "tools/pack/compile.py",
        "bounds_note": ("bounds_mm is the enclosing UTM rectangle of the cell's four "
                        "corners, so neighbours overlap by a few metres at the edges; "
                        "bounds_wgs84 is exact"),
        "synthetic": synthetic,
        "grid": grid_path.name,
        "inputs": {"roads.json": roads_sha, "buildings.json": buildings_sha, "dem_tiles": dem_digests},
        "pack_count": len(rows),
    })
    manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=1) + "\n", encoding="utf-8")

    report = {
        "packs": len(rows), "built": built, "rebuilt": rebuilt, "skipped": skipped,
        "synthetic": synthetic, "out_dir": str(out_dir), "counts": counts,
        "dem_tiles": sorted(dem_digests), "terrain_fallbacks": terrain_fallbacks,
    }
    return report, None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", action="store_true", help="use the pilot paths")
    ap.add_argument("--grid", default=str(GRID))
    ap.add_argument("--fused-dir", default=str(FUSED_DIR))
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    ap.add_argument("--force", action="store_true", help="rebuild packs whose inputs did not change")
    ap.add_argument("--tiles", default=str(DEM_DIR), help="SRTM .hgt directory for terrain heights (5.3.3)")
    args = ap.parse_args(argv)

    report, error = compile_packs(Path(args.grid), Path(args.fused_dir), Path(args.out_dir), args.force, Path(args.tiles))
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
    if report["dem_tiles"]:
        print(f"terrain: DEM tiles {', '.join(report['dem_tiles'])}; "
              f"{report['terrain_fallbacks']} fallback samples recorded as 0/PROC")
    else:
        print(f"terrain: no DEM tiles in {args.tiles}, heights recorded as 0/PROC (step 5.3.3 fallback)")
    print(f"compile: {report['rebuilt']} rebuilt")
    print(f"compile: {report['built']} new, {report['skipped']} skipped, wrote {report['out_dir']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
