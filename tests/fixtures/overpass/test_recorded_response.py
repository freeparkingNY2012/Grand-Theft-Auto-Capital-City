#!/usr/bin/env python3
"""Recorded-response test for osm_client.gd (LIVE_STREAMING.md step A).

Loads a recorded Overpass JSON response from tests/fixtures/overpass/
and verifies that the record-parsing logic produces the expected records
with OSM / PROC / UNKNOWN src provenance. Runs without network.

Run: python3 -m unittest tests.fixtures.overpass.test_recorded_response
"""

import json
import math
import sys
import unittest
from pathlib import Path

# WGS84 / UTM 18N constants (same as osm_client.gd and tools/fuse/utm.py).
A = 6378137.0
F = 1.0 / 298.257223563
K0 = 0.9996
LON0 = math.radians(-75.0)
FALSE_EASTING = 500000.0
FALSE_NORTHING = 0.0

E2 = 2 * F - F * F
EP2 = E2 / (1 - E2)
_E4 = E2 * E2
_E6 = _E4 * E2
_M0 = A * (1 - E2 / 4 - 3 * _E4 / 64 - 5 * _E6 / 256)
_M2 = A * (3 * E2 / 8 + 3 * _E4 / 32 + 45 * _E6 / 1024)
_M4 = A * (15 * _E4 / 256 + 45 * _E6 / 1024)
_M6 = A * (35 * _E6 / 3072)


def _meridional_arc(phi):
    return _M0 * phi - _M2 * math.sin(2 * phi) + _M4 * math.sin(4 * phi) - _M6 * math.sin(6 * phi)


def to_utm18n(lon, lat):
    """WGS84 lon/lat (degrees) -> UTM 18N (easting, northing) metres."""
    phi = math.radians(lat)
    lam = math.radians(lon)
    sin_phi = math.sin(phi)
    cos_phi = math.cos(phi)
    tan_phi = math.tan(phi)

    n = A / math.sqrt(1 - E2 * sin_phi * sin_phi)
    t = tan_phi * tan_phi
    c = EP2 * cos_phi * cos_phi
    a = cos_phi * (lam - LON0)

    easting = FALSE_EASTING + K0 * n * (
        a
        + (1 - t + c) * a ** 3 / 6
        + (5 - 18 * t + t * t + 72 * c - 58 * EP2) * a ** 5 / 120
    )
    northing = FALSE_NORTHING + K0 * (
        _meridional_arc(phi)
        + n * tan_phi * (
            a ** 2 / 2
            + (5 - t + 9 * c + 4 * c * c) * a ** 4 / 24
            + (61 - 58 * t + t * t + 600 * c - 330 * EP2) * a ** 6 / 720
        )
    )
    return easting, northing


FIXTURE_PATH = Path(__file__).resolve().parent / "sample_response.json"


def load_fixture():
    with open(FIXTURE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_response(data):
    """Reimplement the osm_client.gd parse_response logic in Python.

    Returns {roads: [...], buildings: [...], water: [...], landuse: [...]}.
    """
    elements = data.get("elements", [])

    # Index nodes by id for coordinate lookup.
    nodes = {}
    ways = []
    for el in elements:
        etype = el.get("type", "")
        if etype == "node":
            eid = int(el.get("id", -1))
            lat = float(el.get("lat", 0))
            lon = float(el.get("lon", 0))
            nodes[eid] = (lat, lon)
        elif etype == "way":
            ways.append(el)

    roads = []
    buildings = []
    water = []
    landuse = []

    for el in ways:
        tags = el.get("tags", {}) or {}
        eid = int(el.get("id", -1))
        node_refs = el.get("nodes", []) or []

        xy = []
        valid = True
        for nid in node_refs:
            node = nodes.get(int(nid), [])
            if len(node) < 2:
                valid = False
                break
            lat, lon = node
            e, n = to_utm18n(lon, lat)
            xy.append([int(e * 1000), int(n * 1000)])

        if not valid or len(xy) < 2:
            continue

        highway = tags.get("highway")
        building = tags.get("building")
        natural = tags.get("natural", "")
        waterway = tags.get("waterway", "")
        landuse_tag = tags.get("landuse", "")

        if highway is not None:
            roads.append(_road_record(eid, tags, xy))
        elif building is not None:
            buildings.append(_building_record(eid, tags, xy))
        elif natural == "water" or waterway != "" or natural in ("riverbank", "reservoir"):
            water.append(_water_record(eid, tags, xy))
        elif landuse_tag != "":
            landuse.append(_landuse_record(eid, tags, xy))

    return {"roads": roads, "buildings": buildings, "water": water, "landuse": landuse}


def _road_record(osm_id, tags, xy):
    def s(key, default=""):
        v = tags.get(key)
        return str(v) if v is not None else default

    def opt_int(key, default=0):
        v = tags.get(key)
        if v is None:
            return default
        return int(str(v))

    def oneway_int():
        v = tags.get("oneway")
        if v is None:
            return 0
        sval = str(v).lower()
        if sval in ("yes", "true", "1"):
            return 1
        return 0

    def maxspeed_int():
        v = tags.get("maxspeed")
        if v is None:
            return 0
        sval = str(v)
        num = "".join(ch for ch in sval if ch.isdigit())
        return int(num) if num else 0

    def bool_int(key):
        v = tags.get(key)
        if v is None:
            return 0
        return 1 if str(v).lower() in ("yes", "true", "1") else 0

    highway = s("highway")
    name = s("name")
    lanes = opt_int("lanes", 0)
    oneway = oneway_int()
    maxspeed = maxspeed_int()
    width = opt_int("width", 0)
    bridge = bool_int("bridge")
    tunnel = bool_int("tunnel")
    layer = opt_int("layer", 0)
    surface = s("surface")
    sidewalk = bool_int("sidewalk")

    SRC_OSM = "OSM"
    SRC_PROC = "PROC"
    SRC_UNKNOWN = "UNKNOWN"

    return {
        "osm_id": osm_id,
        "xy": xy,
        "highway": highway,
        "name": name,
        "lanes": lanes,
        "oneway": oneway,
        "maxspeed_kmh": maxspeed,
        "src_highway": SRC_OSM,
        "src_name": SRC_OSM if name != "" else SRC_UNKNOWN,
        "src_lanes": SRC_OSM if "lanes" in tags else SRC_PROC,
        "src_oneway": SRC_OSM if "oneway" in tags else SRC_PROC,
        "src_maxspeed": SRC_OSM if "maxspeed" in tags else SRC_PROC,
        "width_mm": width,
        "bridge": bridge,
        "tunnel": tunnel,
        "layer": layer,
        "surface": surface,
        "sidewalk": sidewalk,
        "src_width": SRC_OSM if "width" in tags else SRC_PROC,
        "src_bridge": SRC_OSM if "bridge" in tags else SRC_PROC,
        "src_tunnel": SRC_OSM if "tunnel" in tags else SRC_PROC,
        "src_layer": SRC_OSM if "layer" in tags else SRC_PROC,
        "src_surface": SRC_OSM if "surface" in tags else SRC_PROC,
        "src_sidewalk": SRC_OSM if "sidewalk" in tags else SRC_PROC,
    }


def _building_record(osm_id, tags, xy):
    def s(key, default=""):
        v = tags.get(key)
        return str(v) if v is not None else default

    def opt_int(key, default=0):
        v = tags.get(key)
        if v is None:
            return default
        return int(str(v))

    SRC_OSM = "OSM"
    SRC_PROC = "PROC"
    SRC_UNKNOWN = "UNKNOWN"

    levels = opt_int("building:levels", 0)
    height_mm = levels * 3200
    name = s("name")
    height_tag = tags.get("height")

    return {
        "osm_id": osm_id,
        "xy": xy,
        "height_mm": height_mm,
        "levels": levels,
        "name": name,
        "src_height": SRC_OSM if height_tag is not None else (SRC_PROC if levels > 0 else SRC_UNKNOWN),
        "src_levels": SRC_OSM if "building:levels" in tags else SRC_PROC,
        "src_name": SRC_OSM if name != "" else SRC_UNKNOWN,
    }


def _water_record(osm_id, tags, xy):
    SRC_OSM = "OSM"
    return {
        "osm_id": osm_id,
        "xy": xy,
        "natural": str(tags.get("natural", "")),
        "waterway": str(tags.get("waterway", "")),
        "src_type": SRC_OSM,
    }


def _landuse_record(osm_id, tags, xy):
    SRC_OSM = "OSM"
    return {
        "osm_id": osm_id,
        "xy": xy,
        "landuse": str(tags.get("landuse", "")),
        "src_landuse": SRC_OSM,
    }


class RecordedResponseTest(unittest.TestCase):
    def setUp(self):
        self.data = load_fixture()
        self.records = parse_response(self.data)

    def test_fixture_is_valid_json(self):
        self.assertIsInstance(self.data, dict)
        self.assertIn("elements", self.data)
        self.assertIsInstance(self.data["elements"], list)

    def test_fixture_has_nodes_and_ways(self):
        types = [el.get("type") for el in self.data["elements"]]
        self.assertIn("node", types)
        self.assertIn("way", types)

    def test_returns_all_record_types(self):
        self.assertIsInstance(self.records, dict)
        self.assertIn("roads", self.records)
        self.assertIn("buildings", self.records)
        self.assertIn("water", self.records)
        self.assertIn("landuse", self.records)

    def test_road_record(self):
        roads = self.records["roads"]
        self.assertGreater(len(roads), 0, "expected at least one road")
        r = roads[0]
        self.assertEqual(r["osm_id"], 910111215)
        self.assertEqual(r["highway"], "residential")
        self.assertEqual(r["name"], "5th Street NW")
        self.assertEqual(r["lanes"], 2)
        self.assertEqual(r["oneway"], 0)
        self.assertEqual(r["maxspeed_kmh"], 25)
        self.assertEqual(r["surface"], "asphalt")
        # src provenance
        self.assertEqual(r["src_highway"], "OSM")
        self.assertEqual(r["src_name"], "OSM")
        self.assertEqual(r["src_lanes"], "OSM")
        self.assertEqual(r["src_oneway"], "OSM")
        self.assertEqual(r["src_maxspeed"], "OSM")
        self.assertEqual(r["src_surface"], "OSM")
        # xy has at least 2 points
        self.assertGreaterEqual(len(r["xy"]), 2)
        for pt in r["xy"]:
            self.assertEqual(len(pt), 2)
            self.assertIsInstance(pt[0], int)
            self.assertIsInstance(pt[1], int)

    def test_building_record(self):
        buildings = self.records["buildings"]
        self.assertGreater(len(buildings), 0, "expected at least one building")
        b = buildings[0]
        self.assertEqual(b["osm_id"], 910111213)
        self.assertEqual(b["height_mm"], 5 * 3200)  # 5 levels * 3.2 m
        self.assertEqual(b["levels"], 5)
        self.assertEqual(b["name"], "Example Building")
        self.assertEqual(b["src_height"], "PROC")  # derived from levels
        self.assertEqual(b["src_levels"], "OSM")
        self.assertEqual(b["src_name"], "OSM")
        self.assertGreaterEqual(len(b["xy"]), 2)

    def test_water_record(self):
        water = self.records["water"]
        self.assertGreater(len(water), 0, "expected at least one water feature")
        w = water[0]
        self.assertEqual(w["osm_id"], 910111214)
        self.assertEqual(w["natural"], "water")
        self.assertEqual(w["src_type"], "OSM")

    def test_landuse_record(self):
        landuse = self.records["landuse"]
        self.assertGreater(len(landuse), 0, "expected at least one landuse feature")
        l = landuse[0]
        self.assertEqual(l["osm_id"], 910111216)
        self.assertEqual(l["landuse"], "residential")
        self.assertEqual(l["src_landuse"], "OSM")

    def test_xy_coordinates_are_utm_mm(self):
        # All records should have xy in int64 millimetres (EPSG:32618).
        for rtype in ("roads", "buildings", "water", "landuse"):
            for rec in self.records[rtype]:
                for pt in rec["xy"]:
                    x, y = pt
                    # DC area: easting ~300-400 km, northing ~4.3 million m
                    # In millimetres: ~3e8 to ~4e8 easting, ~4.3e9 northing
                    self.assertGreater(x, 200_000_000, f"easting too small: {x}")
                    self.assertLess(x, 500_000_000, f"easting too large: {x}")
                    self.assertGreater(y, 4_000_000_000, f"northing too small: {y}")
                    self.assertLess(y, 4_600_000_000, f"northing too large: {y}")

    def test_no_unknown_src_for_osm_data(self):
        # Everything in the fixture comes from OSM, so no UNKNOWN src tags.
        for rtype in ("roads", "buildings", "water", "landuse"):
            for rec in self.records[rtype]:
                for key, value in rec.items():
                    if key.startswith("src_") and isinstance(value, str):
                        self.assertIn(value, ("OSM", "PROC"), f"{key}={value} in {rtype}")


if __name__ == "__main__":
    unittest.main()
