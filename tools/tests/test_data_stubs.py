#!/usr/bin/env python3
"""Tests for the Phase 1 data-tool stubs.

Each stub must refuse to invent data: with no downloaded extract / clean
geojson it exits non-zero and prints a clear "needs data" message.
Run: python3 -m unittest tools/tests/test_data_stubs.py
"""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(args):
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )


class TestDataStubsNeedData(unittest.TestCase):
    def test_extract_pilot_stub_needs_data(self):
        r = run([str(ROOT / "tools/data/extract_pilot.py"), "roads"])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("needs data", (r.stdout + r.stderr).lower())

    def test_coverage_stub_needs_data(self):
        r = run([str(ROOT / "tools/data/coverage.py")])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("needs data", (r.stdout + r.stderr).lower())

    def test_plot_pilot_stub_needs_data(self):
        r = run([str(ROOT / "tools/data/plot_pilot.py"),
                 "out/preview/pilot_map.png"])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("needs data", (r.stdout + r.stderr).lower())


if __name__ == "__main__":
    unittest.main()
