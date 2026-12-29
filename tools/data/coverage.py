#!/usr/bin/env python3
"""Stub for backlog step 1.4.1 (coverage report).

Real coverage needs data/clean/roads.geojson and buildings.geojson from
steps 1.3.2/1.3.3, which need the step 1.2.2 extract (issue #4). Until
those files exist this stub exits 2 with a "needs data" message and
writes no report. It must not invent percentages.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NEEDED = [
    ROOT / "data" / "clean" / "roads.geojson",
    ROOT / "data" / "clean" / "buildings.geojson",
]


def main(argv):
    missing = [p.relative_to(ROOT) for p in NEEDED if not p.is_file()]
    if missing:
        print("needs data: " + ", ".join(str(m) for m in missing) +
              " not found (steps 1.3.2/1.3.3 need the 1.2.2 extract, "
              "issue #4); no report written", file=sys.stderr)
        return 2
    print("needs data: clean geojson present but coverage is not "
          "implemented in this stub yet (step 1.4.1)", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
