#!/usr/bin/env python3
"""Tests for the labelled synthetic entry point in tools/make_test_pack.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/make_test_pack.py"


class MakeTestPackTest(unittest.TestCase):
    def run_pack(self, directory):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--synthetic-clean", str(directory)],
            cwd=ROOT, capture_output=True, text=True,
        )

    def test_synthetic_clean_writes_labelled_geojson(self):
        with tempfile.TemporaryDirectory() as d:
            result = self.run_pack(d)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for mode in ("roads", "buildings"):
                doc = json.loads((Path(d) / f"{mode}.geojson").read_text())
                self.assertTrue(doc["synthetic"])
                self.assertTrue(all(f["properties"]["synthetic"] for f in doc["features"]))

    def test_non_synthetic_collection_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "roads.geojson"
            original = {"type": "FeatureCollection", "features": []}
            path.write_text(json.dumps(original), encoding="utf-8")
            result = self.run_pack(d)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("non-synthetic", result.stderr)
            self.assertEqual(json.loads(path.read_text()), original)


if __name__ == "__main__":
    unittest.main()
