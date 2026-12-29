#!/usr/bin/env python3
"""Stub for step 1.4.1 (coverage report). Needs the extracted pilot data.

Exits with status 2 and writes nothing, because data/clean/ does not exist yet
(step 1.2.2 is BLOCKED, see issue #4).
"""
import sys

NEEDED = "data/clean/buildings.geojson and data/clean/roads.geojson"


def main(argv):
    print("NEEDS DATA: coverage.py needs %s (steps 1.2.2 and 1.3.x not done, issue #4). Nothing written." % NEEDED)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
