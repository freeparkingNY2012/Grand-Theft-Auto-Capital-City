import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


class TestCheckPilot(unittest.TestCase):
    def test_pilot_box_ok(self):
        r = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "check_pilot.py")],
            capture_output=True, text=True, cwd=ROOT,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("pilot box OK", r.stdout)


if __name__ == "__main__":
    unittest.main()
