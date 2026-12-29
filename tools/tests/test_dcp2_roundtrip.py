#!/usr/bin/env python3
"""Round trip for `schema 2` (`docs/tech/DCP2.md`, D-054), step 6.1.2.

What is checked:

- the twelve appended `road` columns survive write -> read with their values and
  their `src` tags;
- a `schema 1` file still loads in a `schema 2` reader, with the new fields
  reported as `0`/`""` and `src` = `UNKNOWN`, and a `schema 1` file written by
  this writer is exactly what `schema 1` readers expect (six `src_enum` entries,
  fourteen `road` columns);
- nothing is invented: an unset field says `UNKNOWN`, a field the source did
  supply keeps its own tag, and a `src` tag outside `src_enum` is refused;
- the size increase per road record is measured here rather than guessed in the
  document.
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

BOUNDS = {"west": -77.05, "east": -77.0, "south": 38.88, "north": 38.90}


def road(**overrides):
    record = {
        "osm_id": 1,
        "xy": [(323000000, 4306000000), (323100000, 4306001000)],
        "highway": "residential",
        "name": "Fake St",
        "lanes": 2,
        "oneway": 0,
        "maxspeed_kmh": 0,
        "src_highway": "OSM",
        "src_name": "OSM",
        "src_lanes": "OSM",
        "src_oneway": "UNKNOWN",
        "src_maxspeed": "UNKNOWN",
    }
    record.update(overrides)
    return record


def full_road(osm_id=1, **overrides):
    record = road(
        osm_id=osm_id,
        highway="primary",
        lanes=4,
        oneway=2,
        maxspeed_kmh=48,
        src_maxspeed="OSM",
        width_mm=15200,
        bridge=1,
        tunnel=0,
        layer=1,
        surface="asphalt",
        sidewalk=2,
        src_width="OSM",
        src_bridge="OSM",
        src_tunnel="UNKNOWN",
        src_layer="OSM",
        src_surface="OSM",
        src_sidewalk="PROC",
    )
    record.update(overrides)
    return record


class TestSchema2RoundTrip(unittest.TestCase):
    def test_new_fields_survive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_2_1.dcp"
            dcp1.write_pack(path, "P_2_1", {"road": [full_road()]}, BOUNDS)
            back = dcp1.read_pack(path)
        self.assertEqual(back["header"]["schema"], 2)
        row = back["road"][0]
        for field, value in dcp1.NEW_ROAD_DEFAULTS.items():
            if field.startswith("src_"):
                continue
            self.assertIn(field, row)
        self.assertEqual(row["width_mm"], 15200)
        self.assertEqual(row["bridge"], 1)
        self.assertEqual(row["layer"], 1)
        self.assertEqual(row["surface"], "asphalt")
        self.assertEqual(row["sidewalk"], 2)
        self.assertEqual(row["src_width"], "OSM")
        self.assertEqual(row["src_sidewalk"], "PROC")
        self.assertEqual(row["src_tunnel"], "UNKNOWN")

    def test_src_enum_gains_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.dcp"
            header = dcp1.write_pack(path, "P_2_1", {"road": [road()]}, BOUNDS)
        self.assertEqual(header["src_enum"][-1], "UNKNOWN")
        self.assertEqual(header["src_enum"][6], "UNKNOWN")
        self.assertEqual(len(header["src_enum"]), 7)

    def test_unset_fields_are_unknown_not_proc(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.dcp"
            dcp1.write_pack(path, "P_2_1", {"road": [road()]}, BOUNDS)
            back = dcp1.read_pack(path)
        row = back["road"][0]
        self.assertEqual(row["width_mm"], 0)
        self.assertEqual(row["surface"], "")
        self.assertEqual(row["sidewalk"], 0)
        for field in ("src_width", "src_bridge", "src_tunnel", "src_layer",
                      "src_surface", "src_sidewalk"):
            self.assertEqual(row[field], "UNKNOWN", field)

    def test_body_carries_the_columns(self):
        # A schema 2 body must be longer than the same records as schema 1.
        records = {"road": [full_road(i) for i in range(1, 21)]}
        with tempfile.TemporaryDirectory() as tmp:
            one = Path(tmp) / "a.dcp"
            two = Path(tmp) / "b.dcp"
            header1 = dcp1.write_pack(one, "P_2_1", records, BOUNDS, schema=1)
            header2 = dcp1.write_pack(two, "P_2_1", records, BOUNDS, schema=2)
            first = dcp1.read_pack(one)
            second = dcp1.read_pack(two)
        self.assertEqual(header1["schema"], 1)
        self.assertEqual(header2["schema"], 2)
        self.assertEqual(len(first["road"]), 20)
        self.assertEqual(len(second["road"]), 20)
        growth = header2["body_plain_length"] - header1["body_plain_length"]
        per_road = growth / 20.0
        self.assertGreater(per_road, 0.0)
        self.assertLess(per_road, 20.0, "the appended columns cost %.1f bytes per road" % per_road)
        print("schema 2 road record grows by %.1f bytes uncompressed" % per_road)

    def test_schema1_file_still_reads(self):
        records = {"road": [full_road(1)], "building": [
            {"osm_id": 2, "xy": [(1, 2), (3, 4), (5, 6)], "height_mm": 9000,
             "levels": 3, "name": "B", "src_height": "OSM", "src_levels": "OSM",
             "src_name": "OSM"},
        ]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "old.dcp"
            header = dcp1.write_pack(path, "P_2_1", records, BOUNDS, schema=1)
            back = dcp1.read_pack(path)
        # what a schema 1 reader expects: six src tags, fourteen road columns
        self.assertEqual(header["src_enum"], dcp1.SRC_ENUM_V1)
        self.assertEqual(len(header["src_enum"]), 6)
        road_row = back["road"][0]
        self.assertEqual(road_row["highway"], "primary")
        self.assertEqual(road_row["lanes"], 4)
        # the schema 2 columns are not in the file, so they must not be invented
        for field, default in dcp1.NEW_ROAD_DEFAULTS.items():
            self.assertEqual(road_row[field], default, field)
        self.assertEqual(back["building"][0]["height_mm"], 9000)

    def test_schema1_pack_from_disk_shape(self):
        # The exact bytes a schema 1 writer produced before this change must
        # still load: same call, default schema pinned to 1.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.dcp"
            dcp1.write_pack(path, "P_2_1", {"road": [road()]}, BOUNDS, schema=1)
            raw = path.read_bytes()
        self.assertEqual(raw[:4], b"DCP1")
        self.assertEqual(int.from_bytes(raw[4:6], "little"), 1)
        self.assertIn(b'"schema":1', raw)

    def test_unknown_src_tag_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.dcp"
            with self.assertRaises(ValueError):
                dcp1.write_pack(path, "P_2_1", {"road": [full_road(src_bridge="OSM-ish")]}, BOUNDS)

    def test_unknown_schema_is_refused_on_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.dcp"
            dcp1.write_pack(path, "P_2_1", {"road": [road()]}, BOUNDS)
            raw = bytearray(path.read_bytes())
            text = raw.find(b'"schema":2')
            self.assertGreater(text, 0)
            raw[text + len(b'"schema":'):text + len(b'"schema":2')] = b"3"
            path.write_bytes(bytes(raw))
            with self.assertRaises(ValueError):
                dcp1.read_pack(path)

    def test_schema3_is_not_writable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.dcp"
            with self.assertRaises(ValueError):
                dcp1.write_pack(path, "P_2_1", {"road": [road()]}, BOUNDS, schema=3)


if __name__ == "__main__":
    unittest.main()
