#!/usr/bin/env python3
"""Verify every .dcp1 pack in a directory with the Python reader.

Usage: python3 tools/pack/verify.py out/packs/pilot
Prints "<n> packs OK" and exits 0 when all packs read back cleanly.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dcp1  # noqa: E402


def main():
    if len(sys.argv) != 2:
        print("usage: python3 tools/pack/verify.py <packs-dir>")
        return 2
    packs = sorted(Path(sys.argv[1]).glob("*.dcp1"))
    if not packs:
        print("verify FAIL: no packs found")
        return 1
    for path in packs:
        try:
            dcp1.read_pack(str(path))
        except Exception as exc:  # noqa: BLE001 - report any corrupt pack
            print(f"verify FAIL: {path.name}: {exc}")
            return 1
    print(f"{len(packs)} packs OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
