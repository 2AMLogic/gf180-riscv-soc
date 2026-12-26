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

from classify import classify, collapse_passes, router_passes
from klt_manifest import validate_report
from parse_lyrdb import read_items
from router_nets import parse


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

    def test_router_passes_come_from_the_scoped_route_metrics(self):
        metrics = {"route_pass:0__antenna__violating__nets": 242, "route_pass:0__antenna__violating__pins": 293,
                   "route_pass:2__antenna__violating__nets": 0, "antenna__violating__nets": 0,
                   "route_pass:1__antenna__violating__nets": 16}
        self.assertEqual(router_passes(metrics), [
            {"detailed_route_pass": 0, "antenna_violating_nets": 242, "antenna_violating_pins": 293},
            {"detailed_route_pass": 1, "antenna_violating_nets": 16, "antenna_violating_pins": None},
            {"detailed_route_pass": 2, "antenna_violating_nets": 0, "antenna_violating_pins": None}])
        self.assertEqual(router_passes({}), [])
        counted = {"route_pass:%d__antenna__violating__nets" % i: n for i, n in enumerate([5, 0, 0, 3, 0])}
        self.assertEqual(collapse_passes(router_passes(counted)),
                         [(5, None, "0"), (0, None, "1 to 2"), (3, None, "3"), (0, None, "4")])

    def test_route_log_parser_keeps_the_violated_levels_per_pass(self):
        log = "\n".join([
            "===KLT_ANTENNA_CANDIDATES_BEGIN===",
            "KLT_ANTENNA_REPAIR_PASS pass=1 of 2",
            "Net: net_a",
            "  Pin:   u1/I (inv_1)",
            "    Layer: Metal1",
            "      Partial area ratio:    1.13",
            "      Required ratio:    0.00 (Gate area) ",
            "    Layer: Metal3",
            "      Partial area ratio:  444.23",
            "      Required ratio:  400.00 (Side area) (VIOLATED)",
            "  Pin:   u2/I (inv_1)",
            "    Layer: Metal3",
            "      Partial area ratio:  10.00",
            "      Required ratio:  400.00 (Side area) ",
            "[INFO ANT-0002] Found 1 net violations.",
            "[INFO ANT-0001] Found 1 pin violations.",
            "===KLT_ANTENNA_CANDIDATES_END===",
            "===KLT_ANTENNA_VIOLATIONS_BEGIN===",
            "[INFO ANT-0002] Found 0 net violations.",
            "[INFO ANT-0001] Found 0 pin violations.",
            "===KLT_ANTENNA_VIOLATIONS_END===",
        ])
        passes = parse(log)
        self.assertEqual([state["repair_pass"] for state in passes], [1, None])
        self.assertEqual(passes[0]["nets"], {"net_a": [
            {"pin": "u1/I", "master": "inv_1", "violated_levels": [
                {"layer": "Metal3", "model": "Side area", "ratio": 444.23, "limit": 400.0}]}]})
        self.assertEqual((passes[0]["net_violations"], passes[0]["pin_violations"]), (1, 1))
        self.assertEqual(passes[1]["nets"], {})

    def test_published_router_net_list_matches_the_route_metrics(self):
        record = LAYOUT / "out/antenna"
        net_list = json.loads((record / "soc_top.router-antenna.json").read_text())
        metrics = json.loads((LAYOUT / "out/route/soc_top_route_metrics.json").read_text())
        passes = router_passes(metrics)
        # The log's pass k is the check before repair k, so after route pass k - 1.
        logged = net_list["passes"][:-1]
        self.assertEqual([state["repair_pass"] for state in logged], list(range(1, len(passes) + 1)))
        for state, counted in zip(logged, passes):
            with self.subTest(repair_pass=state["repair_pass"]):
                pins = sum(len(v) for v in state["nets"].values())
                self.assertEqual((state["net_violations"], state["pin_violations"]),
                                 (counted["antenna_violating_nets"], counted["antenna_violating_pins"]))
                self.assertEqual((len(state["nets"]), pins),
                                 (counted["antenna_violating_nets"], counted["antenna_violating_pins"]))
        final = net_list["passes"][-1]
        self.assertEqual((final["repair_pass"], final["net_violations"], final["pin_violations"]),
                         (None, metrics["antenna__violating__nets"], metrics["antenna__violating__pins"]))
        self.assertTrue(all(pin["violated_levels"] for state in logged for v in state["nets"].values()
                            for pin in v))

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
