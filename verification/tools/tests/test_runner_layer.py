"""Tests for verification/GNUmakefile, the runner layer over the stamped Makefile.

    python3 -I verification/tools/tests/test_runner_layer.py
"""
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
SEAM_SUITE = ["xbar-1rw", "periph-decode", "soc-banner", "soc-echo", "soc-negative"]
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

    def make(self, *args, dry=True):
        cmd = ["make", "--no-print-directory", "-n"] if dry else ["make", "--no-print-directory"]
        cmd += ["-C", str(self.root / "verification"), f"MAKE={self.stub_make}",
                "PYTHON_BIN=true", "CVE2_BUILD_REL=cve2"]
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
        return {h: h.split(":", 1)[1].split() for h, lines in recipes.items()
                if "cocotb.mk" in " ".join(lines)}

    def test_every_cocotb_leaf_recompiles(self):
        leaves = self.cocotb_leaves()
        self.assertGreaterEqual(len(leaves), 13, sorted(leaves))
        for target, prereqs in leaves.items():
            with self.subTest(target=target):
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


if __name__ == "__main__":
    unittest.main()
