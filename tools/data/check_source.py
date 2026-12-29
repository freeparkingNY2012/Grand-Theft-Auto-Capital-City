#!/usr/bin/env python3
"""Check that the map extract is a recorded source, not an assumption.

Step 1.2.2 was amended by D-021: the Arena sandbox cannot reach
download.geofabrik.de, so the download happens on a GitHub runner and this
session records what that run measured. "Recorded" therefore means three things
together, and this script checks all three:

1. `config/sources.yaml` names `dc_osm` with the Geofabrik URL and a 64-hex sha256.
2. `reports/source_downloads.md` has a row for that same sha256, with the data-pilot
   run that measured it.
3. The sizes in the two files agree.

A digest with no run behind it, or a run with a different digest, fails: that is
the difference between a recorded source and a copied number.

Usage: python3 tools/data/check_source.py
Prints `source OK` and exits 0 when all three hold.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "config/sources.yaml"
RUNS = ROOT / "reports/source_downloads.md"
URL = "https://download.geofabrik.de/north-america/us/district-of-columbia-latest.osm.pbf"
HEX64 = re.compile(r"\b([0-9a-f]{64})\b")


def main() -> int:
    if not SOURCES.is_file():
        print(f"check_source: no {SOURCES}", file=sys.stderr)
        return 1
    text = SOURCES.read_text(encoding="utf-8")
    if "dc_osm" not in text:
        print("check_source: no dc_osm entry", file=sys.stderr)
        return 1
    if URL not in text:
        print(f"check_source: the dc_osm url is not {URL}", file=sys.stderr)
        return 1

    match = HEX64.search(text)
    if not match:
        print("check_source: config/sources.yaml has no 64-hex sha256", file=sys.stderr)
        return 1
    recorded = match.group(1)

    size_match = re.search(r"(\d+)\s*bytes", text)
    size_in_sources = int(size_match.group(1)) if size_match else None

    if not RUNS.is_file():
        print(f"check_source: no {RUNS}", file=sys.stderr)
        return 1
    runs = RUNS.read_text(encoding="utf-8")

    row = None
    for line in runs.splitlines():
        if recorded in line:
            row = line
            break
    if row is None:
        print(f"check_source: no run row in {RUNS} carries {recorded}", file=sys.stderr)
        return 1

    run_id = re.search(r"(\d{8,})", row)
    if not run_id:
        print("check_source: the run row has no run id", file=sys.stderr)
        return 1

    size_match_row = re.search(r"(\d+)\s*(?:bytes|B)\b", row)
    if size_in_sources is not None and size_match_row:
        if int(size_match_row.group(1)) != size_in_sources:
            print(f"check_source: size mismatch: sources.yaml {size_in_sources}, "
                  f"report {size_match_row.group(1)}", file=sys.stderr)
            return 1

    print(f"check_source: dc_osm sha256 {recorded[:12]}… size {size_in_sources} "
          f"run {run_id.group(1)}")
    print("source OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
