"""Tests for tools/check_frame_claim.py.

Background (issue #154): step 4.5.1 is ticked in backlog/BACKLOG.md with
`Check: test -s reports/frames_sandbox.txt`, and that file is committed on main,
so the Check is true on every checkout and cannot fail. Its committed numbers are
also stale — worst_ms 26.26 from "ci run 52610176403" — while the runner measures
more today: ci run 52656369596 on main a0f6929 annotated
`frames: 300 frames, worst 135.127 ms, mean 77.122 ms`. These tests pin the
detector that compares the two, including the raw-measurement-log form the file
takes partway through a ci run.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "check_frame_claim.py"

CLAIM = """# Rough frame times, step 4.5.1
# ci run 52610176403-step, commit that added the probe
frames 300
worst_ms 26.26
median_ms 10.42
mean_ms 11.63
frames_over_50_ms 0
verdict UNDER 50 ms
"""


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


class ClaimFileTest(unittest.TestCase):
    def test_stale_claim_against_live_measurement_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "frames_sandbox.txt"
            path.write_text(CLAIM, encoding="utf-8")
            out = run(["--file", str(path), "--measured", "135.127"])
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("claim is stale", out.stdout)
        self.assertIn("above the 50 ms bar in 4.5.1's Done-when", out.stdout)

    def test_current_claim_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "frames_sandbox.txt"
            path.write_text(CLAIM, encoding="utf-8")
            out = run(["--file", str(path), "--measured", "27.0"])
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("consistent", out.stdout)

    def test_claim_over_the_bar_fails_on_its_own(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "frames_sandbox.txt"
            path.write_text(CLAIM.replace("worst_ms 26.26", "worst_ms 81.4"), encoding="utf-8")
            out = run(["--file", str(path)])
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("claim records worst 81.40 ms", out.stdout)

    def test_raw_measurement_log_is_understood(self) -> None:
        """pilot_streamed.gd rewrites the same path with bare millisecond lines."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "frames_sandbox.txt"
            path.write_text("16.7\n33.4\n135.127\n", encoding="utf-8")
            out = run(["--file", str(path), "--measured", "135.127"])
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("raw measurement log, 3 frames, worst 135.127 ms", out.stdout)

    def test_missing_file_is_error_two(self) -> None:
        out = run(["--file", "/nonexistent/frames_sandbox.txt", "--measured", "10"])
        self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
        self.assertIn("missing", out.stdout)


class RepoShapeTest(unittest.TestCase):
    def test_committed_claim_makes_the_backlog_check_unfailable(self) -> None:
        """The finding itself: the file 4.5.1's Check tests exists in the tree."""
        claim = ROOT / "reports" / "frames_sandbox.txt"
        self.assertTrue(claim.is_file(), "4.5.1's Check is `test -s reports/frames_sandbox.txt`")
        self.assertTrue(claim.stat().st_size > 0)
        # ...and the committed worst_ms is far below what the runner reports today,
        # which is why an existence test is not evidence for the Done-when.
        text = claim.read_text(encoding="utf-8")
        self.assertIn("worst_ms", text)

    def test_ci_wires_the_detector(self) -> None:
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("tools/check_frame_claim.py", ci)
        self.assertIn("/tmp/frames_claim.txt", ci)


if __name__ == "__main__":
    unittest.main()
