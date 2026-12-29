#!/usr/bin/env python3
"""Verify a directory of DCP1 packs (step 3.4.1 Check).

Reads every *.dcp with tools/pack/dcp1.py's reader (which validates magic,
version, schema, body lengths and the body sha256) and prints
`<n> packs OK`. Exits 1 naming the first bad pack.

Usage: python3 tools/pack/verify.py out/packs/pilot
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))
import dcp1  # noqa: E402


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: verify.py <packs-dir>", file=sys.stderr)
        return 2
    packs = sorted(Path(sys.argv[1]).glob("*.dcp"))
    if not packs:
        print(f"verify: no .dcp packs in {sys.argv[1]}", file=sys.stderr)
        return 1
    for path in packs:
        try:
            dcp1.read_pack(path)
        except Exception as exc:  # noqa: BLE001 - report any bad pack plainly
            print(f"verify: FAIL {path.name}: {exc}", file=sys.stderr)
            return 1
    print(f"{len(packs)} packs OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
