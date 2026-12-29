#!/usr/bin/env python3
"""Test the DCP1 writer: a written pack starts with the magic 'DCP1'."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))

import dcp1  # noqa: E402


class TestDcp1Writer(unittest.TestCase):
    def test_pack_starts_with_magic(self):
        records = [
            {
                "way_id": 1,
                "highway": "primary",
                "name": "Constitution Ave",
                "lanes": 4,
                "oneway": False,
                "maxspeed": 50,
                "node_east": 100,
                "node_north": 200,
            },
            {
                "way_id": 2,
                "highway": "secondary",
                "name": "Independence Ave",
                "lanes": 2,
                "oneway": True,
                "maxspeed": 40,
                "node_east": 150,
                "node_north": 250,
            },
        ]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "test.dcp1")
            dcp1.write_pack(path, "P_0_0", records)
            with open(path, "rb") as fh:
                head = fh.read(4)
            self.assertEqual(head, b"DCP1")


if __name__ == "__main__":
    unittest.main()
