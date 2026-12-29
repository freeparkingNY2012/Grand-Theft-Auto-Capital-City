#!/usr/bin/env python3
"""Stub for backlog steps 1.3.2 (roads) and 1.3.3 (buildings).

Real extraction needs the DC OSM extract from step 1.2.2
(data/raw/district-of-columbia-latest.osm.pbf), which is not in this
sandbox (issue #4). Until that file exists this stub exits 2 with a
"needs data" message and writes nothing. It must not invent data.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PBF = ROOT / "data" / "raw" / "district-of-columbia-latest.osm.pbf"


def main(argv):
    if len(argv) != 2 or argv[1] not in ("roads", "buildings"):
        print("needs data: usage: extract_pilot.py roads|buildings "
              "(stub; needs the step 1.2.2 extract first)", file=sys.stderr)
        return 2
    if not PBF.is_file():
        print(f"needs data: {PBF.relative_to(ROOT)} not found "
              "(step 1.2.2 download blocked, issue #4); "
              "extraction not run, no data invented", file=sys.stderr)
        return 2
    print("needs data: extract present but extraction is not implemented "
          "in this stub yet (steps 1.3.2/1.3.3)", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
