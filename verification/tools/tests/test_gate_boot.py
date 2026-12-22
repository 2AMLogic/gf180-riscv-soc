"""Fixture tests for the gate-level boot run: its input check and its negative control.

    python3 -I verification/tools/tests/test_gate_boot.py

tools/check_gate_inputs.py runs against a fixture tree with every pin in
place, then with each input off its pin: the netlist against
manifests/item1-inventory.json, the cell models against the open_pdks revision
of .github/open-pdks-revision, the macro model against reuse.lock.json. The
runner targets are in test_runner_layer.py. tools/check_gate_negative.py
plants its one-cell fault in the committed netlist and reads fixture results;
a refused input, a missing results file or another failure message must not
pass for the named assertion. None of this needs iverilog, cocotb or the PDK.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
TOOLS = REPO / "verification" / "tools"
CHECK = TOOLS / "check_gate_inputs.py"

REVISION = "f" * 40
SRAM_COMMIT = "4" * 40
NETLIST = b"module soc_top; endmodule\n"
MODEL = b"module sram_256x32; endmodule\n"
PRIMITIVES = b"primitive p(q, a); endprimitive\n"
CELLS = b"module cell; endmodule\n"
LIB = "gf180mcu_fd_sc_mcu7t5v0"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def build_repo(root):
    """A repo with the netlist, the macro model and every pin in place."""
    write(root / "synth" / "soc_top_synth.v", NETLIST)
    write(root / "build" / "sram-model" / "sram_256x32.v", MODEL)
    write(root / ".github" / "open-pdks-revision", REVISION.encode() + b"\n")
    write(root / "manifests" / "item1-inventory.json", json.dumps({
        "derived": [{"path": "synth/soc_top_synth.v",
                     "recorded": {"derived_sha256": sha(NETLIST)}}]}).encode())
    write(root / "reuse.lock.json", json.dumps({
        "edges": [{"name": "gf180-sram", "commit": SRAM_COMMIT}],
        "imports": [{"from": "2AMLogic/gf180-sram", "commit": SRAM_COMMIT,
                     "files": [{"upstream": "views/sram_256x32.v", "sha256": sha(MODEL)}]}]}).encode())
    write(root / "verification" / "tools" / "gate_cell_model_pins.json", json.dumps({
        "open_pdks_revision": REVISION,
        "sha256": {"primitives.v": sha(PRIMITIVES), f"{LIB}.v": sha(CELLS)}}).encode())


def build_pdk(root):
    """A gf180mcuD tree at REVISION with the library's two Verilog files."""
    write(root / "gf180mcuD" / "SOURCES", f"gf180mcu {REVISION[:7]}\nopen_pdks {REVISION}\n".encode())
    verilog = root / "gf180mcuD" / "libs.ref" / LIB / "verilog"
    write(verilog / "primitives.v", PRIMITIVES)
    write(verilog / f"{LIB}.v", CELLS)
    return verilog


class GateInputs(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.repo = self.root / "repo"
        self.pdk = self.root / "pdk"
        build_repo(self.repo)
        self.verilog = build_pdk(self.pdk)
        self.json = self.root / "out" / "inputs.json"

    def check(self, *args, pdk=True):
        cmd = [sys.executable, "-I", str(CHECK), "--repo", str(self.repo), "--json", str(self.json)]
        if pdk:
            cmd += ["--pdk-root", str(self.pdk)]
        return subprocess.run(cmd + list(args), capture_output=True, text=True, check=False)

    def test_pinned_inputs_pass_and_are_recorded(self):
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stderr)
        for line in ("ok    netlist     " + sha(NETLIST),
                     "ok    cell model  " + sha(PRIMITIVES),
                     "ok    cell model  " + sha(CELLS),
                     "ok    PDK         gf180mcuD open_pdks " + REVISION,
                     "ok    macro model " + sha(MODEL)):
            self.assertIn(line, r.stdout)
        self.assertEqual(r.stderr, "")
        facts = json.loads(self.json.read_text())
        self.assertEqual(facts["netlist"], {
            "path": str(self.repo / "synth" / "soc_top_synth.v"),
            "sha256": sha(NETLIST), "pinned_sha256": sha(NETLIST)})
        self.assertEqual(facts["cell_models"]["open_pdks_revision"], REVISION)
        self.assertEqual([f["path"] for f in facts["cell_models"]["files"].values()],
                         [str(self.verilog / "primitives.v"), str(self.verilog / f"{LIB}.v")])
        self.assertEqual(facts["macro_model"]["sha256"], sha(MODEL))
        self.assertEqual(facts["macro_model"]["gf180_sram_commit"], SRAM_COMMIT)

    def test_changed_netlist_is_refused_with_both_digests(self):
        changed = write(self.repo / "synth" / "soc_top_synth.v", NETLIST + b"// one cell changed\n")
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("netlist " + str(changed), r.stderr)
        self.assertIn(sha(changed.read_bytes()), r.stderr)
        self.assertIn(sha(NETLIST), r.stderr)
        self.assertNotIn("ok    netlist", r.stdout)
        self.assertFalse(self.json.exists())

    def test_missing_netlist_is_refused(self):
        (self.repo / "synth" / "soc_top_synth.v").unlink()
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("netlist missing", r.stderr)

    def test_missing_pdk_is_the_reason_not_a_pass(self):
        r = self.check("--pdk-root", str(self.root / "nowhere"), pdk=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("PDK not found", r.stderr)
        self.assertIn(str(self.root / "nowhere" / "gf180mcuD" / "SOURCES"), r.stderr)
        self.assertIn(".github/open-pdks-revision", r.stderr)
        self.assertNotIn("ok    PDK", r.stdout)
        self.assertFalse(self.json.exists())

    def test_other_pdk_revision_is_refused(self):
        sources = self.pdk / "gf180mcuD" / "SOURCES"
        sources.write_text(f"open_pdks {'a' * 40}\n")
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("open_pdks " + "a" * 40, r.stderr)
        self.assertIn("pinned " + REVISION, r.stderr)

    def test_missing_cell_model_file_is_refused_by_name(self):
        for name in ("primitives.v", f"{LIB}.v"):
            with self.subTest(name=name):
                path = self.verilog / name
                data = path.read_bytes()
                path.unlink()
                r = self.check()
                self.assertEqual(r.returncode, 1)
                self.assertIn("cell model missing: " + str(path), r.stderr)
                path.write_bytes(data)

    def test_named_cell_model_paths_are_checked_where_they_are(self):
        copies = [write(self.root / "elsewhere" / n, d)
                  for n, d in (("primitives.v", PRIMITIVES), (f"{LIB}.v", CELLS))]
        r = self.check("--cell-model", str(copies[0]), "--cell-model", str(copies[1]))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([f["path"] for f in json.loads(self.json.read_text())["cell_models"]["files"].values()],
                         [str(c) for c in copies])
        for c in copies:
            self.assertIn("ok    cell model  " + sha(c.read_bytes()) + "  " + str(c), r.stdout)

    def test_changed_cell_model_is_refused_with_sources_intact(self):
        sources = (self.pdk / "gf180mcuD" / "SOURCES").read_bytes()
        for name in ("primitives.v", f"{LIB}.v"):
            with self.subTest(name=name):
                path = self.verilog / name
                data = path.read_bytes()
                path.write_bytes(data + b"// changed\n")
                r = self.check()
                self.assertEqual(r.returncode, 1)
                self.assertIn(f"cell model {path}: sha256 {sha(path.read_bytes())}, pinned {sha(data)}", r.stderr)
                self.assertNotIn("ok    cell model", r.stdout)
                self.assertFalse(self.json.exists())
                path.write_bytes(data)
        self.assertEqual((self.pdk / "gf180mcuD" / "SOURCES").read_bytes(), sources)

    def test_digests_of_another_revision_are_refused(self):
        pins = self.repo / "verification" / "tools" / "gate_cell_model_pins.json"
        pins.write_text(pins.read_text().replace(REVISION, "b" * 40))
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("digests are for open_pdks " + "b" * 40, r.stderr)

    def test_the_committed_digests_are_for_the_pinned_revision(self):
        pins = json.loads((TOOLS / "gate_cell_model_pins.json").read_text())
        self.assertEqual(pins["open_pdks_revision"],
                         (REPO / ".github" / "open-pdks-revision").read_text().strip())
        self.assertEqual(sorted(pins["sha256"]), sorted(("primitives.v", f"{LIB}.v")))

    def test_one_cell_model_of_the_pair_is_refused(self):
        for paths in ([self.verilog / "primitives.v"], [self.verilog / "primitives.v"] * 2):
            with self.subTest(paths=paths):
                r = self.check(*sum([["--cell-model", str(p)] for p in paths], []))
                self.assertEqual(r.returncode, 1)
                self.assertIn("not both of", r.stderr)
                self.assertIn("primitives.v", r.stderr)
                self.assertIn(f"{LIB}.v", r.stderr)

    def test_changed_macro_model_is_refused(self):
        changed = write(self.repo / "build" / "sram-model" / "sram_256x32.v", MODEL + b"// changed\n")
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("macro model " + str(changed), r.stderr)
        self.assertIn(sha(changed.read_bytes()), r.stderr)
        self.assertIn(sha(MODEL), r.stderr)

    def test_missing_macro_model_names_the_fetch(self):
        (self.repo / "build" / "sram-model" / "sram_256x32.v").unlink()
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("macro model missing", r.stderr)
        self.assertIn("scripts/fetch-sram-model.sh", r.stderr)

    def test_empty_revision_pin_is_refused(self):
        (self.repo / ".github" / "open-pdks-revision").write_text("\n")
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn(".github/open-pdks-revision", r.stderr)

    def test_every_off_pin_input_is_named(self):
        (self.repo / "synth" / "soc_top_synth.v").write_bytes(b"changed\n")
        (self.verilog / "primitives.v").unlink()
        (self.repo / "build" / "sram-model" / "sram_256x32.v").unlink()
        r = self.check()
        self.assertEqual(r.returncode, 1)
        for reason in ("netlist " + str(self.repo / "synth" / "soc_top_synth.v"),
                       "cell model missing: " + str(self.verilog / "primitives.v"),
                       "macro model missing"):
            self.assertIn(reason, r.stderr)

    def test_clean_target_refuses_changed_copy_even_with_its_digest(self):
        verification = self.repo / "verification"
        for name in ("GNUmakefile", "Makefile"):
            shutil.copy(REPO / "verification" / name, verification)
        shutil.copy(CHECK, verification / "tools")
        # The make target probes cocotb; the input check needs only Python.
        (verification / "cocotb.py").touch()
        copy = write(self.root / "copy.v", NETLIST + b"// changed\n")
        digest = sha(copy.read_bytes())
        run = subprocess.run(
            ["make", "-C", str(verification), "soc-gate-gf180",
             f"GATE_NETLIST={copy}", f"GATE_NETLIST_SHA256={digest}",
             f"PYTHON_BIN={sys.executable}", f"PDK_ROOT={self.pdk}"],
            capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn(f"sha256 {digest}, pinned {sha(NETLIST)}", run.stderr)
        inputs = verification / "sim_build/soc_gate_gf180/inputs.json"
        self.assertFalse(inputs.exists())

    def test_a_copy_passes_with_its_own_digest_and_keeps_the_other_pins(self):
        copy = write(self.root / "copy.v", NETLIST + b"// one cell changed\n")
        digest = sha(copy.read_bytes())
        r = self.check("--netlist", str(copy))
        self.assertEqual(r.returncode, 1)
        self.assertIn("pinned " + sha(NETLIST), r.stderr)
        r = self.check("--netlist", str(copy), "--netlist-sha256", digest)
        self.assertEqual(r.returncode, 0, r.stderr)
        facts = json.loads(self.json.read_text())
        self.assertEqual(facts["netlist"], {"path": str(copy), "sha256": digest, "pinned_sha256": digest})
        self.assertEqual(facts["cell_models"]["open_pdks_revision"], REVISION)
        self.assertEqual(facts["macro_model"]["sha256"], sha(MODEL))


sys.path.insert(0, str(TOOLS))
import check_gate_negative as negative  # noqa: E402

COMMITTED = (REPO / "synth" / "soc_top_synth.v").read_text()
INSTANCE = negative.ICG_INSTANCE.findall(negative.GATE_MODULE.findall(COMMITTED)[0])[0]


class PlantedFault(unittest.TestCase):
    def test_the_committed_netlist_holds_the_one_cell_to_change(self):
        modules = negative.GATE_MODULE.findall(COMMITTED)
        self.assertEqual(len(modules), 1)
        self.assertEqual(len(negative.ICG_INSTANCE.findall(modules[0])), 1)
        self.assertEqual(negative.ICG_INSTANCE.findall(COMMITTED), [INSTANCE])
        self.assertIn(negative.E_PIN, INSTANCE)

    def test_one_line_of_the_copy_differs_the_icgtp_2_pin(self):
        faulted = negative.plant(COMMITTED)
        self.assertIsNot(faulted, COMMITTED)
        before, after = COMMITTED.splitlines(), faulted.splitlines()
        self.assertEqual(len(before), len(after))
        changed = [(n, a, b) for n, (a, b) in enumerate(zip(before, after, strict=True), 1) if a != b]
        self.assertEqual(changed, [(COMMITTED[:COMMITTED.index(INSTANCE)].count("\n") + 3,
                                    "    .E(en_i),", "    .E(scan_cg_en_i),")])
        self.assertEqual(faulted.count("gf180mcu_fd_sc_mcu7t5v0__icgtp_2"), 1)
        with self.assertRaisesRegex(ValueError, "does not read"):  # nothing left to change
            negative.plant(faulted)

    def test_a_text_without_the_cell_is_refused(self):
        for text, message in (("module soc_top; endmodule\n", "found 0"),
                              (COMMITTED.replace("    .E(en_i),", "    .E(other),"), "does not read"),
                              (COMMITTED + COMMITTED, "found 2")):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    negative.plant(text)

    def test_the_committed_netlist_is_the_pinned_one(self):
        self.assertEqual(negative.pinned_digest(), sha(COMMITTED.encode()))


def results(cases):
    """A cocotb results.xml with one testcase per (name, failure or None)."""
    body = ""
    for name, failure in cases.items():
        body += f'    <testcase name="{name}" classname="test_boot_gate">'
        if failure is not None:
            error_type, message = failure
            body += (f'<failure error_type="{error_type}" error_msg="{message}">'
                     f"Traceback\nAssertionError: {message}\n</failure>")
        body += "</testcase>\n"
    return f'<testsuites name="results"><testsuite name="all">\n{body}</testsuite></testsuites>\n'


class NegativeControl(unittest.TestCase):
    def check(self, cases):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.xml"
            path.write_text(results(cases))
            return negative.check_failure(path)

    def test_every_test_failing_at_its_named_assertion_passes(self):
        self.assertEqual(self.check({n: ("AssertionError", m) for n, m in negative.EXPECTED.items()}),
                         negative.EXPECTED)

    def test_another_assertion_message_does_not_pass(self):
        cases = {n: ("AssertionError", m) for n, m in negative.EXPECTED.items()}
        name = "boot_result_block_matches_rtl_boot_test"
        cases[name] = ("AssertionError", "gate-boot: result: signature reads 0x0, expected 0x600dc0de")
        with self.assertRaisesRegex(ValueError, "failed with"):
            self.check(cases)

    def test_a_passing_test_does_not_pass(self):
        cases = {n: ("AssertionError", m) for n, m in negative.EXPECTED.items()}
        cases["reset_mid_run_preserves_boot_count"] = None
        with self.assertRaisesRegex(ValueError, "did not fail with one AssertionError"):
            self.check(cases)

    def test_another_kind_of_failure_does_not_pass(self):
        cases = {n: ("AssertionError", m) for n, m in negative.EXPECTED.items()}
        cases["reset_mid_run_preserves_boot_count"] = ("ValueError", "x")
        with self.assertRaisesRegex(ValueError, "did not fail with one AssertionError"):
            self.check(cases)

    def test_a_second_failure_in_a_test_does_not_pass(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.xml"
            body = "".join(
                f'    <testcase name="{n}" classname="test_boot_gate">'
                f'<failure error_type="AssertionError" error_msg="{m}">x</failure></testcase>\n'
                for n, m in negative.EXPECTED.items())
            doubled = body.replace("</testcase>", '<failure error_type="AssertionError" error_msg="y">y</failure></testcase>', 1)
            path.write_text(f'<testsuites name="results"><testsuite name="all">\n{doubled}</testsuite></testsuites>\n')
            with self.assertRaisesRegex(ValueError, "did not fail with one AssertionError"):
                negative.check_failure(path)

    def test_a_missing_or_unexpected_testcase_does_not_pass(self):
        cases = {n: ("AssertionError", m) for n, m in negative.EXPECTED.items()}
        for bad in ({"boot_result_block_matches_rtl_boot_test": cases["boot_result_block_matches_rtl_boot_test"]},
                    dict(cases, extra=("AssertionError", "gate-boot: x"))):
            with self.subTest(bad=sorted(bad)):
                with self.assertRaises(ValueError):
                    self.check(bad)

    def test_no_results_file_is_not_the_failure(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                negative.check_failure(Path(d) / "results.xml")
            (Path(d) / "results.xml").write_text("<testsuites></testsuites>\n")
            with self.assertRaises(ValueError):
                negative.check_failure(Path(d) / "results.xml")


if __name__ == "__main__":
    unittest.main()
