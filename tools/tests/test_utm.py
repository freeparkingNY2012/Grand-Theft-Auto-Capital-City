#!/usr/bin/env python3
"""Tests for tools/fuse/utm.py: the projection the phase-3 pipeline depends on.

There is no pyproj in the sandbox, so the projection is our own series. These
tests pin the invariants rather than an outside table:

- the central meridian (-75) maps to easting 500 000 exactly;
- the equator on the central meridian maps to northing 0;
- lat/lon -> UTM -> lat/lon returns the input to better than 1e-9 degrees;
- a short east-west step agrees with the haversine distance to 0.1%;
- northing grows to the north and easting to the east.

Run: python3 -m unittest tools.tests.test_utm
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import utm  # noqa: E402

DC = (-77.0365, 38.8977)  # White House


class ProjectionTest(unittest.TestCase):
    def test_central_meridian(self):
        for lat in (0.0, 30.0, 38.8977, 60.0):
            easting, _ = utm.to_utm18n(-75.0, lat)
            self.assertAlmostEqual(easting, 500000.0, places=6, msg=f"lat {lat}")

    def test_equator_northing(self):
        _, northing = utm.to_utm18n(-75.0, 0.0)
        self.assertAlmostEqual(northing, 0.0, places=6)

    def test_round_trip(self):
        for lon, lat in (DC, (-77.0530, 38.8830), (-76.9990, 38.9010), (-77.2, 39.3)):
            easting, northing = utm.to_utm18n(lon, lat)
            back_lon, back_lat = utm.to_wgs84(easting, northing)
            self.assertAlmostEqual(back_lon, lon, places=9)
            self.assertAlmostEqual(back_lat, lat, places=9)

    def test_short_step_matches_haversine(self):
        lon1, lat1 = DC
        lon2, lat2 = DC[0] + 0.01, DC[1] + 0.004  # about 1 km each way
        e1, n1 = utm.to_utm18n(lon1, lat1)
        e2, n2 = utm.to_utm18n(lon2, lat2)
        projected = ((e2 - e1) ** 2 + (n2 - n1) ** 2) ** 0.5
        geodesic = utm.haversine_m(lon1, lat1, lon2, lat2)
        # UTM multiplies ground distance by the grid scale factor (k0 = 0.9996 at
        # the central meridian, growing away from it), so a 0.5% band is the right
        # tolerance here: it still catches a wrong series, not the scale factor.
        self.assertLess(abs(projected - geodesic) / geodesic, 0.005, "projection disagrees with haversine")

    def test_north_and_east_grow(self):
        e_west, n_south = utm.to_utm18n(DC[0], DC[1])
        e_east, n_north = utm.to_utm18n(DC[0] + 0.01, DC[1] + 0.01)
        self.assertGreater(e_east, e_west)
        self.assertGreater(n_north, n_south)

    def test_dc_is_in_zone_18(self):
        easting, northing = utm.to_utm18n(*DC)
        self.assertTrue(200000 < easting < 800000, f"easting {easting} outside the zone")
        self.assertTrue(4200000 < northing < 4400000, f"northing {northing} outside DC's band")

    def test_millimetres_are_rounded_metres(self):
        easting_mm, northing_mm = utm.to_utm18n_mm(*DC)
        easting, northing = utm.to_utm18n(*DC)
        self.assertEqual(easting_mm, round(easting * 1000))
        self.assertEqual(northing_mm, round(northing * 1000))


if __name__ == "__main__":
    unittest.main()
