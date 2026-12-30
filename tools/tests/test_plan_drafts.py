"""Planner draft guards for docs/plans/phase-9.md and phase-10.md.

The Phase 5 gate Check once counted its own gate line and could never print
0 (`5.[1-5]` matched `**5.5**`). These tests pin the two rules the Planner-B
drafts were written under, so the same bug cannot come back when Ledger
adopts a draft into backlog/BACKLOG.md:

- every step's Check is a command that prints PASS or a count;
- a phase gate's grep pattern does not match its own gate line (or the
  publish line above it) and does match the sub-steps it counts;
- Phase 9 steps that need a GPU carry the [GPU] marker in the step heading,
  so Relay can list them with one grep.

If a draft has been adopted into the backlog and the draft file removed,
that phase is skipped here; Ledger re-points this test at the backlog then.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

# (draft path, phase number)
DRAFTS = [
    ("docs/plans/phase-9.md", 9),
    ("docs/plans/phase-10.md", 10),
]

STEP_RE = re.compile(r"^-\s\[( |x)\]\s\*\*([0-9.]+)\*\*\s*(.*)$")


def step_blocks(text):
    """Yield (step_id, heading_line, block_text) for each backlog step."""
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if STEP_RE.match(line)]
    for pos, start in enumerate(starts):
        end = starts[pos + 1] if pos + 1 < len(starts) else len(lines)
        m = STEP_RE.match(lines[start])
        yield m.group(2), lines[start], "\n".join(lines[start:end])


class TestPlanDrafts(unittest.TestCase):
    def test_every_check_prints_pass_or_a_count(self):
        for rel, phase in DRAFTS:
            path = ROOT / rel
            if not path.exists():
                continue
            for step_id, _heading, block in step_blocks(path.read_text()):
                checks = [ln for ln in block.splitlines() if "- Check:" in ln]
                self.assertEqual(
                    len(checks), 1, f"{rel} {step_id}: exactly one Check line")
                check = checks[0]
                self.assertTrue(
                    "PASS" in check or "grep -c" in check or "wc -l" in check,
                    f"{rel} {step_id}: Check prints neither PASS nor a count: {check}")

    def test_each_step_has_done_when_and_log(self):
        for rel, _phase in DRAFTS:
            path = ROOT / rel
            if not path.exists():
                continue
            for step_id, _heading, block in step_blocks(path.read_text()):
                self.assertIn("- Done when:", block, f"{rel} {step_id}")
                self.assertIn("- Log:", block, f"{rel} {step_id}")
                self.assertIn("tools/log.sh DONE " + step_id, block,
                              f"{rel} {step_id}: Log line names its own step id")

    def test_step_ids_unique(self):
        seen = {}
        for rel, _phase in DRAFTS:
            path = ROOT / rel
            if not path.exists():
                continue
            for step_id, _h, _b in step_blocks(path.read_text()):
                self.assertNotIn(step_id, seen,
                                 f"duplicate step id {step_id} in {rel} and {seen.get(step_id)}")
                seen[step_id] = rel

    def test_gate_pattern_cannot_match_its_own_line(self):
        for rel, phase in DRAFTS:
            path = ROOT / rel
            if not path.exists():
                continue
            blocks = list(step_blocks(path.read_text()))
            gates = [(sid, h, b) for sid, h, b in blocks
                     if f"PHASE {phase} GATE" in h]
            self.assertEqual(len(gates), 1, f"{rel}: exactly one gate step")
            gate_id, gate_line, gate_block = gates[0]
            m = re.search(r'grep -c "([^"]+)"', gate_block)
            self.assertIsNotNone(m, f"{rel}: gate Check is a grep -c count")
            # The grep pattern is also valid Python re for this shape
            # (escaped literals plus one [a-b] class), so it can be tested
            # directly instead of re-derived.
            pattern = re.compile(m.group(1))
            self.assertIsNone(pattern.search(gate_line),
                              f"{rel}: gate pattern matches its own line")
            publish = [ln for sid, ln, _b in blocks if sid == gate_id + ".1"]
            self.assertEqual(len(publish), 1, f"{rel}: publish step {gate_id}.1")
            self.assertIsNone(pattern.search(publish[0]),
                              f"{rel}: gate pattern matches the publish line")
            counted = [sid for sid, ln, _b in blocks
                       if sid != gate_id and pattern.search(ln)]
            self.assertTrue(counted,
                            f"{rel}: gate pattern counts no sub-steps at all")

    def test_phase9_gpu_steps_are_marked_in_headings(self):
        path = ROOT / "docs/plans/phase-9.md"
        if not path.exists():
            self.skipTest("phase-9 draft adopted and removed")
        gpu = [sid for sid, heading, _b in step_blocks(path.read_text())
               if "[GPU]" in heading]
        self.assertTrue(gpu, "phase-9 draft marks no [GPU] steps")
        # The marker must sit on step headings only, or Relay's grep would
        # list prose lines as if they were steps.
        for line in path.read_text().splitlines():
            if line.startswith("- [") and "[GPU]" in line:
                self.assertRegex(line, STEP_RE)

    def test_phase10_has_no_gpu_marked_steps(self):
        # Phase 10 is judged by scripted physics tests on a runner; marking
        # a step [GPU] there would move it to the owner's machine for no
        # reason. If a future edit needs one, this test is the record that
        # the choice changed on purpose.
        path = ROOT / "docs/plans/phase-10.md"
        if not path.exists():
            self.skipTest("phase-10 draft adopted and removed")
        gpu = [sid for sid, heading, _b in step_blocks(path.read_text())
               if "[GPU]" in heading]
        self.assertEqual(gpu, [])


if __name__ == "__main__":
    unittest.main()
