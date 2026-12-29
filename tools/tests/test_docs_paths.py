"""Every path the docs/backlog promise must exist, and intra-repo links resolve.

Guards against renamed/missing files that step Check commands rely on.
Generated outputs (out/, data/) are ignored and intentionally not listed.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DOC_FILES = sorted((ROOT / "docs").rglob("*.md")) + [
    ROOT / "README.md", ROOT / "backlog/BACKLOG.md"
]

# These are outputs or future work, not source files that should exist yet.
# Keeping the classification explicit makes an accidental missing path fail.
GENERATED_PREFIXES = ("out/", "data/", "reports/", "tools/bin/", ".venv/", "game/.godot/")
PLANNED_PATHS = {
    "game/render",
    "game/play",
    "game/world/roads/road_mesh.gd",
    "game/world/buildings/building_mesh.gd",
    "game/scenes/PilotStreamed.tscn",
}

REQUIRED = [
    "docs/START_HERE.md", "docs/HONESTY.md", "docs/WORKFLOW.md",
    "docs/COMMUNICATION.md", "docs/RELEASES.md", "docs/VISION.md",
    "docs/TECHNIQUES.md", "docs/ARCHITECTURE.md", "docs/DECISIONS.md",
    "docs/STATUS.md", "docs/LOG.md",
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
        for md in DOC_FILES:
            for target in re.findall(r"\]\(([^)]+)\)", md.read_text()):
                if target.startswith(("http://", "https://", "#", "mailto:")):
                    continue
                rel = target.split("#")[0]
                if rel and not (md.parent / rel).exists():
                    bad.append(f"{md.relative_to(ROOT)} -> {target}")
        self.assertEqual(bad, [])

    def test_every_backtick_repo_path_is_present_or_classified(self):
        """Audit path-like backticks without treating planned work as done.

        Generated outputs and the three future mesh/scene files are listed
        above. Any other missing path is a broken reference and fails this
        test. URLs, shell placeholders, and wildcards are not repository paths.
        """
        missing = []
        classified = []
        path_re = re.compile(
            r"(?<![\w.])((?:docs|backlog|tools|game|config|data|out|reports|"
            r"\.github|\.venv)/[A-Za-z0-9_.*<>/-]+)"
        )
        for md in DOC_FILES:
            for span in re.findall(r"`([^`\n]+)`", md.read_text(encoding="utf-8")):
                if "http://" in span or "https://" in span:
                    continue
                for token in path_re.findall(span):
                    token = token.rstrip(".,;:")
                    if "*" in token or "<" in token or ">" in token:
                        continue
                    normalized = token.rstrip("/")
                    if (ROOT / token).exists():
                        continue
                    if token.startswith(GENERATED_PREFIXES):
                        classified.append((md, token, "generated"))
                    elif normalized in PLANNED_PATHS:
                        classified.append((md, token, "planned"))
                    else:
                        missing.append(f"{md.relative_to(ROOT)} -> {token}")
        self.assertEqual(missing, [])
        # Keep the audit observable when this test runs verbosely.
        self.classified_count = len(classified)


if __name__ == "__main__":
    unittest.main()
