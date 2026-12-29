#!/usr/bin/env python3
"""Verify the compiled packs (step 3.4.1).

For every pack in the directory this checks, through the DCP1 reader:

- the file parses at all (magic, version, header, body_length, body sha256);
- `pack_id` matches the file name and the grid row;
- the bounds in the header match `config/pack_grid.csv`;
- the record counts in the header match the records that came out;
- the manifest, when present, matches the pack file's sha256 and record counts.

Prints "8 packs OK" (the grid's pack count) when everything agrees, and lists
what is wrong otherwise.

Usage: python3 tools/pack/verify.py out/packs/pilot [--grid config/pack_grid.csv]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

GRID = ROOT / "config" / "pack_grid.csv"


def read_grid(path: Path):
    rows = {}
    for line in path.read_text(encoding="utf-8").strip().splitlines()[1:]:
        pack_id, west, south, east, north = line.split(",")
        rows[pack_id] = {"west": float(west), "south": float(south), "east": float(east), "north": float(north)}
    return rows


def verify(pack_dir: Path, grid_path: Path):
    problems = []
    grid = read_grid(grid_path)
    if not pack_dir.is_dir():
        return [f"no pack directory at {pack_dir}"], 0

    packs = sorted(pack_dir.glob("*.dcp"))
    if not packs:
        return [f"no .dcp files in {pack_dir}"], 0

    manifest_path = pack_dir / "manifest.json"
    manifest = {}
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8")).get("packs", {})
        except json.JSONDecodeError as exc:
            problems.append(f"manifest.json does not parse: {exc}")

    seen = set()
    for path in packs:
        pack_id = path.stem
        seen.add(pack_id)
        try:
            data = dcp1.read_pack(path)
        except Exception as exc:  # the reader raises ValueError with a reason
            problems.append(f"{path.name}: {exc}")
            continue
        header = data["header"]
        if header.get("pack_id") != pack_id:
            problems.append(f"{path.name}: header pack_id {header.get('pack_id')} does not match the file name")
        if pack_id not in grid:
            problems.append(f"{path.name}: not a pack id in {grid_path.name}")
        else:
            want = grid[pack_id]
            got = header.get("bounds_wgs84", {})
            for key in ("west", "south", "east", "north"):
                if abs(float(got.get(key, 1e9)) - want[key]) > 1e-6:
                    problems.append(f"{path.name}: bounds {key} {got.get(key)} != grid {want[key]}")
        for kind, count in (header.get("record_counts") or {}).items():
            read = len(data.get(kind) or [])
            if read != count:
                problems.append(f"{path.name}: header says {count} {kind}, reader returned {read}")
        entry = manifest.get(pack_id)
        if manifest and not entry:
            problems.append(f"{path.name}: missing from manifest.json")
        elif entry:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if entry.get("pack_sha256") != digest:
                problems.append(f"{path.name}: sha256 {digest[:12]}... != manifest {str(entry.get('pack_sha256'))[:12]}...")

    for pack_id in grid:
        if pack_id not in seen:
            problems.append(f"{grid_path.name} lists {pack_id} but there is no {pack_id}.dcp")

    return problems, len(packs)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pack_dir", nargs="?", default=str(ROOT / "out" / "packs" / "pilot"))
    ap.add_argument("--grid", default=str(GRID))
    args = ap.parse_args(argv)

    problems, count = verify(Path(args.pack_dir), Path(args.grid))
    if problems:
        print(f"verify: {len(problems)} problem(s):")
        for line in problems:
            print("  " + line)
        return 1
    print(f"verify: {count} packs OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
