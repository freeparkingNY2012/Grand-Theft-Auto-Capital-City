#!/usr/bin/env python3
"""Stub for steps 1.3.2 and 1.3.3 (extract roads and buildings from the DC PBF).

Not implemented yet: the input file data/raw/district-of-columbia-latest.osm.pbf
does not exist (step 1.2.2 is BLOCKED, see issue #4). This stub exits with
status 2 so no Check that depends on the output can pass by accident.
"""
import sys

PBF = "data/raw/district-of-columbia-latest.osm.pbf"


def main(argv):
    print("NEEDS DATA: extract_pilot.py needs %s (step 1.2.2 is BLOCKED, issue #4). Nothing written." % PBF)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
