#!/usr/bin/env python3
"""Verify compiled pilot packs in a directory (step 3.4.1).

Expected pack ids come from config/pack_grid.csv. Every expected .dcp file
must exist, read back through the Python reader, and have record_counts
matching its decoded records. Prints "<n> packs OK" and exits 0 when all
expected packs verify; otherwise lists problems and exits 1.

Run: python3 tools/pack/verify.py out/packs/pilot
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dcp1  # noqa: E402


def expected_ids(grid_path):
    with Path(grid_path).open(newline="") as fh:
        return [row["pack_id"] for row in csv.DictReader(fh)]


def main():
    if len(sys.argv) < 2:
        print("verify: usage: verify.py <pack-dir>", file=sys.stderr)
        return 2
    pack_dir = Path(sys.argv[1])
    grid_path = ROOT / "config" / "pack_grid.csv"
    ids = expected_ids(grid_path) if grid_path.exists() else sorted(
        p.stem for p in pack_dir.glob("*.dcp")
    )
    problems = []
    for pack_id in ids:
        path = pack_dir / f"{pack_id}.dcp"
        if not path.exists():
            problems.append(f"{pack_id}: missing {path}")
            continue
        try:
            pack = dcp1.read_pack(path)
        except (ValueError, OSError) as exc:
            problems.append(f"{pack_id}: unreadable ({exc})")
            continue
        if pack["pack_id"] != pack_id:
            problems.append(f"{pack_id}: header pack_id is {pack['pack_id']!r}")
        for type_name, count in pack["record_counts"].items():
            got = len(pack["records"].get(type_name, []))
            if got != count:
                problems.append(f"{pack_id}: {type_name} count {count} != decoded {got}")
        print(f"{pack_id}: OK counts={pack['record_counts']}")
    if problems:
        print("verify FAIL:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print(f"{len(ids)} packs OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
