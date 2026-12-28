"""Tests for verification/GNUmakefile, the runner layer over the stamped Makefile.

    python3 -I verification/tools/tests/test_runner_layer.py
"""
import importlib.util
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

VERIFICATION = Path(__file__).resolve().parents[2]

STUB_MAKE = """#!/bin/sh
env | LC_ALL=C sort | grep -E '^(COMPILE_ARGS|FABRIC_ISRAM_1RW|FABRIC_SRAM_AW|SOC_GATE)=' | sed 's/^/ENV /' || true
echo "STUB-ARGS $*"
"""
STUB_MODEL_OK = '#!/bin/sh\necho "stub: model check args $*"\n'
STUB_MODEL_MISSING = '#!/bin/sh\necho "stub: model missing" >&2\nexit 1\n'

FABRIC_ARGS = "-Psoc_fabric.ISRAM_1RW=1 -Psoc_fabric.ISRAM_AW=10 -Psoc_fabric.DSRAM_AW=10"
SOC_ARGS = "-Psoc_top.ISRAM_1RW=1 -Psoc_top.ISRAM_AW=10 -Psoc_top.DSRAM_AW=10"
BEHAVIOURAL = "/verification/models/soc_sram_i_behavioural.sv"
SEAM_SUITE = ["xbar-1rw", "periph-decode", "soc-banner", "soc-echo", "soc-negative",
              "seam-fw", "seam-fw-negative"]
STANDALONE = {"periph-uart": "uart.sv", "periph-gpio": "gpio.sv",
              "periph-timer": "timer.sv", "xbar-rst": "rst_sync.sv"}


class LayerTree(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        (self.root / "verification").mkdir()
        for name in ("GNUmakefile", "Makefile"):
            shutil.copy2(VERIFICATION / name, self.root / "verification" / name)
        (self.root / "cve2").mkdir()
        (self.root / "cve2" / "cve2_top.v").write_text("")
        self.stub_make = self.executable("stub-make.sh", STUB_MAKE)

    def executable(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        path.chmod(0o755)
        return path

    def make(self, *args, dry=True, python_bin="true"):
        cmd = ["make", "--no-print-directory", "-n"] if dry else ["make", "--no-print-directory"]
        cmd += ["-C", str(self.root / "verification"), f"MAKE={self.stub_make}",
                f"PYTHON_BIN={python_bin}", "CVE2_BUILD_REL=cve2"]
        return subprocess.run(cmd + list(args), capture_output=True, text=True, check=False)

    def sub_make(self, out):
        match = re.search(r"^STUB-ARGS (.*)$", out, re.MULTILINE)
        self.assertIsNotNone(match, f"the cocotb sub-make was not reached:\n{out}")
        return match.group(1)

    def env(self, out, name):
        match = re.search(rf"^ENV {re.escape(name)}=(.*)$", out, re.MULTILINE)
        return match.group(1) if match else None


class SramModels(LayerTree):
    def sources(self, out):
        return re.search(r"VERILOG_SOURCES=(.*?) PLUSARGS=", self.sub_make(out), re.DOTALL).group(1)

    def test_default_model_is_the_origin_behavioural_wrapper(self):
        sources = self.sources(self.make("xbar-1rw").stdout)
        for f in ("obi_xbar", "boot_rom", "uart", "gpio", "timer", "soc_fabric"):
            self.assertRegex(sources, rf"rtl/common/{f}\.sv ")
        self.assertIn(BEHAVIOURAL, sources)
        for f in ("rtl/soc_sram_i.sv", "soc_sram_d.sv", "sram_256x32"):
            self.assertNotIn(f, sources)

    def test_seam_model_compiles_the_gf180_wrappers_and_macro_model(self):
        sources = self.sources(self.make("SRAM_MODEL=seam", "xbar-1rw").stdout)
        for f in ("rtl/common/soc_fabric.sv", "rtl/soc_sram_i.sv", "rtl/soc_sram_d.sv",
                  "build/sram-model/sram_256x32.v"):
            self.assertIn(f, sources)
        self.assertNotIn(BEHAVIOURAL, sources)

    def test_macro_model_path_can_be_overridden(self):
        args = self.sub_make(self.make("SRAM_MODEL=seam", "MACRO_MODEL=/elsewhere/model.v", "xbar-1rw").stdout)
        self.assertIn("/elsewhere/model.v", args)
        self.assertNotIn("build/sram-model", args)

    def test_seam_firmware_tests_skip_the_behavioural_dsram_peek(self):
        for target in ("soc-banner", "soc-echo"):
            with self.subTest(target=target):
                self.assertEqual(self.env(self.make("SRAM_MODEL=seam", target).stdout, "SOC_GATE"), "1")
                self.assertIsNone(self.env(self.make(target).stdout, "SOC_GATE"))

    def test_unknown_model_is_refused(self):
        r = self.make("SRAM_MODEL=sky130", "xbar-1rw")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("SRAM_MODEL", r.stderr)
        self.assertNotIn("STUB-ARGS", r.stdout)


class Gf180Configuration(LayerTree):
    def test_fabric_tops_get_the_gf180_parameters(self):
        for target in ("xbar-fabric", "xbar-1rw", "periph-decode"):
            with self.subTest(target=target):
                out = self.make(target).stdout
                self.assertEqual(self.env(out, "COMPILE_ARGS"), FABRIC_ARGS)
                self.assertIn("TOPLEVEL=soc_fabric", self.sub_make(out))

    def test_soc_top_tops_get_the_gf180_parameters(self):
        for target in ("boot", "boot-1rw", "soc-banner", "soc-echo", "soc-gpio", "soc-timer"):
            with self.subTest(target=target):
                out = self.make(target).stdout
                self.assertEqual(self.env(out, "COMPILE_ARGS"), SOC_ARGS)
                args = self.sub_make(out)
                self.assertIn("TOPLEVEL=soc_top", args)
                for f in ("rtl/common/rst_sync.sv", "cve2/cve2_top.v", "rtl/common/soc_top.sv"):
                    self.assertIn(f, args)

    def test_standalone_peripherals_get_no_parameter_override(self):
        for target, source in STANDALONE.items():
            with self.subTest(target=target):
                out = self.make(target).stdout
                self.assertIsNone(self.env(out, "COMPILE_ARGS"))
                self.assertIn(f"rtl/common/{source}", self.sub_make(out))
                self.assertNotIn("soc_fabric.sv", self.sub_make(out))

    def test_fabric_builds_tell_test_xbar_which_build_it_is(self):
        out = self.make("xbar-fabric").stdout
        self.assertEqual(self.env(out, "FABRIC_ISRAM_1RW"), "1")
        self.assertEqual(self.env(out, "FABRIC_SRAM_AW"), "10")
        args = self.sub_make(self.make("xbar-1rw").stdout)
        for flag in ("FABRIC_ISRAM_1RW=1", "FABRIC_SRAM_AW=10"):
            self.assertIn(flag, args)

    def test_firmware_images_are_the_stamped_ones(self):
        for image in ("banner", "echo", "gpio", "timer"):
            with self.subTest(image=image):
                self.assertIn(f"firmware/soc/{image}.hex", self.sub_make(self.make(f"soc-{image}").stdout))
        self.assertIn("firmware/boot/boot_rom.hex", self.sub_make(self.make("boot").stdout))


class FreshCompile(LayerTree):
    def cocotb_leaves(self):
        db = subprocess.run(["make", "-p", "-n", "--no-print-directory", "-C",
                             str(self.root / "verification"), f"MAKE={self.stub_make}", "xbar"],
                            capture_output=True, text=True, check=False).stdout
        recipes, header = {}, None
        for line in db.splitlines():
            if line[:1] not in ("\t", " ", "#", "") and ":" in line:
                header = line
                recipes.setdefault(header, [])
            elif line[:1] == "\t" and header is not None:
                recipes[header].append(line)
        leaves = {}
        for header, lines in recipes.items():
            if "cocotb.mk" in " ".join(lines):
                target, prereqs = header.split(":", 1)
                leaves[target] = prereqs.split()
        return leaves

    def test_every_cocotb_leaf_recompiles(self):
        leaves = self.cocotb_leaves()
        self.assertGreaterEqual(len(leaves), 13, sorted(leaves))
        for target, prereqs in leaves.items():
            with self.subTest(target=target):
                if target in ("soc-gate-gf180", "_soc-gate-gf180-faulted"):
                    args = self.sub_make(self.make(target).stdout)
                    self.assertIn("-B", shlex.split(args))
                else:
                    self.assertIn("fresh", prereqs)

    def test_stale_simulators_are_removed_before_the_sub_make(self):
        stale = self.root / "verification" / "sim_build" / "soc_banner" / "sim.vvp"
        stale.parent.mkdir(parents=True)
        stale.write_text("compiled from another SRAM model\n")
        out = self.make("soc-banner")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertLess(out.stdout.index("rm -f"), out.stdout.index("STUB-ARGS"))
        self.assertTrue(stale.exists())
        r = self.make("soc-banner", dry=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(stale.exists())


class SeamModel(LayerTree):
    def model_script(self, text):
        self.executable("scripts/fetch-sram-model.sh", text)

    def seam(self, *args, dry=True):
        return self.make(*(["SRAM_MODEL=seam"] + list(args)), dry=dry)

    def test_seam_suite_runs_the_benches_whose_dut_has_srams(self):
        self.assertEqual(self.sub_make(self.seam("seam").stdout).split()[-len(SEAM_SUITE) - 1:],
                         ["SRAM_MODEL=seam"] + SEAM_SUITE)

    def test_seam_stops_when_the_macro_model_is_missing(self):
        self.model_script(STUB_MODEL_MISSING)
        r = self.seam("xbar-1rw", dry=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("stub: model missing", r.stderr)
        self.assertNotIn("STUB-ARGS", r.stdout)

    def test_seam_proceeds_once_the_macro_model_checks(self):
        self.model_script(STUB_MODEL_OK)
        r = self.seam("xbar-1rw", dry=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("stub: model check args --check", r.stdout)
        self.assertIn("STUB-ARGS", r.stdout)

    def test_seam_refuses_benches_that_peek_the_behavioural_dsram(self):
        for target in ("boot", "boot-1rw", "soc-gpio", "soc-timer"):
            with self.subTest(target=target):
                r = self.seam(target, dry=False)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("behavioural D-SRAM", r.stderr)
                self.assertIn("SRAM_MODEL=behavioural", r.stderr)
                self.assertNotIn("STUB-ARGS", r.stdout)


class SeamFirmware(LayerTree):
    """seam-fw-*: each firmware over both SRAM models, result blocks compared."""

    HEX = {"boot": "firmware/boot/boot_rom.hex", "gpio": "firmware/soc/gpio.hex",
           "timer": "firmware/soc/timer.hex", "bytes": "firmware/seam/bytes.hex"}

    def runs(self, out):
        return re.findall(r"^STUB-ARGS (.*)$", out, re.MULTILINE)

    def test_each_firmware_runs_on_both_models_and_compares_them(self):
        for name, image in self.HEX.items():
            with self.subTest(name=name):
                out = self.make(f"seam-fw-{name}").stdout
                behavioural, seam = self.runs(out)
                for run in (behavioural, seam):
                    self.assertIn(f"MODULE=test_seam_{name} ", run)
                    self.assertIn(f"PLUSARGS=+rom_hex={self.root}/{image} ", run)
                self.assertIn(BEHAVIOURAL, behavioural)
                self.assertNotIn("soc_sram_d.sv", behavioural)
                for f in ("rtl/soc_sram_i.sv", "rtl/soc_sram_d.sv", "build/sram-model/sram_256x32.v"):
                    self.assertIn(f, seam)
                self.assertNotIn(BEHAVIOURAL, seam)
                self.assertRegex(out, rf'(?m)^cmp ".*seam_fw_{name}_behavioural/result-block.txt" ')
                self.assertLess(out.index("rm -f"), out.index("STUB-ARGS"))

    def test_the_targets_get_the_gf180_parameters(self):
        out = self.make("seam-fw-bytes").stdout
        self.assertEqual(self.env(out, "COMPILE_ARGS"), SOC_ARGS)

    def test_stale_simulators_are_removed_before_the_run(self):
        stale = self.root / "verification" / "sim_build" / "seam_fw_boot_seam" / "sim.vvp"
        stale.parent.mkdir(parents=True)
        stale.write_text("compiled from other sources\n")
        self.executable("scripts/fetch-sram-model.sh", STUB_MODEL_OK)
        r = self.make("seam-fw-boot", "SEAM_FW_MODELS=seam", dry=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(stale.exists())

    def test_a_missing_macro_model_stops_before_the_bench(self):
        self.executable("scripts/fetch-sram-model.sh", STUB_MODEL_MISSING)
        r = self.make("seam-fw-boot", dry=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("stub: model missing", r.stderr)
        self.assertNotIn("STUB-ARGS", r.stdout)


class SeamNegative(unittest.TestCase):
    """tools/check_seam_negative.py accepts the named failure and nothing else."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location(
            "check_seam_negative", VERIFICATION / "tools/check_seam_negative.py")
        self.tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.tool)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def results(self, message, error_type="AssertionError", names=("byte_and_halfword_stores", "result_block")):
        suite = ET.Element("testsuite")
        cases = [ET.SubElement(suite, "testcase", name=name) for name in names]
        if message is not None:
            ET.SubElement(cases[0], "failure", error_type=error_type, error_msg=message)
        path = Path(self._tmp.name) / "results.xml"
        ET.ElementTree(suite).write(path)
        return path

    def test_the_fault_applies_to_the_committed_wrapper_once(self):
        clean = (VERIFICATION.parent / "rtl/soc_sram_d.sv").read_text()
        faulted = self.tool.plant(clean)
        self.assertNotEqual(faulted, clean)
        with self.assertRaises(ValueError):
            self.tool.plant(faulted)

    def test_only_the_named_assertion_passes_the_control(self):
        self.tool.check_failure(self.results(self.tool.EXPECTED))
        for args in ((None,), ("seam-fw: wait: timeout",), (self.tool.EXPECTED, "RuntimeError"),
                     (self.tool.EXPECTED, "AssertionError", ("byte_and_halfword_stores",))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.tool.check_failure(self.results(*args))


class SocNegative(LayerTree):
    banner = b"sky130-riscv-soc\n"
    mismatch = f"transcript {banner!r} != golden {b'r' + banner[1:]!r}"

    def setUp(self):
        super().setUp()
        runner = self.root / "verification/tools/check_soc_negative.py"
        runner.parent.mkdir(parents=True)
        shutil.copy2(VERIFICATION / "tools/check_soc_negative.py", runner)
        golden = self.root / "firmware/soc/banner.golden"
        golden.parent.mkdir(parents=True)
        golden.write_bytes(self.banner)
        self.build = self.root / "verification/sim_build"

    def result(self, message=mismatch, *, classname="test_banner", error_type="AssertionError"):
        suite = ET.Element("testsuite")
        case = ET.SubElement(suite, "testcase", name="banner_matches_golden", classname=classname)
        ET.SubElement(case, "failure", error_type=error_type, error_msg=message)
        return ET.tostring(suite, encoding="unicode")

    def child_result(self, result, *, status=2):
        self.stub_make = self.executable("stub-negative-make.sh", f"""#!/bin/sh
set -eu
if [ "$*" = "--no-print-directory xbar" ]; then
    echo "stub: forwarded xbar"
    exit 0
fi
test "$SOC_PERTURB" = 1
test "$2" = soc-banner
case "$3" in COCOTB_RESULTS_FILE=*) ;; *) exit 1 ;; esac
printf '%s\n' {shlex.quote(result)} > "${{3#COCOTB_RESULTS_FILE=}}"
exit {status}
""")

    def test_cold_start_refuses_missing_cocotb(self):
        r = self.make("MAKE=make", "PYTHON_BIN=false", "soc-negative", dry=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("cocotb not importable", r.stderr)
        self.assertTrue((self.build / "soc-negative.log").is_file())

    def test_missing_seam_model_cannot_reuse_a_stale_result(self):
        self.build.mkdir()
        results = self.build / "soc-negative.xml"
        results.write_text(self.result())
        self.executable("scripts/fetch-sram-model.sh", STUB_MODEL_MISSING)
        r = self.make("MAKE=make", "SRAM_MODEL=seam", "soc-negative", dry=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("stub: model missing", r.stderr)
        self.assertFalse(results.exists())

    def test_cold_start_requires_the_expected_mismatch_and_forwards_other_goals(self):
        self.child_result(self.result())
        r = self.make("xbar", "soc-negative", dry=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(r.stdout.index("stub: forwarded xbar"), r.stdout.index(self.mismatch))

    def test_refuses_wrong_failure_and_unexpected_pass(self):
        for result, status in (
            (self.result("timeout after 8680 cycles"), 2),
            (self.result(classname="test_echo"), 2),
            (self.result(error_type="RuntimeError"), 2),
            (self.result(self.mismatch.replace("b'sky", "b'xky")), 2),
            ("<incomplete", 2),
            (self.result(), 0),
            (self.result(), 124),
        ):
            with self.subTest(result=result, status=status):
                self.child_result(result, status=status)
                r = self.make("soc-negative", dry=False)
                self.assertNotEqual(r.returncode, 0)
                self.assertNotIn("perturbed transcript rejected, as required", r.stdout)



STUB_PYTHON_REFUSE = '#!/bin/sh\ncase "$*" in *check_gate_inputs.py*) echo "stub: inputs refused" >&2; exit 1;; esac\nexit 0\n'


class GateBoot(LayerTree):
    """soc-gate-gf180 and its negative control: the input check runs first, on
    the exact paths the compile reads, and a refusal stops before the bench."""

    CELLS = "/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/verilog"

    def sources(self, out):
        args = self.sub_make(out)
        return re.search(r"VERILOG_SOURCES=(.*?) COMPILE_ARGS=", args, re.DOTALL).group(1).split()

    def check_args(self, out):
        """The arguments of the input check, up to the sub-make."""
        head = out[:out.index("SOC_GATE=1 ")]
        match = re.search(r'check_gate_inputs\.py" \\\n((?:    .*\n)+)', head)
        self.assertIsNotNone(match, out)
        return " ".join(match.group(1).replace("\\\n", " ").split())

    def test_the_check_and_the_compile_read_the_same_pinned_files(self):
        out = self.make("PDK_ROOT=/pdk", "soc-gate-gf180").stdout
        netlist, macro = self.root / "synth" / "soc_top_synth.v", self.root / "build" / "sram-model" / "sram_256x32.v"
        self.assertEqual(self.sources(out), [f"{netlist}", f"/pdk{self.CELLS}/primitives.v",
                                             f"/pdk{self.CELLS}/gf180mcu_fd_sc_mcu7t5v0.v", f"{macro}"])
        check = self.check_args(out)
        self.assertIn(f'--netlist "{netlist}"', check)
        for cell in self.sources(out)[1:3]:  # the cell models, by the paths the compile reads
            self.assertIn(f'--cell-model "{cell}"', check)
        self.assertIn(f'--macro-model "{macro}"', check)
        self.assertIn(f'--json "{self.root}/verification/sim_build/soc_gate_gf180/inputs.json"', check)
        self.assertNotIn("--netlist-sha256", check)
        self.assertNotIn("--pdk-root", check)
        self.assertLess(out.index("check_gate_inputs.py"), out.index("STUB-ARGS"))

    def test_overridden_cell_models_are_the_ones_checked(self):
        files = ["/scratch/primitives.v", "/scratch/gf180mcu_fd_sc_mcu7t5v0.v"]
        out = self.make("PDK_ROOT=/pdk", "GATE_CELL_MODELS=" + " ".join(files), "soc-gate-gf180").stdout
        self.assertEqual(self.sources(out)[1:3], files)
        check = self.check_args(out)
        self.assertEqual(re.findall(r'--cell-model "([^"]*)"', check), files)

    def test_the_pdk_root_defaults_as_setup_env_reads_it(self):
        out = self.make("soc-gate-gf180").stdout
        cells = [f"{Path.home()}/.ciel{self.CELLS}/primitives.v",
                 f"{Path.home()}/.ciel{self.CELLS}/gf180mcu_fd_sc_mcu7t5v0.v"]
        self.assertEqual(self.sources(out)[1:3], cells)
        check = self.check_args(out)
        for cell in cells:
            self.assertIn(f'--cell-model "{cell}"', check)

    def test_the_bench_runs_the_netlist_functional_without_the_rtl_or_the_core(self):
        out = self.make("soc-gate-gf180").stdout
        self.assertEqual(self.env(out, "SOC_GATE"), "1")
        args = self.sub_make(out)
        for flag in ("TOPLEVEL=soc_top", "MODULE=test_boot_gate", "COMPILE_ARGS=-DFUNCTIONAL",
                     f"TESTDIR={self.root}/verification/tests/soc_gate_gf180",
                     f"SIM_BUILD={self.root}/verification/sim_build/soc_gate_gf180",
                     f"COCOTB_RESULTS_FILE={self.root}/verification/sim_build/soc_gate_gf180/results.xml"):
            self.assertIn(flag, args)
        for absent in ("cve2/cve2_top.v", "rtl/common", "-P", "PLUSARGS", "sram_256x32_blackbox"):
            self.assertNotIn(absent, args)

    def test_switching_older_sources_in_the_same_build_directory_recompiles(self):
        build = self.root / "external-build"
        build.mkdir()
        sources = [self.root / name for name in ("clean.v", "faulted.v")]
        for source in sources:
            source.write_text(source.name)
        # Model the Icarus dependency rule without needing the simulator.
        (self.root / "verification/cocotb.mk").write_text(
            "$(SIM_BUILD)/sim.vvp: $(firstword $(VERILOG_SOURCES))\n"
            "\tcp $< $@\n"
        )
        compiler = self.executable("icarus/iverilog", "#!/bin/sh\nexit 0\n")
        for target, source in zip(
            ("soc-gate-gf180", "_soc-gate-gf180-faulted"), sources, strict=True
        ):
            run = self.make(
                "MAKE=make", target, f"GATE_NETLIST={source}",
                f"GATE_SIM_BUILD={build}", f"ICARUS_BIN_DIR={compiler.parent}",
                dry=False,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual((build / "sim.vvp").read_text(), source.name)

    def test_missing_selected_iverilog_refuses_a_cached_image_before_simulation(self):
        runtime = self.executable("runtime-only/vvp", "#!/bin/sh\nexit 0\n")
        build = self.root / "cached-build"
        build.mkdir()
        (build / "sim.vvp").write_text("previously compiled image")
        for target in ("soc-gate-gf180", "_soc-gate-gf180-faulted"):
            with self.subTest(target=target):
                run = self.make(
                    target, f"ICARUS_BIN_DIR={runtime.parent}",
                    f"GATE_SIM_BUILD={build}", dry=False,
                )
                self.assertNotEqual(run.returncode, 0)
                self.assertIn(str(runtime.parent / "iverilog"), run.stderr)
                self.assertNotIn("STUB-ARGS", run.stdout)

    def test_gate_boot_rejects_test_selectors_before_simulation(self):
        for selector in ("COCOTB_TEST_FILTER", "COCOTB_TESTCASE", "TESTCASE"):
            with self.subTest(selector=selector):
                run = self.make("soc-gate-gf180", f"{selector}=rv32i", dry=False)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn(selector, run.stderr)
                self.assertNotIn("STUB-ARGS", run.stdout)

    def test_the_negative_control_runs_the_clean_target_then_the_fault_check(self):
        out = self.make("soc-gate-gf180-negative").stdout
        self.assertEqual(out.count("STUB-ARGS"), 1)  # the clean run, once
        self.assertEqual(out.count("check_gate_inputs.py"), 1)
        check = re.search(r'^SOC_GATE_NEGATIVE_MAKE="\S+" "\S+" -I "(\S+)/check_gate_negative.py"$', out, re.M)
        self.assertIsNotNone(check, out)
        self.assertEqual(check.group(1), f"{self.root}/verification/tools")
        self.assertLess(out.index("STUB-ARGS"), check.start())

    def test_a_refused_input_stops_before_the_bench(self):
        self.executable("refuse.sh", STUB_PYTHON_REFUSE)
        r = self.make("soc-gate-gf180", dry=False, python_bin=self.root / "refuse.sh")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("stub: inputs refused", r.stderr)
        self.assertNotIn("STUB-ARGS", r.stdout)


if __name__ == "__main__":
    unittest.main()
