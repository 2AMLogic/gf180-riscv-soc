"""Antenna record regressions. The connectivity tests use the pinned KLayout wheel."""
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

try:
    from klayout import db
except ModuleNotFoundError:
    db = None

if db is not None:
    from klayout.rdb import ReportDatabase
    from name_nets import (
        candidate_nets_by_area,
        extract_connectivity,
        pin_net,
        verilog_nets,
    )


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

    def test_published_deck_reports_are_well_formed(self):
        record = LAYOUT / "out/antenna"
        files = json.loads((ANTENNA / "evidence-files.json").read_text())
        for name in files:
            if name.endswith(".lyrdb"):
                with self.subTest(name=name):
                    items = list(read_items(record / name))
                    if db is not None:
                        database = ReportDatabase()
                        database.load(str(record / name))
                        self.assertEqual(database.num_items(), len(items))


@unittest.skipIf(db is None, "requires the KLayout wheel")
class ConnectivityTest(unittest.TestCase):
    def test_touching_segments_connect_via_stacks(self):
        layout = db.Layout()
        layout.dbu = 0.01
        cell = layout.create_cell("segments")
        layers = {"Metal1": layout.layer(34, 0), "Via1": layout.layer(35, 0), "Metal2": layout.layer(36, 0)}
        for x in (0, 100, 200):
            cell.shapes(layers["Metal1"]).insert(db.Box(x, 0, x + 100, 20))
        cell.shapes(layers["Metal1"]).insert(db.Box(400, 0, 420, 20))
        for x in (0, 280, 400):
            cell.shapes(layers["Via1"]).insert(db.Box(x, 0, x + 20, 20))
            cell.shapes(layers["Metal2"]).insert(db.Box(x, 0, x + 20, 60))
        extraction, conductors = extract_connectivity(layout, cell, layers, {})
        metal2 = conductors["Metal2"]
        net = extraction.probe_net(metal2, db.Point(10, 40))
        self.assertEqual(extraction.probe_net(metal2, db.Point(290, 40)).cluster_id, net.cluster_id)
        self.assertNotEqual(extraction.probe_net(metal2, db.Point(410, 40)).cluster_id, net.cluster_id)
        self.assertEqual(extraction.shapes_of_net(net, conductors["Metal1"]).merged().perimeter(), 640)
        area = 300 * 20 * layout.dbu**2
        self.assertEqual(candidate_nets_by_area(extraction, conductors["Metal1"], [area], layout.dbu),
                         {net.cluster_id})

    def test_deck_normalization_keeps_xml_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "test.lyrdb"
            log = Path(tmp) / "test.log"
            pdk, repo = "/test/pdk&root", "/test/repo.with-symbols"
            database = ReportDatabase()
            database.top_cell_name = "control"
            database.generator = f"drc: script='{pdk}/deck.rb'"
            database.save(str(report))
            log.write_text(f"{pdk}/deck.rb at {repo}\n")
            result = subprocess.run([sys.executable, str(ANTENNA / "check_deck_report.py"),
                                     str(report), str(log), "control", pdk, repo],
                                    check=True, capture_output=True, text=True)
            self.assertEqual(result.stdout.strip(), "0")
            database.load(str(report))
            self.assertEqual(database.generator, "drc: script='[PDK_ROOT]/deck.rb'")
            self.assertEqual(log.read_text(), "[PDK_ROOT]/deck.rb at [REPO]\n")

    def test_deck_marker_connects_to_transformed_sram_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            layout = db.Layout()
            layout.dbu = 0.001
            top = layout.create_cell("top")
            sram = layout.create_cell("sram_256x32")
            sram.shapes(layout.layer(36, 0)).insert(db.Box(0, 0, 100, 20))
            sram.shapes(layout.layer(36, 10)).insert(db.Text("Q[7]", db.Trans(25, 5)))
            instance = top.insert(db.CellInstArray(sram.cell_index(), db.Trans(500, 500)))
            instance.set_property(1, "mem_0")
            gds, markers, klt, verilog, out = [work / name for name in (
                "route.gds", "markers.json", "klt.json", "route.v", "nets.json",
            )]
            layout.write(str(gds))
            markers.write_text(json.dumps([{
                "category": "ANT.16_i_ANT.3", "cell": "top", "multiplicity": 1,
                "shapes": [[[[0.5, 0.5], [0.6, 0.5], [0.6, 0.52], [0.5, 0.52]]]],
                "RATIO": 450.0, "ANT_PERIMETER": 0.24 * 0.54,
            }, {"category": "ANT.8", "cell": "top", "multiplicity": 2, "shapes": []}]))
            klt.write_text('{"violating_gates": []}')
            bus = ", ".join(f"q{bit}" for bit in reversed(range(32)))
            verilog.write_text(f"sram_256x32 mem_0 (.Q({{{bus}}}));\n")

            subprocess.run([sys.executable, str(ANTENNA / "name_nets.py"),
                            *map(str, (gds, markers, klt, verilog, out))],
                           check=True, capture_output=True, text=True)
            result = json.loads(out.read_text())
            self.assertEqual(result["deck_items"], 3)
            metal, contact = result["deck"]
            self.assertEqual(contact["items"], 2)
            candidate, = metal["candidates"]
            self.assertTrue(candidate["geometry_matches"])
            self.assertEqual(candidate["net"], "q7")
            self.assertEqual(candidate["sram_pins"], ["mem_0.Q[7]"])

    def test_sram_bus_pin_uses_msb_first_concatenation(self):
        nets = verilog_nets((LAYOUT / "out/route/soc_top.v").read_text())
        macro = "u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro"
        net = "u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0]"
        for bit in (0, 7, 31):
            self.assertEqual(pin_net(nets[macro], "sram_256x32", f"Q[{bit}]"), f"{net}[{bit}]")
        self.assertIsNone(pin_net(nets[macro], "sram_256x32", "Q[32]"))
        self.assertIsNone(pin_net({"Q": ["unknown_width"]}, "sram_256x32", "Q[0]"))


if __name__ == "__main__":
    unittest.main()
