"""Check antenna connectivity and the published reports with KLayout."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from klayout import db
from klayout.rdb import ReportDatabase

LAYOUT = Path(__file__).resolve().parents[1]
ANTENNA = LAYOUT / "antenna"
sys.path.insert(0, str(ANTENNA))

from name_nets import (
    candidate_nets_by_area,
    extract_connectivity,
    pin_net,
    verilog_nets,
)
from parse_lyrdb import read_items


def write_deck(path, items):
    """Write (rule, multiplicity, um polygon points, measurements) as the deck writes its report."""
    rows = []
    for rule, multiplicity, points, measurements in items:
        values = [f"polygon: ({';'.join(f'{x},{y}' for x, y in points)})"] if points else []
        values += [f"[#{name}] float: {value}" for name, value in measurements.items()]
        rows.append(
            f"<item><category>'{rule}'</category><cell>top</cell>"
            f"<multiplicity>{multiplicity}</multiplicity><values>"
            + "".join(f"<value>{value}</value>" for value in values)
            + "</values></item>"
        )
    path.write_text(f"<report-database><items>{''.join(rows)}</items></report-database>\n")


def name_fixture(layout, items, manifest, netlist):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        gds, deck, klt, verilog, out = [work / name for name in (
            "route.gds", "deck.lyrdb", "klt.json", "route.v", "nets.json",
        )]
        layout.write(str(gds))
        write_deck(deck, items)
        klt.write_text(json.dumps(manifest))
        verilog.write_text(netlist)
        subprocess.run([sys.executable, str(ANTENNA / "name_nets.py"), gds, deck, klt, verilog, out],
                       check=True, capture_output=True)
        return json.loads(out.read_text())


class ConnectivityTest(unittest.TestCase):
    def test_published_deck_reports_are_well_formed(self):
        record = LAYOUT / "out/antenna"
        files = json.loads((ANTENNA / "evidence-files.json").read_text())
        for name in files:
            if name.endswith(".lyrdb"):
                with self.subTest(name=name):
                    items = list(read_items(record / name))
                    database = ReportDatabase()
                    database.load(str(record / name))
                    self.assertEqual(database.num_items(), len(items))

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
        layout = db.Layout()
        layout.dbu = 0.001
        top = layout.create_cell("top")
        sram = layout.create_cell("sram_256x32")
        sram.shapes(layout.layer(36, 0)).insert(db.Box(0, 0, 100, 20))
        sram.shapes(layout.layer(36, 10)).insert(db.Text("Q[7]", db.Trans(25, 5)))
        instance = top.insert(db.CellInstArray(sram.cell_index(), db.Trans(500, 500)))
        instance.set_property(1, "mem_0")
        items = [
            ("ANT.16_i_ANT.3", 1, [(0.5, 0.5), (0.6, 0.5), (0.6, 0.52), (0.5, 0.52)],
             {"RATIO": 450.0, "ANT_PERIMETER": 0.24 * 0.54}),
            ("ANT.8", 2, [], {}),
        ]
        bus = ", ".join(f"q{bit}" for bit in reversed(range(32)))
        result = name_fixture(layout, items, {"violating_gates": []}, f"sram_256x32 mem_0 (.Q({{{bus}}}));\n")
        self.assertEqual(result["deck_items"], 3)
        metal, contact = result["deck"]
        self.assertEqual(contact["items"], 2)
        candidate, = metal["candidates"]
        self.assertTrue(candidate["geometry_matches"])
        self.assertEqual(candidate["net"], "q7")
        self.assertEqual(candidate["sram_pins"], ["mem_0.Q[7]"])

    def test_deck_component_ends_at_the_rule_layer(self):
        layout = db.Layout()
        layout.dbu = 0.001
        top = layout.create_cell("top")
        metal2 = layout.layer(36, 0)
        top.shapes(metal2).insert(db.Box(0, 0, 1000, 200))
        # The diode is on the same routed net via Metal3.
        diode = layout.create_cell("lib__antenna")
        diode.shapes(metal2).insert(db.Box(0, 0, 300, 200))
        diode.shapes(layout.layer(36, 10)).insert(db.Text("D", db.Trans(100, 100)))
        inst = top.insert(db.CellInstArray(diode.cell_index(), db.Trans(2000, 0)))
        inst.set_property(1, "fix")
        for x in (100, 2100):
            top.shapes(layout.layer(38, 0)).insert(db.Box(x, 50, x + 50, 150))
        top.shapes(layout.layer(42, 0)).insert(db.Box(100, 50, 2150, 150))
        # A second net intersects the marker but extends beyond it.
        top.shapes(metal2).insert(db.Box(950, 240, 1950, 440))
        top.shapes(layout.layer(36, 10)).insert(db.Text("other", db.Trans(1200, 300)))
        items = [("ANT.16_i_ANT.3", 2, [(0, 0), (1, 0), (1, 0.25), (0, 0.25)],
                  {"RATIO": 450.0, "ANT_PERIMETER": 2.4 * 0.54})]
        result = name_fixture(layout, items, {"violating_gates": []}, "lib__antenna fix (.D(data));\n")
        group, = result["deck"]
        candidate, = group["candidates"]
        self.assertEqual(candidate["net"], "data")
        self.assertTrue(candidate["geometry_matches"])
        self.assertEqual(candidate["perimeter_um_at_layer"], 2.4)
        self.assertEqual(candidate["perimeter_um"], 3.4)
        self.assertEqual(candidate["antenna_cells_at_layer"], [])
        self.assertEqual(candidate["antenna_cells"], ["fix"])
        self.assertEqual(candidate["marker_count"], 2)

    def test_klt_uses_reported_label_layers_and_gate_box(self):
        layout = db.Layout()
        layout.dbu = 0.001
        top = layout.create_cell("top")
        inv = layout.create_cell("inv")
        for layer, box in [
            (30, db.Box(0, 0, 1000, 100)), (22, db.Box(0, 0, 500, 100)),
            (33, db.Box(0, 0, 100, 100)), (34, db.Box(0, 0, 1000, 21000)),
            (35, db.Box(0, 0, 100, 100)), (36, db.Box(0, 0, 1000, 200)),
        ]:
            inv.shapes(layout.layer(layer, 0)).insert(box)
        inv.shapes(layout.layer(34, 10)).insert(db.Text("I", db.Trans(10, 10)))
        for x, name in [(0, "a"), (2000, "b")]:
            inst = top.insert(db.CellInstArray(inv.cell_index(), db.Trans(x, 0)))
            inst.set_property(1, name + "_inv")
            top.shapes(layout.layer(36, 10)).insert(db.Text(name, db.Trans(x + 10, 10)))
        gate = {
            "net": "I", "gate_area_um2": 0.05,
            "levels": [
                {"layer": "Poly2", "step_area_um2": 0.1, "verdict": "unchecked"},
                {"layer": "Metal1", "step_area_um2": 21.0, "verdict": "violate",
                 "antenna_ratio": 422, "antenna_ratio_max": 400},
                {"layer": "Metal2", "step_area_um2": 0.2, "verdict": "violate",
                 "antenna_ratio": 426, "antenna_ratio_max": 400},
            ],
        }
        gates = [
            dict(gate, gate_id=str(i), bbox={"left": x, "right": x + 1000, "bottom": 0, "top": 100})
            for i, x in enumerate((0, 2000, 1))
        ]
        gates.append(dict(gates[0], gate_id="3", net="incorrect"))
        gates.append(dict(gate, gate_id="4"))  # Older report without a box, two matches.
        gates.append(dict(gates[0], gate_id="5", gate_area_um2=0.06))
        levels = [*gate["levels"][:2], dict(gate["levels"][2], step_area_um2=0.3)]
        gates.append(dict(gates[0], gate_id="6", levels=levels))
        manifest = {"violating_gates": gates, "provenance": {
            "label_layers": [{"name": "Metal1", "label_layer": "34/10"}],
        }}
        result = name_fixture(layout, [], manifest, "inv a_inv (.I(a));\ninv b_inv (.I(b));\n")
        rows = result["klt"]
        self.assertEqual([r["net"] for r in rows], ["a", "b", None, None, None, None, None])
        self.assertEqual([r["match_count"] for r in rows], [1, 1, 0, 0, 2, 0, 0])

    def test_sram_bus_pin_uses_msb_first_concatenation(self):
        # The routed netlist's macro statements, which check_layout.py holds
        # to the netlist: the netlist itself may be in the artifact store.
        nets = verilog_nets((LAYOUT / "out/route/soc_top.macros.v").read_text())
        self.assertEqual(len(nets), 8)
        macro = "u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro"
        net = "u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0]"
        for bit in (0, 7, 31):
            self.assertEqual(pin_net(nets[macro], "sram_256x32", f"Q[{bit}]"), f"{net}[{bit}]")
        self.assertIsNone(pin_net(nets[macro], "sram_256x32", "Q[32]"))
        self.assertIsNone(pin_net({"Q": ["unknown_width"]}, "sram_256x32", "Q[0]"))


if __name__ == "__main__":
    unittest.main()
