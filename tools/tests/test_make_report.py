"""make_report.py carries the compiled-pack counts back as release-body text.

Step 3.5.2 needs per-pack counts a sandbox agent can read through
api.github.com: the workflow writes out/packs/pilot/manifest.json on the
runner and this report turns it into a section naming every pack and any
empty ones. A missing manifest must stay a non-failure (the failed-step
tails carry the reason), as before.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "tools" / "data" / "make_report.py"


def run_report(base: Path, manifest=None, dem_log=None) -> str:
    logs = base / "logs"
    logs.mkdir(parents=True)
    (logs / "summary.txt").write_text("PASS pack_preview\n")
    (logs / "pack_preview.log").write_text(
        "preview: 2 packs (0 labelled synthetic), 5 roads, 1 buildings\n"
        "preview: empty cells: P_0_1\n")
    if dem_log is not None:
        (logs / "dem.log").write_text(dem_log)
    args = [sys.executable, str(SCRIPT), "--logs", str(logs),
            "--data", str(base / "clean"), "--sha", str(base / "sha256.txt"),
            "--out", str(base / "body.md")]
    if manifest is not None:
        path = base / "manifest.json"
        path.write_text(json.dumps(manifest))
        args += ["--manifest", str(path)]
    else:
        args += ["--manifest", str(base / "absent.json")]
    result = subprocess.run(args, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return (base / "body.md").read_text()


class TestMakeReportPacks(unittest.TestCase):
    def test_manifest_section_lists_counts_and_empty_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            body = run_report(Path(tmp), manifest={
                "synthetic": False,
                "packs": {
                    "P_0_0": {"records": {"road": 5, "building": 1}},
                    "P_0_1": {"records": {"road": 0, "building": 0}},
                },
            })
        self.assertIn("Compiled packs (tools/pack/compile.py manifest):", body)
        self.assertIn("- P_0_0: 5 roads, 1 buildings", body)
        self.assertIn("empty packs (no roads and no buildings): P_0_1", body)
        self.assertIn("synthetic (D-016): False", body)
        self.assertIn("preview: empty cells: P_0_1", body)

    def test_no_empty_packs_says_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            body = run_report(Path(tmp), manifest={
                "synthetic": False,
                "packs": {"P_0_0": {"records": {"road": 1, "building": 2}}},
            })
        self.assertIn("empty packs (no roads and no buildings): none", body)

    def test_missing_manifest_is_not_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            body = run_report(Path(tmp), manifest=None)
        self.assertNotIn("Compiled packs", body)
        self.assertIn("PASS `pack_preview`", body)


class TestMakeReportDem(unittest.TestCase):
    def test_dem_clip_line_and_digest_are_carried_back(self):
        sha = "b" * 64
        with tempfile.TemporaryDirectory() as tmp:
            body = run_report(
                Path(tmp),
                manifest=None,
                dem_log=(
                    "dem: clipped 132x64 = 8448 samples (8440 valid) at post_m=9.2 from data/raw/USGS_13_n39w078.tif\n"
                    f"dem: samples=8448 sha256={sha}\n"),
            )
        self.assertIn("DEM clip (tools/terrain/extract_dem.py, step 5.2.2):", body)
        self.assertIn("8448 samples", body)
        self.assertIn(sha, body)

    def test_no_dem_log_means_no_dem_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            body = run_report(Path(tmp), manifest=None)
        self.assertNotIn("DEM clip", body)


class TestMakeReportElevation(unittest.TestCase):
    def test_elevation_stats_line_is_carried_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            logs = base / "logs"
            logs.mkdir(parents=True)
            (logs / "summary.txt").write_text("PASS dem_plot\n")
            (logs / "dem_plot.log").write_text(
                "elevation: min=-5.64 max=31.63 mean=10.12 m samples=112905 "
                "picture=out/preview/pilot_elevation.png\n")
            r = subprocess.run(
                [sys.executable, str(SCRIPT), "--logs", str(logs),
                 "--data", str(base / "clean"), "--sha", str(base / "sha256.txt"),
                 "--manifest", str(base / "absent.json"), "--out", str(base / "body.md")],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            body = (base / "body.md").read_text()
        self.assertIn("Pilot elevation (tools/terrain/plot_dem.py, step 5.2.4):", body)
        self.assertIn("min=-5.64 max=31.63 mean=10.12 m samples=112905", body )

    def test_no_elevation_log_means_no_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            body = run_report(Path(tmp), manifest=None)
        self.assertNotIn("Pilot elevation", body)


if __name__ == "__main__":
    unittest.main()
