#!/usr/bin/env python3
"""Tests for the DCP1 writer, step 2.3.2.

The step asks for one test — two fake roads in, `DCP1` at the front out — and the
rest of the file checks the parts of the header a reader will actually trust: the
version, the header length, the counts and the body hash.

Run: python3 -m unittest tools.tests.test_dcp1_writer
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

BOUNDS = {"west": -77.053, "south": 38.883, "east": -77.0395, "north": 38.892}


def two_roads():
    return {"road": [
        {"osm_id": 101, "class": 3, "lanes": 4, "lanes_src": 1, "oneway": 0,
         "maxspeed_kph": 48, "maxspeed_src": 1, "name": "Constitution Ave NW",
         "name_src": 1, "geom": [[1000, 2000], [1100, 2050], [1200, 2060]]},
        {"osm_id": 102, "class": 6, "lanes": 0, "lanes_src": 0, "oneway": 1,
         "maxspeed_kph": 0, "maxspeed_src": 0, "name": "", "name_src": 0,
         "geom": [[1000, 2000], [1000, 2100]]},
    ]}


class WriterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.path = self.tmp / "P_0_0.dcp1"

    def test_two_roads_start_with_the_magic(self):
        dcp1.write_pack(self.path, "P_0_0", two_roads(), bounds=BOUNDS)
        self.assertTrue(self.path.is_file())
        self.assertEqual(self.path.read_bytes()[:4], b"DCP1")

    def test_header_is_readable_json_with_the_declared_length(self):
        dcp1.write_pack(self.path, "P_0_0", two_roads(), bounds=BOUNDS)
        blob = self.path.read_bytes()
        (version,) = struct.unpack_from("<H", blob, 4)
        (header_len,) = struct.unpack_from("<I", blob, 6)
        self.assertEqual(version, dcp1.VERSION)
        header = json.loads(blob[10:10 + header_len].decode("utf-8"))
        self.assertEqual(header["pack_id"], "P_0_0")
        self.assertEqual(header["counts"], {"building": 0, "road": 2})
        self.assertEqual(header["record_types"], ["building", "road"])
        self.assertEqual(header["bounds"]["west"], BOUNDS["west"])
        self.assertEqual(header["strings"][0], "", "index 0 must mean 'no name'")
        self.assertIn("Constitution Ave NW", header["strings"])

    def test_body_hash_matches_the_uncompressed_body(self):
        dcp1.write_pack(self.path, "P_0_0", two_roads(), bounds=BOUNDS)
        blob = self.path.read_bytes()
        (header_len,) = struct.unpack_from("<I", blob, 6)
        header = json.loads(blob[10:10 + header_len].decode("utf-8"))
        body = zlib.decompress(blob[10 + header_len:])
        self.assertEqual(len(body), header["body_bytes"])
        self.assertEqual(hashlib.sha256(body).hexdigest(), header["body_sha256"])
        self.assertEqual(dcp1.body_sha256(self.path), header["body_sha256"])

    def test_compressed_body_is_smaller_than_the_columns(self):
        # one column is 8 bytes per value; the whole file must be well under that
        dcp1.write_pack(self.path, "P_0_0", two_roads(), bounds=BOUNDS)
        header_len = struct.unpack_from("<I", self.path.read_bytes(), 6)[0]
        uncompressed_columns = 8 * (2 * len(dcp1.FIELDS["road"]) + (2 + 1) + (2 + 1) + 5 + 5)
        self.assertLess(self.path.stat().st_size - 10 - header_len, uncompressed_columns)

    def test_a_road_geometry_must_be_a_list_of_vertices(self):
        bad = {"road": [{"osm_id": 1, "geom": [1, 2]}]}
        with self.assertRaises(dcp1.Dcp1Error):
            dcp1.write_pack(self.path, "P_0_0", bad, bounds=BOUNDS)


if __name__ == "__main__":
    unittest.main()
