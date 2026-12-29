"""Offline regressions for operand-to-sum depth and historical comparisons."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ADDER_DIR = Path(__file__).resolve().parents[1] / "timing/adder"
sys.path.insert(0, str(ADDER_DIR))
import rtl_analyze
from rtl_analyze import analyze, rtl_compare

RESULTS = ADDER_DIR / "results"


def adder_netlist(flat=False, dead_cells=0):
    """A 2-stage cone with its deepest endpoint at y[33]. Flattening adds a buffer."""
    scope = rf"\{analyze.ADDER}" if flat else ""
    y = "data_addr" if flat else "y"
    lines = ["module soc_exp_adder(a, b, y);", "input [32:0] a, b;", "output [33:0] y;"]
    if flat:
        for port in ("a", "b"):
            lines.append(rf"wire [32:0] \{analyze.ALU}adder_in_{port} = {port};")
        lines.extend(["wire [33:0] data_addr;", "assign y = data_addr;"])
    for i in range(33):
        a, b = (rf"\{analyze.ALU}adder_in_{port} [{i}]" if flat else f"{port}[{i}]"
                for port in ("a", "b"))
        lines.append(f"{analyze.LIB}xor2_1 {scope}x{i} (.A1({a}), .A2({b}), .Z({y}[{i}]));")
    carry_in = f"{y}[32]"
    if flat:
        lines.append(f"{analyze.LIB}clkbuf_1 repair (.I({carry_in}), .Z(buffered));")
        carry_in = "buffered"
    lines.append(f"{analyze.LIB}buf_1 {scope}carry (.I({carry_in}), .Z(cout));")
    lines.append(f"assign {y}[33] = cout;")
    net = "cout"
    for i in range(dead_cells):
        lines.append(f"{analyze.LIB}buf_1 {scope}unused{i} (.I({net}), .Z(dead{i}));")
        net = f"dead{i}"
    return "\n".join(lines + ["endmodule", ""])


class Depth(unittest.TestCase):
    def test_only_paths_between_operands_and_sums(self):
        with tempfile.TemporaryDirectory() as temp:
            mapped, flat = Path(temp) / "mapped.v", Path(temp) / "flat.v"
            for dead_cells in (0, 7):
                with self.subTest(dead_cells=dead_cells):
                    mapped.write_text(adder_netlist(dead_cells=dead_cells))
                    flat.write_text(adder_netlist(flat=True, dead_cells=dead_cells))
                    self.assertEqual(rtl_analyze.module_depth(mapped),
                                     {"cells": 34 + dead_cells, "longest_path_cells": 2})
                    after = rtl_analyze.module_depth(mapped, flat)
                    self.assertEqual(after["cells"], 34 + dead_cells)
                    self.assertEqual(after["longest_path_cells"], 3)

    def test_constant_branch_does_not_set_operand_depth(self):
        with tempfile.TemporaryDirectory() as temp:
            mapped = Path(temp) / "mapped.v"
            text = adder_netlist().replace("buf_1 carry (.I(y[32])",
                                            "and2_1 carry (.A1(y[32]), .A2(const5)")
            net = "1'b1"
            chain = []
            for i in range(6):
                chain.append(f"{analyze.LIB}buf_1 tie_buf{i} (.I({net}), .Z(const{i}));")
                net = f"const{i}"
            mapped.write_text(text.replace("endmodule", "\n".join(chain + ["endmodule"])))
            self.assertEqual(rtl_analyze.module_depth(mapped)["longest_path_cells"], 2)

    def test_missing_operand_is_not_a_startpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            mapped = Path(temp) / "mapped.v"
            mapped.write_text(adder_netlist().replace(".A2(b[32])", ".A2(stray)"))
            with self.assertRaisesRegex(ValueError, "undriven.*stray"):
                rtl_analyze.module_depth(mapped)


class Comparison(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.synth = self.root / "synth"
        self.build = self.root / "pnr"
        self.synth.mkdir()
        (self.build / "sta").mkdir(parents=True)
        variant = RESULTS / "rtl-keep"
        (self.synth / "soc_top.request.json").write_bytes((variant / "synth.request.json").read_bytes())
        (self.build / "request.json").write_bytes((variant / "pnr.request.json").read_bytes())
        for stage, folder in (("synth", self.synth), ("pnr", self.build)):
            (folder / "response.json").write_bytes((variant / f"{stage}.response.json").read_bytes())
        self.mapped = self.synth / "mapped.v"
        with (ADDER_DIR.parents[2] / "synth/soc_top_synth.v").open() as netlist:
            self.mapped.write_text(netlist.readline())
        for corner in analyze.CORNERS:
            report = json.loads((variant / "sta" / f"{corner}.json").read_text())
            header = report["header"]
            liberty = self.root / header["liberty"].removeprefix("$PDK_ROOT/")
            liberty.parent.mkdir(parents=True, exist_ok=True)
            liberty.write_text(corner)
            header["liberty"] = str(liberty)
            (self.build / "sta" / f"{corner}.json").write_text(json.dumps({"header": header}))
            (self.build / "sta" / f"{corner}.txt").write_text(
                "\n".join(f"{key} {value}" for key, value in header.items()))

    def check_run(self):
        rtl_compare.check_run("rtl-keep", RESULTS, self.synth, self.build, self.mapped, self.root)

    def test_recorded_versions_match(self):
        self.check_run()

    def test_only_one_sta_corner_retimed_with_another_engine(self):
        path = self.build / "sta" / "ss_125C_3v00.json"
        record = json.loads(path.read_text())
        record["header"]["engine"] = "26Q4"
        path.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, "rtl-keep ss_125C_3v00 STA engine.*26Q3.*26Q4"):
            self.check_run()

    def test_stale_sta_json(self):
        path = self.build / "sta" / "ff_125C_3v60.txt"
        text = path.read_text()
        path.write_text(text.replace("26Q3-1510-g6cb3f2b704", "26Q4"))
        with self.assertRaisesRegex(ValueError, "ff_125C_3v60 STA text engine.*26Q4"):
            self.check_run()

    def test_wrong_sta_liberty_at_same_engine(self):
        corner = "ff_n40C_3v60"
        path = self.build / "sta" / f"{corner}.json"
        record = json.loads(path.read_text())
        original = record["header"]["liberty"]
        wrong = self.root / "other.lib"
        wrong.write_bytes(b"other library")
        record["header"]["liberty"] = str(wrong)
        path.write_text(json.dumps(record))
        raw = path.with_suffix(".txt")
        raw.write_text(raw.read_text().replace(original, str(wrong)))
        with self.assertRaisesRegex(ValueError, f"{corner} STA Liberty SHA-256"):
            self.check_run()

    def test_synthesis_frontend_changed(self):
        path = self.synth / "response.json"
        response = json.loads(path.read_text())
        response["provenance"]["sv_frontend"]["sv2v_version"] = "other build"
        path.write_text(json.dumps(response))
        with self.assertRaisesRegex(ValueError, "synth sv_frontend.*other build"):
            self.check_run()

    def test_changed_placement_seed(self):
        path = self.build / "request.json"
        request = json.loads(path.read_text())
        request["seed"] += 1
        path.write_text(json.dumps(request))
        with self.assertRaisesRegex(ValueError, "pnr request seed"):
            self.check_run()

    def test_generated_source_changed_since_synthesis(self):
        request, response = self.synth / "soc_top.request.json", self.synth / "response.json"
        request.write_text(json.dumps({"sources": ["core.v", "rom.v"]}))
        (self.synth / "core.v").write_bytes(b"core")
        rom = self.synth / "rom.v"
        rom.write_bytes(b"rom")
        digest = "sha256:da85c9f2991d47793b60099bb9fd91535e9f9bb9722500164d4df2bb8f40712d"
        response.write_text(json.dumps({"provenance": {"input": {"content_hash": digest}}}))
        rtl_compare.check_sources(request, response)
        rom.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "synthesis sources"):
            rtl_compare.check_sources(request, response)

    def test_shared_input_digest(self):
        name = "gf180mcuD/test.lib"
        path = self.root / name
        path.write_bytes(b"archived")
        (self.root / "inputs.sha256").write_text(f"{rtl_compare.sha256(path)}  {name}\n")
        rtl_compare.check_inputs(self.root, self.root)
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "test.lib SHA-256"):
            rtl_compare.check_inputs(self.root, self.root)


if __name__ == "__main__":
    unittest.main()
