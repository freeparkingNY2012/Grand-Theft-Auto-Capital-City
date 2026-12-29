#!/usr/bin/env python3
"""Tests for the three data stubs. Run: python3 -m unittest tools/data/test_stubs.py

Each stub must (a) exit 2, (b) say NEEDS DATA, (c) write no output file.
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


class StubTests(unittest.TestCase):
    def assert_needs_data(self, proc):
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("NEEDS DATA", proc.stdout + proc.stderr)

    def test_extract_pilot(self):
        self.assert_needs_data(run("extract_pilot.py", "roads"))

    def test_coverage(self):
        self.assert_needs_data(run("coverage.py"))
        report = os.path.join(ROOT, "reports", "coverage_pilot.md")
        self.assertFalse(os.path.exists(report), "stub must not write %s" % report)

    def test_plot_pilot_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "pilot_map.png")
            self.assert_needs_data(run("plot_pilot.py", out))
            self.assertFalse(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()
