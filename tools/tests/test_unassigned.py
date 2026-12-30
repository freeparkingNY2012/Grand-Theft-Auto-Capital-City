"""Issue #73: the records the pack grid drops are counted, not lost in silence.

Why this test exists: `tools/fuse/run.py` writes `pack_id: "UNASSIGNED"` for a
feature whose centroid is outside every cell of the grid, and
`tools/pack/compile.py` writes only the packs named in the grid. Before step
3.7 the second half dropped those records with exit code 0 and said nothing, so
on real data (data-report-54) 185 roads and 86 buildings left the pipeline
without a line anywhere saying so.

What is checked here: fuse counts them, compile counts them and writes the count
into the manifest, the printed lines carry the number, and the data report body
shows it. Which records are kept is deliberately unchanged, so the tests also
assert that the inside-the-grid record still lands in a pack. Synthetic fixture,
D-016.
"""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fuse"))
sys.path.insert(0, str(ROOT / "tools" / "pack"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

import compile as pack_compile  # noqa: E402
import make_report  # noqa: E402
import run as fuse_run  # noqa: E402

# One cell, west edge -77.0530. A feature whose centroid is west of that is
# outside every cell; a feature east of it is inside. The box is the western
# cell of the real pilot grid, so the numbers look like the real pipeline.
GRID = """pack_id,west,south,east,north
P_0_0,-77.053000,38.883000,-77.039500,38.892000
"""


def road(coords, osm_id: int):
    return {
        "type": "Feature",
        "properties": {"highway": "residential", "osm_id": osm_id, "synthetic": True},
        "geometry": {"type": "LineString", "coordinates": coords},
    }


def building(ring, osm_id: int):
    return {
        "type": "Feature",
        "properties": {"building": "yes", "osm_id": osm_id, "height": "20", "synthetic": True},
        "geometry": {"type": "Polygon", "coordinates": [ring]},
    }


class Fixture:
    """A clean dir with two roads and two buildings: one of each inside the grid.

    The crossing feature is the case issue #73 calls out: it runs across the
    west edge of the box, so its centroid is outside while part of it overlaps.
    """

    def __init__(self, root: pathlib.Path) -> None:
        self.clean = root / "clean"
        self.fused = root / "fused"
        self.packs = root / "packs"
        self.clean.mkdir(parents=True, exist_ok=True)
        (root / "grid.csv").write_text(GRID, encoding="utf-8")
        self.grid = root / "grid.csv"
        roads = {"type": "FeatureCollection", "features": [
            road([[-77.0500, 38.8870], [-77.0450, 38.8870]], 1),          # inside
            road([[-77.0600, 38.8880], [-77.0480, 38.8880]], 2),          # crosses the west edge
        ]}
        buildings = {"type": "FeatureCollection", "features": [
            building([[-77.0480, 38.8850], [-77.0460, 38.8850],
                      [-77.0460, 38.8860], [-77.0480, 38.8860],
                      [-77.0480, 38.8850]], 11),                            # inside
            building([[-77.0620, 38.8860], [-77.0460, 38.8860],
                      [-77.0460, 38.8870], [-77.0620, 38.8870],
                      [-77.0620, 38.8860]], 12),                            # centroid outside
        ]}
        (self.clean / "roads.geojson").write_text(json.dumps(roads), encoding="utf-8")
        (self.clean / "buildings.geojson").write_text(json.dumps(buildings), encoding="utf-8")

    def fuse(self):
        rules = fuse_run.load_rules(ROOT / "config" / "fusion.yaml")
        return fuse_run.fuse(self.clean, self.fused, rules, self.grid)

    def compile(self, force: bool = True):
        return pack_compile.compile_packs(self.grid, self.fused, self.packs, force)


class FuseCountsTest(unittest.TestCase):
    def test_unassigned_records_are_counted_per_kind(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(pathlib.Path(tmp))
            report, error = fixture.fuse()
            self.assertIsNone(error)
            self.assertEqual(report["unassigned"], {"roads": 1, "buildings": 1}, report)
            self.assertEqual(report["roads"]["unassigned"], 1)
            self.assertEqual(report["buildings"]["unassigned"], 1)

    def test_the_kept_records_are_unchanged(self) -> None:
        """The count is reporting only: same records in the fused file as before."""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(pathlib.Path(tmp))
            report, _ = fixture.fuse()
            self.assertEqual(report["roads"]["records"], 2)
            self.assertEqual(report["buildings"]["records"], 2)
            roads = json.loads((fixture.fused / "roads.json").read_text())
            pack_ids = [record["pack_id"] for record in roads["records"]]
            self.assertEqual(sorted(pack_ids), ["P_0_0", "UNASSIGNED"])

    def test_the_run_line_carries_the_number(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(pathlib.Path(tmp))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = fuse_run.main([
                    "--clean-dir", str(fixture.clean), "--out-dir", str(fixture.fused),
                    "--grid", str(fixture.grid),
                ])
            self.assertEqual(code, 0)
            printed = out.getvalue()
            self.assertIn("run: unassigned: 1 roads, 1 buildings", printed)
            self.assertIn("issue #73", printed)

    def test_a_clean_grid_reports_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(pathlib.Path(tmp))
            everything = GRID.splitlines()[0] + "\nP_0_0,-77.0600,38.8830,-77.0300,38.8920\n"
            fixture.grid.write_text(everything, encoding="utf-8")
            report, error = fixture.fuse()
            self.assertIsNone(error)
            self.assertEqual(report["unassigned"], {"roads": 0, "buildings": 0}, report)


class CompileCountsTest(unittest.TestCase):
    def test_dropped_records_are_counted_and_named(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(pathlib.Path(tmp))
            fixture.fuse()
            report, error = fixture.compile()
            self.assertIsNone(error)
            self.assertEqual(report["dropped"], {"road": 1, "building": 1}, report)
            self.assertEqual(report["dropped_pack_ids"], ["UNASSIGNED"])

    def test_the_manifest_records_the_drop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(pathlib.Path(tmp))
            fixture.fuse()
            fixture.compile()
            manifest = json.loads((fixture.packs / "manifest.json").read_text())
            self.assertEqual(manifest["dropped"]["records"], {"road": 1, "building": 1})
            self.assertEqual(manifest["dropped"]["pack_ids"], ["UNASSIGNED"])
            # the pack itself holds only what is inside the grid
            self.assertEqual(manifest["packs"]["P_0_0"]["records"], {"road": 1, "building": 1})

    def test_the_compile_line_carries_the_number(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(pathlib.Path(tmp))
            fixture.fuse()
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = pack_compile.main([
                    "--grid", str(fixture.grid), "--fused-dir", str(fixture.fused),
                    "--out-dir", str(fixture.packs), "--force",
                ])
            self.assertEqual(code, 0)
            printed = out.getvalue()
            self.assertIn("compile: dropped 1 roads and 1 buildings", printed)
            self.assertIn("UNASSIGNED", printed)
            self.assertIn("issue #73", printed)

    def test_nothing_dropped_says_so(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(pathlib.Path(tmp))
            fixture.fuse()
            fused = json.loads((fixture.fused / "roads.json").read_text())
            fused["records"] = [r for r in fused["records"] if r["pack_id"] == "P_0_0"]
            (fixture.fused / "roads.json").write_text(json.dumps(fused))
            buildings = json.loads((fixture.fused / "buildings.json").read_text())
            buildings["records"] = [r for r in buildings["records"] if r["pack_id"] == "P_0_0"]
            (fixture.fused / "buildings.json").write_text(json.dumps(buildings))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                pack_compile.main([
                    "--grid", str(fixture.grid), "--fused-dir", str(fixture.fused),
                    "--out-dir", str(fixture.packs), "--force",
                ])
            self.assertIn("compile: dropped 0 roads and 0 buildings", out.getvalue())


class DataReportTest(unittest.TestCase):
    def test_the_drop_reaches_the_data_report_body(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(pathlib.Path(tmp))
            fixture.fuse()
            fixture.compile()
            lines = make_report.packs_section(fixture.packs / "manifest.json")
            body = "\n".join(lines)
            self.assertIn("dropped before packing (pack_id not a row of the grid): 1 roads, 1 buildings", body)
            self.assertIn("UNASSIGNED", body)
            self.assertIn("issue #73", body)

    def test_a_manifest_without_the_drop_section_is_still_read(self) -> None:
        """Old manifests (written before 3.7) have no "dropped" key: no line, no error."""
        with tempfile.TemporaryDirectory() as tmp:
            manifest = pathlib.Path(tmp) / "manifest.json"
            manifest.write_text(json.dumps({"packs": {"P_0_0": {"records": {"road": 1, "building": 0}}}}))
            body = "\n".join(make_report.packs_section(manifest))
            self.assertIn("P_0_0: 1 roads, 0 buildings", body)
            self.assertNotIn("dropped before packing", body)


if __name__ == "__main__":
    unittest.main()
