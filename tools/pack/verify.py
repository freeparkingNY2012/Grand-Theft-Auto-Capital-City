#!/usr/bin/env python3
"""Verify a folder of DCP1 packs against its manifest.json (step 3.4.1).

Usage: python3 tools/pack/verify.py out/packs/pilot
For each manifest entry: the file exists, its sha256 and size match, dcp1.read_pack
accepts it (magic, body and payload checks), and the record counts match.
Prints "<N> packs OK" (N = number of packs in the manifest) and exits 0, or lists the
problems and exits 1.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402


def verify(folder: Path) -> list:
    problems = []
    mpath = folder / "manifest.json"
    if not mpath.is_file():
        return ["no manifest.json in %s" % folder]
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    for e in manifest.get("packs", []):
        path = folder / e["file"]
        if not path.is_file():
            problems.append("%s: missing" % e["file"])
            continue
        data = path.read_bytes()
        if len(data) != e["bytes"] or hashlib.sha256(data).hexdigest() != e["sha256"]:
            problems.append("%s: size or sha256 differs from manifest" % e["file"])
            continue
        try:
            got = dcp1.read_pack(data)
        except dcp1.DCP1Error as exc:
            problems.append("%s: %s" % (e["file"], exc))
            continue
        if got["counts"] != e["counts"]:
            problems.append("%s: counts %s differ from manifest %s" % (e["file"], got["counts"], e["counts"]))
    return problems


def main(argv) -> int:
    folder = Path(argv[0]) if argv else ROOT / "out" / "packs" / "pilot"
    problems = verify(folder)
    if problems:
        print("verify FAILED: " + "; ".join(problems))
        return 1
    n = len(json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["packs"])
    print("%d packs OK" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
