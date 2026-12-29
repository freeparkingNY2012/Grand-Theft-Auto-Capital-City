#!/usr/bin/env python3
"""Tests for tools/data/plot_pilot.py, step 1.4.2.

The map itself is drawn on a GitHub runner and published as `data-report-*`
(D-012), because the extract cannot be downloaded in the sandbox. What the
sandbox can check is the drawing code: the no-data path says so plainly and
exits 2, and a two-feature box produces a real, non-uniform PNG.

Run: python3 -m unittest tools.tests.test_plot_pilot
"""

from __future__ import annotations

import io
import json
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

import plot_pilot  # noqa: E402
import frame_stats  # noqa: E402

PILOT_BOX = ROOT / "config/pilot.yaml"


def run(argv):
    """Call plot_pilot.main() with a patched sys.argv; return (code, out, err)."""
    saved, sys.argv = sys.argv, argv
    out, err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            code = plot_pilot.main()
    finally:
        sys.argv = saved
    return code, out.getvalue(), err.getvalue()


class PlotNoDataTest(unittest.TestCase):
    def test_no_features_exits_2_and_writes_nothing(self):
        tmp = Path(tempfile.mkdtemp())
        out = tmp / "map.png"
        code, _, err = run(["plot_pilot.py", str(out),
                            "--roads", str(tmp / "roads.geojson"),
                            "--buildings", str(tmp / "buildings.geojson"),
                            "--box", str(PILOT_BOX),
                            "--width", "200", "--scale", "1"])
        self.assertEqual(code, 2)
        self.assertIn("build them first", err)
        self.assertFalse(out.exists(), "no picture should be written without data")


class PlotWithDataTest(unittest.TestCase):
    def test_two_features_give_a_real_picture(self):
        tmp = Path(tempfile.mkdtemp())
        # a small building and a road, both inside the pilot box (Mall area)
        buildings = [{
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [[
                [-77.0300, 38.8890], [-77.0280, 38.8890],
                [-77.0280, 38.8905], [-77.0300, 38.8905], [-77.0300, 38.8890]]]},
            "properties": {"building": "yes"},
        }]
        roads = [{
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": [
                [-77.0490, 38.8890], [-77.0450, 38.8892], [-77.0400, 38.8894],
                [-77.0350, 38.8896], [-77.0100, 38.8900]]},
            "properties": {"highway": "primary"},
        }]
        (tmp / "buildings.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": buildings}), encoding="utf-8")
        (tmp / "roads.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": roads}), encoding="utf-8")
        out = tmp / "map.png"
        code, std, err = run(["plot_pilot.py", str(out),
                              "--roads", str(tmp / "roads.geojson"),
                              "--buildings", str(tmp / "buildings.geojson"),
                              "--box", str(PILOT_BOX),
                              "--width", "300", "--scale", "1"])
        self.assertEqual(code, 0, std + err)
        self.assertTrue(out.is_file(), "the picture must be written")
        self.assertIn("drew 1 buildings and 1 roads", std)

        data = out.read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        w, h = struct.unpack(">II", data[16:24])
        self.assertEqual(w, 300)
        self.assertGreater(h, 10, "the box is wider than tall, so height follows the aspect")

        buf = io.StringIO()
        with redirect_stdout(buf):
            stats = frame_stats.main(["frame_stats.py", str(out), "--check"])
        self.assertEqual(stats, 0, buf.getvalue())
        self.assertIn("the frame has structure", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
