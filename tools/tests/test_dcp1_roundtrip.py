#!/usr/bin/env python3
"""Round-trip and determinism tests for DCP1, step 2.4.2.

Three things are being protected here:
1. every value that goes in comes back out unchanged (including holes in a
   building, an empty name, a record with no geometry at all, and an empty pack);
2. writing the same records twice gives byte-identical files, so a rebuild that
   changed nothing cannot look like a change;
3. a body that does not match its hash, a short body and trailing rubbish are
   refused instead of being half-read.

Run: python3 -m unittest tools.tests.test_dcp1_roundtrip
"""

from __future__ import annotations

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


def sample_records():
    return {
        "road": [
            {"osm_id": 101, "class": dcp1.ROAD_CLASS["primary"], "lanes": 4,
             "lanes_src": dcp1.SRC["OSM"], "oneway": 0, "maxspeed_kph": 48,
             "maxspeed_src": dcp1.SRC["OSM"], "name": "Constitution Ave NW",
             "name_src": dcp1.SRC["OSM"],
             "geom": [[1000, 2000], [1100, 2050], [1200, 2060]]},
            {"osm_id": 102, "class": dcp1.ROAD_CLASS["residential"], "lanes": 0,
             "lanes_src": dcp1.SRC["PROC"], "oneway": 1, "maxspeed_kph": 0,
             "maxspeed_src": dcp1.SRC["PROC"], "name": "", "name_src": dcp1.SRC["PROC"],
             "geom": [[1000, 2000], [1000, 2100]]},
            # a road with no geometry at all: must survive as an empty vertex list
            {"osm_id": 103, "class": 0, "lanes": 2, "lanes_src": 0, "oneway": 0,
             "maxspeed_kph": 30, "maxspeed_src": 0, "name": "", "name_src": 0,
             "geom": []},
        ],
        "building": [
            {"osm_id": 201, "levels": 3, "levels_src": 1, "height_mm": 11000,
             "height_mm_src": 0, "name": "15th St NW", "name_src": 1,
             "geom": [[[0, 0], [10000, 0], [10000, 8000], [0, 8000], [0, 0]],
                      [[2000, 2000], [3000, 2000], [3000, 3000], [2000, 2000]]]},
            {"osm_id": 202, "levels": 0, "levels_src": 0, "height_mm": 0,
             "height_mm_src": 0, "name": "", "name_src": 0, "geom": []},
        ],
    }


class RoundTripTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.path = self.tmp / "P_1_0.dcp1"

    def write(self, records=None, path=None):
        return dcp1.write_pack(path or self.path, "P_1_0", records or sample_records(),
                               bounds=BOUNDS, cell_km=(1.170, 0.995))

    def test_every_value_comes_back(self):
        self.write()
        pack = dcp1.read_pack(self.path)
        written = sample_records()
        for kind in dcp1.RECORD_TYPES:
            self.assertEqual(len(pack["records"][kind]), len(written[kind]), kind)
            for got, want in zip(pack["records"][kind], written[kind]):
                for field in dcp1.FIELDS[kind]:
                    self.assertEqual(got[field], want[field],
                                     f"{kind}.{field}: {got[field]!r} != {want[field]!r}")
                self.assertEqual(got["geom"], want["geom"], f"{kind}.geom")

    def test_the_same_records_give_the_same_bytes(self):
        other = self.tmp / "again.dcp1"
        self.write()
        self.write(path=other)
        self.assertEqual(other.read_bytes(), self.path.read_bytes(),
                         "a rebuild that changed nothing must not change the file")

    def test_header_counts_and_geometry_totals(self):
        header = self.write()
        self.assertEqual(header["counts"], {"building": 2, "road": 3})
        # building 201 has two rings (outer 5 vertices + hole 4) and building 202 none
        self.assertEqual(header["geometry"]["building"], {"parts": 2, "vertices": 9})
        # road: 1 + 1 + 0 parts; 3 + 2 + 0 vertices
        self.assertEqual(header["geometry"]["road"], {"parts": 2, "vertices": 5})

    def test_an_empty_pack_round_trips(self):
        self.write({"road": [], "building": []})
        pack = dcp1.read_pack(self.path)
        self.assertEqual(pack["records"], {"building": [], "road": []})
        self.assertEqual(pack["header"]["counts"], {"building": 0, "road": 0})

    def test_a_tampered_header_hash_is_refused(self):
        self.write()
        blob = bytearray(self.path.read_bytes())
        (header_len,) = struct.unpack_from("<I", blob, 6)
        header = json.loads(bytes(blob[10:10 + header_len]).decode("utf-8"))
        header["body_sha256"] = "0" * 64
        new_header = json.dumps(header, sort_keys=True, separators=(",", ":")).encode()
        tampered = (bytes(blob[:6]) + struct.pack("<I", len(new_header)) + new_header
                    + bytes(blob[10 + header_len:]))
        bad = self.tmp / "tampered.dcp1"
        bad.write_bytes(tampered)
        with self.assertRaises(dcp1.Dcp1Error) as caught:
            dcp1.read_pack(bad)
        self.assertIn("hash", str(caught.exception))

    def test_a_truncated_pack_is_refused(self):
        self.write()
        blob = self.path.read_bytes()
        short = self.tmp / "short.dcp1"
        short.write_bytes(blob[:-20])
        with self.assertRaises(dcp1.Dcp1Error):
            dcp1.read_pack(short)

    def test_trailing_bytes_are_refused(self):
        header = self.write()
        body = bytearray(zlib.decompress(
            self.path.read_bytes()[10 + struct.unpack_from("<I", self.path.read_bytes(), 6)[0]:]))
        # a body with one extra byte: the header still says what it said, so the
        # reader must notice that the columns did not use it all up
        import hashlib
        body += b"\x01"
        header = dict(header)
        header["body_bytes"] = len(body)
        header["body_sha256"] = hashlib.sha256(bytes(body)).hexdigest()
        new_header = json.dumps(header, sort_keys=True, separators=(",", ":")).encode()
        long_pack = self.tmp / "long.dcp1"
        long_pack.write_bytes(dcp1.MAGIC + struct.pack("<H", dcp1.VERSION)
                              + struct.pack("<I", len(new_header)) + new_header
                              + zlib.compress(bytes(body), 9))
        with self.assertRaises(dcp1.Dcp1Error) as caught:
            dcp1.read_pack(long_pack)
        self.assertIn("left over", str(caught.exception))

    def test_not_a_pack(self):
        junk = self.tmp / "junk.dcp1"
        junk.write_bytes(b"XXXX" + b"\x00" * 40)
        with self.assertRaises(dcp1.Dcp1Error) as caught:
            dcp1.read_pack(junk)
        self.assertIn("not a pack", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
