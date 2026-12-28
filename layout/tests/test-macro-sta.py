#!/usr/bin/env python3
"""Tests for the report parser of layout/timing/macro_sta.py (issue #263): an
unusable corner must be refused, never tabled with a slack. No toolchain."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "timing"))
import macro_sta  # noqa: E402

RUN = Path(__file__).resolve().parents[1] / "timing/runs/macro-sta"


class Recorded(unittest.TestCase):
    """The committed ss_125C report, and mutations of it."""

    @classmethod
    def setUpClass(cls):
        cls.text = (RUN / "ss_125C_3v00.txt").read_text()

    def refused(self, old, new, message):
        self.assertIn(old, self.text)
        with self.assertRaisesRegex(ValueError, message):
            macro_sta.parse(self.text.replace(old, new, 1), 8)

    def test_recorded_report_parses(self):
        result = macro_sta.parse(self.text, 8)
        self.assertEqual(len(result["instances"]), 8)
        self.assertIsNone(result["paths"]["between"]["setup"])
        self.assertIn("clk_to_q_ns", result["paths"]["leave"]["setup"])

    def test_instance_count(self):
        with self.assertRaisesRegex(ValueError, "expected 9"):
            macro_sta.parse(self.text, 9)

    def test_unresolved_instance(self):
        self.refused("sram_256x32__ss_125C_2v97 sram_256x32", "NONE NONE", "not resolved")

    def test_engine_error(self):
        self.refused("===M263_INSTANCES_BEGIN===", "Error: x\n===M263_INSTANCES_BEGIN===", "Error: x")

    def test_missing_section(self):
        self.refused("===M263_PINS_END===", "", "no PINS section")

    def test_path_outside_the_classes(self):
        head, tail = self.text.split("===M263_PATH_all_setup_BEGIN===")
        value = macro_sta.path_result(tail)["slack_ns"]
        tail = tail.replace(f"{value:.4f}   slack", f"{value - 1:.4f}   slack", 1)
        with self.assertRaisesRegex(ValueError, "outside the path classes"):
            macro_sta.parse(head + "===M263_PATH_all_setup_BEGIN===" + tail, 8)

    def test_uncovered_corner_has_blank_slack(self):
        table = macro_sta.tables({"corners": [{"logic": "l", "sram": "s", "voltage_offset_mv": 0,
                                               "covered": False, "reason": "missing"}]})
        rows = table.splitlines()[2:]
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(row.split("|")[6].strip() == "" for row in rows))


if __name__ == "__main__":
    unittest.main()
