#!/usr/bin/env python3
"""Tests for tools/data/coverage.py, step 1.4.1.

Two halves, because the sandbox has no `data/clean/` (the extract cannot be
downloaded there, issue #4):
- with no data at all the tool must say so plainly and exit 2, not traceback;
- with a tiny hand-written pair of GeoJSON files the two required percentages
  must come out right.

Run: python3 -m unittest tools.tests.test_coverage
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))

import coverage  # noqa: E402


def feature(props, kind="Polygon"):
    if kind == "Polygon":
        geometry = {"type": "Polygon",
                    "coordinates": [[[-77.0, 38.89], [-77.0, 38.90],
                                     [-76.99, 38.90], [-76.99, 38.89], [-77.0, 38.89]]]}
    else:
        geometry = {"type": "LineString",
                    "coordinates": [[-77.0, 38.89], [-76.99, 38.90]]}
    return {"type": "Feature", "geometry": geometry, "properties": props}


class CoverageNoDataTest(unittest.TestCase):
    def test_missing_files_exit_2_with_a_plain_message(self):
        tmp = Path(tempfile.mkdtemp())
        out = tmp / "coverage.md"
        argv = ["coverage.py",
                "--roads", str(tmp / "roads.geojson"),
                "--buildings", str(tmp / "buildings.geojson"),
                "--out", str(out)]
        saved, sys.argv = sys.argv, argv
        err = io.StringIO()
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                code = coverage.main()
        finally:
            sys.argv = saved
        self.assertEqual(code, 2)
        message = err.getvalue()
        self.assertIn("build it first", message)
        self.assertIn("roads.geojson", message)
        self.assertIn("buildings.geojson", message)
        self.assertFalse(out.exists(), "no report should be written without data")


class CoverageWithDataTest(unittest.TestCase):
    def test_percentages_and_report(self):
        tmp = Path(tempfile.mkdtemp())
        buildings = [
            feature({"height": "12"}),                 # has height
            feature({"building:levels": "3"}),         # has levels
            feature({"height": "None"}),               # empty string "None": not counted
            feature({}),                               # nothing
        ]
        roads = [
            feature({"lanes": "2", "name": "A St"}, kind="LineString"),
            feature({"name": "B St"}, kind="LineString"),
            feature({}, kind="LineString"),
        ]
        (tmp / "buildings.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": buildings}), encoding="utf-8")
        (tmp / "roads.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": roads}), encoding="utf-8")
        out = tmp / "coverage.md"

        argv = ["coverage.py",
                "--roads", str(tmp / "roads.geojson"),
                "--buildings", str(tmp / "buildings.geojson"),
                "--out", str(out)]
        saved, sys.argv = sys.argv, argv
        out_text = io.StringIO()
        try:
            with redirect_stdout(out_text), redirect_stderr(io.StringIO()):
                code = coverage.main()
        finally:
            sys.argv = saved
        self.assertEqual(code, 0, out_text.getvalue())
        self.assertTrue(out.is_file())
        report = out.read_text(encoding="utf-8")
        self.assertIn("2 of 4", report)
        self.assertIn("50.0%", report)
        self.assertIn("1 of 3", report)
        self.assertIn("33.3%", report)
        self.assertIn("roads with a `name`: 2", report)


if __name__ == "__main__":
    unittest.main()
