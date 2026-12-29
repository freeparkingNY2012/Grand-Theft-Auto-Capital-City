#!/usr/bin/env python3
"""No-data behaviour of the pilot data scripts on main, tested here.

Session f0ca2010 wrote stubs for these three files. Main already has the real
implementations (D-020: main's files are kept), so this test now runs against
main's code. With no extract or no cleaned data, each script must:
(a) exit 2 (the coverage/plot scripts) or exit non-zero (extract), (b) say why,
(c) write no output file.

Run: python3 -m unittest tools/data/test_stubs.py
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(HERE, script), *args],
                          capture_output=True, text=True, cwd=ROOT)


class NoDataTests(unittest.TestCase):
    def test_extract_pilot_without_pbf_fails_and_says_why(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "roads.geojson")
            proc = run("extract_pilot.py", "roads", "--input", os.path.join(d, "missing.pbf"),
                       "--box", os.path.join(ROOT, "config", "pilot.yaml"), "--out", out)
            self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("no extract", proc.stdout + proc.stderr)
            self.assertFalse(os.path.exists(out))

    def test_coverage_without_data_exits_2_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "coverage.md")
            proc = run("coverage.py", "--roads", os.path.join(d, "r.geojson"),
                       "--buildings", os.path.join(d, "b.geojson"), "--out", out)
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("no ", proc.stderr)
            self.assertFalse(os.path.exists(out))

    def test_plot_without_data_exits_2_and_writes_no_png(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "pilot_map.png")
            proc = run("plot_pilot.py", out)
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertFalse(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()
