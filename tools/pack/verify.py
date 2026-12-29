#!/usr/bin/env python3
"""Verify compiled DCP1 packs (step 3.4.1).

Reads every .pack file in the given directory, checks the magic, header, and
body sha256, and prints "<N> packs OK" where N is the number of packs
verified. Exits non-zero if any pack fails.

Standard library only.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))
import dcp1  # noqa: E402


def main(directory):
    packs = sorted(f for f in os.listdir(directory) if f.endswith(".pack"))
    if not packs:
        print("0 packs OK")
        return 1
    failures = 0
    for name in packs:
        path = os.path.join(directory, name)
        try:
            dcp1.read_pack(path)
        except Exception as exc:
            print(f"FAIL {name}: {exc}")
            failures += 1
    if failures:
        print(f"{len(packs) - failures} packs OK, {failures} FAILED")
        return 1
    print(f"{len(packs)} packs OK")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: verify.py <packs-dir>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
