#!/usr/bin/env python3
"""Check the preview captures listed in tools/preview_scenes.txt.

Usage:
    python3 tools/check_capture_hashes.py out/preview tools/preview_scenes.txt

For every listed capture it checks that <outdir>/<name>.png exists, is not
empty and starts with the PNG signature, and prints its byte size and sha256.
It writes the same table to <outdir>/capture_hashes.txt.

It exits 1 when:
  * a listed capture is missing, empty or not a PNG; or
  * two captures from DIFFERENT scene files have the same sha256. That means
    one of the scenes is not really rendering (for example a warning screen
    that every scene shares), so the preview would mislead the owner.

Two captures of the SAME scene file with the same hash are allowed and printed
as a note. preview_scenes.txt lists PilotStreamed twice (roads, buildings) on
purpose, so those two can legitimately match.
"""

from __future__ import annotations

import hashlib
import pathlib
import sys

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_scene_list(path: pathlib.Path) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            raise ValueError(f"bad line in {path}: {raw!r} (want: <scene> <name>)")
        entries.append((parts[0], parts[1]))
    return entries


def check(outdir: pathlib.Path, scene_list: pathlib.Path):
    """Return (rows, errors, notes). rows: (name, scene, size, sha256)."""
    rows: list[tuple[str, str, int, str]] = []
    errors: list[str] = []
    notes: list[str] = []
    for scene, name in read_scene_list(scene_list):
        path = outdir / f"{name}.png"
        if not path.is_file():
            errors.append(f"{name}: no capture at {path}")
            continue
        data = path.read_bytes()
        if not data:
            errors.append(f"{name}: capture at {path} is empty")
            continue
        if not data.startswith(PNG_SIGNATURE):
            errors.append(f"{name}: {path} is not a PNG")
            continue
        rows.append((name, scene, len(data), hashlib.sha256(data).hexdigest()))

    by_hash: dict[str, list[tuple[str, str]]] = {}
    for name, scene, _size, digest in rows:
        by_hash.setdefault(digest, []).append((name, scene))
    for digest, members in by_hash.items():
        scenes = {scene for _name, scene in members}
        names = ", ".join(name for name, _scene in members)
        if len(scenes) > 1:
            errors.append(
                f"identical image sha256 {digest[:12]} from different scenes "
                f"({', '.join(sorted(scenes))}): {names}"
            )
        elif len(members) > 1:
            notes.append(
                f"same scene {next(iter(scenes))} gives identical image "
                f"sha256 {digest[:12]}: {names} (allowed)"
            )
    return rows, errors, notes


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    outdir = pathlib.Path(argv[1])
    scene_list = pathlib.Path(argv[2])
    rows, errors, notes = check(outdir, scene_list)

    lines = [f"{'name':<18} {'bytes':>9}  {'sha256[:12]':<12}  scene"]
    for name, scene, size, digest in rows:
        lines.append(f"{name:<18} {size:>9}  {digest[:12]:<12}  {scene}")
    for note in notes:
        lines.append(f"note: {note}")
    for error in errors:
        lines.append(f"ERROR: {error}")
    report = "\n".join(lines) + "\n"
    print(report, end="")
    if outdir.is_dir():
        (outdir / "capture_hashes.txt").write_text(report, encoding="utf-8")

    if errors:
        print(f"check_capture_hashes: FAILED ({len(errors)} problem(s))", file=sys.stderr)
        return 1
    print(f"check_capture_hashes: OK ({len(rows)} captures, all distinct across scenes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
