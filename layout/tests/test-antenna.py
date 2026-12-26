"""Toolchain-free antenna record and runner regressions."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LAYOUT = Path(__file__).resolve().parents[1]
ANTENNA = LAYOUT / "antenna"
sys.path.insert(0, str(ANTENNA))

from classify import classify
from klt_manifest import validate_report
from parse_lyrdb import read_items


class RecordTest(unittest.TestCase):
    def test_report_verdict_must_agree_with_exit_status(self):
        for verdict, status in (("pass", "clean"), ("pass_partial", "clean_partial"), ("violate", "violations")):
            report = {"pdk": "gf180mcu", "status": status, "gate_count": 1, "gates": [{"antenna_verdict": verdict}]}
            exit_code = 3 if verdict == "violate" else 0
            validate_report(report, exit_code)
            with self.assertRaises(ValueError):
                validate_report(report, 1)
            with self.assertRaises(ValueError):
                validate_report(report, 3 - exit_code)
            with self.assertRaises(ValueError):
                validate_report({**report, "gates": []}, exit_code)

    def test_klt_runner_rejects_error_and_missing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "control.erc.json"
            env = {**os.environ, "ANTENNA_HELPER": str(ANTENNA / "run_common.sh"),
                   "ANTENNA_TEST_REPORT": str(report)}
            script = """
                set -euo pipefail
                source "$ANTENNA_HELPER"
                klt=(fake_klt)
                fake_klt() { return "$ANTENNA_TEST_EXIT"; }
                run_klt_erc control.gds antenna_ctrl "$ANTENNA_TEST_REPORT"
            """
            report.write_text("old report")
            for exit_code in (0, 1, 3):
                with self.subTest(exit_code=exit_code):
                    result = subprocess.run(["bash", "-c", script], check=False, text=True, capture_output=True,
                                            env={**env, "ANTENNA_TEST_EXIT": str(exit_code)})
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("already exists", result.stderr)
            report.unlink()
            for exit_code, error in ((1, "exit 1"), (0, "did not write"), (3, "did not write")):
                with self.subTest(exit_code=exit_code):
                    result = subprocess.run(["bash", "-c", script], check=False, text=True, capture_output=True,
                                            env={**env, "ANTENNA_TEST_EXIT": str(exit_code)})
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(error, result.stderr)

    def test_group_and_rule_totals_are_independent_of_candidate_count(self):
        deck = [
            {"rule": "ANT.16_i_ANT.4", "items": 5, "candidates": [
                {"net": "a", "geometry_matches": True},
                {"net": "b", "geometry_matches": True},
            ]},
            {"rule": "ANT.8", "items": 3, "candidates": []},
            {"rule": "ANT.16_ii_ANT.3", "items": 2, "candidates": [
                {"net": "c", "geometry_matches": False},
            ]},
        ]
        report = {"deck_items": 10, "deck": deck, "klt": [
            {"gate_id": "gate1", "net": None}, {"gate_id": "gate2", "net": "a"}, {"gate_id": "gate3", "net": "c"},
        ]}
        result = classify(report, {})
        summary = result["summary"]
        self.assertEqual(summary["deck_items"], 10)
        self.assertEqual(summary["deck_groups"], 3)
        self.assertEqual(summary["deck_associations"]["supported"], {"groups": 1, "items": 5})
        self.assertEqual(summary["deck_associations"]["provisional"], {"groups": 1, "items": 2})
        self.assertEqual(summary["deck_rules"]["ANT.8"], {"groups": 1, "items": 3})
        self.assertEqual([group["klt_overlap"] for group in result["deck"]], ["observed", "unknown", "unknown"])
        self.assertEqual([gate["deck_overlap"] for gate in result["klt"]], ["unknown", "observed", "unknown"])
        with self.assertRaises(ValueError):
            classify({**report, "deck_items": 9}, {})

    def test_published_deck_results(self):
        record = LAYOUT / "out/antenna"
        classification = json.loads((record / "soc_top.antenna-classification.json").read_text())
        markers = read_items(record / "soc_top.pdk-antenna.lyrdb")
        self.assertEqual(sum(item["multiplicity"] for item in markers), classification["summary"]["deck_items"])
        for control, flagged in (("unprotected", True), ("diode", False), ("thin", True), ("no_wire", False)):
            with self.subTest(control=control):
                items = list(read_items(record / "controls" / f"antenna_ctrl_{control}.lyrdb"))
                self.assertEqual(bool(items), flagged)


if __name__ == "__main__":
    unittest.main()
