#!/usr/bin/env python3
"""Writer test for tools/pack/dcp1.py (step 2.3.2).

Writes a pack with two fake roads and checks the first 4 bytes are the
DCP1 magic. Run: python3 -m unittest tools/tests/test_dcp1_writer.py
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402


class WriterTest(unittest.TestCase):
    def test_magic_bytes(self):
        records = {
            "road": [
                {"id": 101, "name": "Fake Street A", "lanes": 2},
                {"id": 205, "name": "Fake Street B", "lanes": 4},
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fake.dcp"
            dcp1.write_pack(path, "P_0_0", records)
            self.assertEqual(path.read_bytes()[:4], b"DCP1")


if __name__ == "__main__":
    unittest.main()
