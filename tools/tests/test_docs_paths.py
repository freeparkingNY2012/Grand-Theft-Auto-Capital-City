"""Every path the docs/backlog promise must exist, and intra-repo links resolve.

Guards against renamed/missing files that step Check commands rely on.
Generated outputs (out/, data/) are ignored and intentionally not listed.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

REQUIRED = [
    "docs/START_HERE.md", "docs/HONESTY.md", "docs/WORKFLOW.md",
    "docs/COMMUNICATION.md", "docs/RELEASES.md", "docs/VISION.md",
    "docs/TECHNIQUES.md", "docs/ARCHITECTURE.md", "docs/DECISIONS.md",
    "docs/STATUS.md", "docs/LOG.md", "docs/tech/DCP2.md",
    "backlog/BACKLOG.md",
    "config/region.yaml", "config/pilot.yaml", "config/sources.yaml",
    "tools/doctor.sh", "tools/ready.sh", "tools/log.sh", "tools/shot.sh",
    "tools/get_godot.sh", "tools/capture_previews.sh", "tools/bench.sh",
    "tools/check_pilot.py",
    "tools/data/extract_pilot.py", "tools/data/coverage.py",
    "tools/data/plot_pilot.py",
    "game/project.godot", "game/scenes/Main.tscn",
    "game/scripts/main.gd", "game/scripts/shot_mode.gd",
    ".github/workflows/ci.yml", ".github/workflows/preview-release.yml",
    ".gitignore", "README.md",
]


class TestPaths(unittest.TestCase):
    def test_required_paths_exist(self):
        missing = [p for p in REQUIRED if not (ROOT / p).exists()]
        self.assertEqual(missing, [])

    def test_scripts_executable(self):
        import os
        bad = [p for p in REQUIRED if p.endswith(".sh")
               and not os.access(ROOT / p, os.X_OK)]
        self.assertEqual(bad, [])

    def test_intra_repo_markdown_links_resolve(self):
        bad = []
        for md in list((ROOT / "docs").glob("*.md")) + [ROOT / "README.md",
                                                       ROOT / "backlog/BACKLOG.md"]:
            for target in re.findall(r"\]\(([^)]+)\)", md.read_text()):
                if target.startswith(("http://", "https://", "#", "mailto:")):
                    continue
                rel = target.split("#")[0]
                if rel and not (md.parent / rel).exists():
                    bad.append(f"{md.relative_to(ROOT)} -> {target}")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
