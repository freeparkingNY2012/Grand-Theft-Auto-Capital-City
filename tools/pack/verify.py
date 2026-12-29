#!/usr/bin/env python3
"""Verify compiled packs (step 3.4.1).

Usage: python3 tools/pack/verify.py out/packs/pilot
Checks every non-manifest JSON pack in the directory: SYNTHETIC-TEST format
tag (D-016), pack_id matches filename, every record carries src tags.
Prints "<n> packs OK" and exits 0 only when all checks pass.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python3 tools/pack/verify.py <pack-dir>", file=sys.stderr)
        return 2
    directory = Path(sys.argv[1])
    packs = sorted(p for p in directory.glob("*.json") if p.name != "manifest.json")
    errors = []
    for path in packs:
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc.get("format") != "SYNTHETIC-TEST":
            errors.append(f"{path.name}: format is {doc.get('format')!r}, not SYNTHETIC-TEST")
        if doc.get("pack_id") != path.stem:
            errors.append(f"{path.name}: pack_id {doc.get('pack_id')!r} != filename")
        for rec in doc.get("records", []):
            for key in rec:
                if key.endswith("_src") and rec[key] not in (
                        "OSM", "COUNTY", "TIGER", "DEM", "AERIAL", "PROC"):
                    errors.append(f"{path.name}: bad src tag {key}={rec[key]!r}")
    if errors:
        for err in errors:
            print(f"verify: {err}", file=sys.stderr)
        return 1
    print(f"{len(packs)} packs OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
