#!/usr/bin/env python3
"""Stub for step 1.4.2 (draw the pilot map as a PNG). Needs the extracted pilot data.

Usage (once implemented): python3 tools/data/plot_pilot.py out/preview/pilot_map.png
Exits with status 2 and writes no PNG, because data/clean/ does not exist yet
(step 1.2.2 is BLOCKED, see issue #4).
"""
import sys

NEEDED = "data/clean/buildings.geojson and data/clean/roads.geojson"


def main(argv):
    out = argv[0] if argv else "out/preview/pilot_map.png"
    print("NEEDS DATA: plot_pilot.py would write %s but needs %s (issue #4). Nothing written." % (out, NEEDED))
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
