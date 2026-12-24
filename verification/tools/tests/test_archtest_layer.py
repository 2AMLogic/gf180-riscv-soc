"""Tests for the ACT4 targets of verification/GNUmakefile and their two local tools.

    python3 -I verification/tools/tests/test_archtest_layer.py

tools/archtest_request.py re-points the stamped request at this repo, and
tools/check_archtest_negative.py holds the negative control to ACT4's own
failure. Neither needs the ACT4 toolchain: the sources the request names are
empty files, the build script is a stub, and klt is a stub that answers with a
canned exit status and report.
"""
import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

VERIFICATION = Path(__file__).resolve().parents[2]
STAMPED_REQUEST = VERIFICATION / "tests" / "archtest" / "fv_request.json"
TEST = "rv32i/I/I-add-00"

RE_POINTED = [
    "soc_top_archtest.sv",
    "../../../rtl/common/obi_xbar.sv",
    "../../../rtl/common/boot_rom.sv",
    "../../../verification/models/soc_sram_i_behavioural.sv",
    "../../../rtl/common/uart.sv",
    "../../../rtl/common/gpio.sv",
    "../../../rtl/common/timer.sv",
    "../../../rtl/common/soc_fabric.sv",
    "../../../rtl/common/rst_sync.sv",
    "../../../build/cve2/cve2_top.v",
    "../../../rtl/common/soc_top.sv",
]
ACT4_FAILURE = (f"{TEST}.S: ACT4 self-check FAILED\nconsole:\n\nRVCP-SUMMARY: TEST FAILED\n"
                '\nRVCP: DEBUG INFORMATION FOLLOWS\nRVCP: Test Info: "test: 1; cg: I_add_cg; cp: cp_rs1; bin: b0"\n')
LATER_CASE = ACT4_FAILURE.replace('"test: 1;', '"test: 7;')
HUNG = f"{TEST}.S: no halt within 50000000 clocks (hung)\nconsole:\n"

FAKE_KLT = """#!/bin/sh
echo "$*" > "$FAKE_DIR/args"
pwd > "$FAKE_DIR/cwd"
cat > "$FAKE_DIR/stdin"
if [ "$1" = --version ]; then echo "klt 0.10.10"; exit 0; fi
echo "$ARCHTEST_PERTURB" > "$FAKE_DIR/perturb"
cat "$FAKE_REPORT"
exit "$FAKE_RC"
"""
STUB_BUILD = """#!/bin/sh
set -eu
echo "$KLT" > "$FAKE_DIR/build-klt"
echo "${SV2V:-}" > "$FAKE_DIR/build-sv2v"
if [ -n "${CVE2_BUILD:-}" ]; then
    mkdir -p "$CVE2_BUILD"
    echo converted > "$CVE2_BUILD/cve2_top.v"
fi
"""


def report(*failed):
    """A klt report of the bench: one skipped test, then one failed test per
    (name, message) argument; none means the one test passed."""
    tests = [{"name": "priv/Sm/Sm_mcsr_cntr-00", "status": "skipped"}]
    tests += [{"name": name, "status": "failed", "error_message": message} for name, message in failed] \
        or [{"name": TEST, "status": "passed"}]
    return json.dumps({"status": "fail" if failed else "pass", "tests": tests})


PASSING = report()
EXPECTED = report((TEST, ACT4_FAILURE))


class Tree(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.fake = self.root / "fake"
        self.fake.mkdir()
        verification = self.root / "verification"
        for name in ("GNUmakefile", "Makefile"):
            self.copy(VERIFICATION / name, verification / name)
        for name in ("archtest_request.py", "check_archtest_negative.py", "archtest_paths.py"):
            self.copy(VERIFICATION / "tools" / name, verification / "tools" / name)
        self.request = verification / "tests" / "archtest" / "fv_request.json"
        self.copy(STAMPED_REQUEST, self.request)
        self.touch(self.request.parent / "soc_top_archtest.sv")
        for source in RE_POINTED[1:]:
            self.touch((self.request.parent / source).resolve())
        self.klt = self.executable("bin/klt.sh", FAKE_KLT)
        self.executable("scripts/build-archtest.sh", STUB_BUILD)
        self.environment = {"PATH": "/usr/bin:/bin", "FAKE_DIR": str(self.fake)}

    def copy(self, source, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(source.read_bytes())

    def touch(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    def executable(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        path.chmod(0o755)
        return path

    def answer(self, code, text):
        """Environment that makes the stub klt exit with `code` after printing `text`."""
        canned = self.root / "canned.json"
        canned.write_text(text)
        return {**self.environment, "FAKE_RC": str(code), "FAKE_REPORT": str(canned)}

    def tool(self, script, *args, env):
        return subprocess.run(["python3", "-I", str(self.root / "verification" / "tools" / script), *map(str, args)],
                              capture_output=True, text=True, check=False, env=env)

    def make(self, *args, klt=None, dry=False, env=None):
        cmd = ["make", "--no-print-directory", "-C", str(self.root / "verification"), f"KLT={klt or self.klt}"]
        cmd += ["-n"] if dry else []
        return subprocess.run(cmd + list(args), capture_output=True, text=True, check=False,
                              env=env or self.answer(0, PASSING))

    def prefix(self, depth=3):
        """The negative control's output prefix, `depth` directories below the repository."""
        prefix = self.root / "verification" / "sim_build" / "archtest-negative"
        parts = list(prefix.parts)
        if depth < 3:
            parts = parts[:-(3 - depth)]
        return Path(*parts, *(["deeper"] * (depth - 3))) if depth > 3 else Path(*parts)


class RequestTool(Tree):
    def test_sources_are_re_pointed_and_nothing_else_changes(self):
        r = self.tool("archtest_request.py", self.request, env=self.environment)
        self.assertEqual(r.returncode, 0, r.stderr)
        request = json.loads(r.stdout)
        self.assertEqual(request["sources"], RE_POINTED)
        stamped = json.loads(self.request.read_text())
        for key, value in stamped.items():
            if key != "sources":
                self.assertEqual(request[key], value, key)
        self.assertEqual(json.loads(self.request.read_text()), stamped)  # the stamped file is not rewritten

    def test_the_testcase_filter_is_set_only_when_asked(self):
        self.assertNotIn("testcase", self.re_pointed()["testbench"])
        self.assertEqual(self.re_pointed("--testcase", TEST)["testbench"]["testcase"], TEST)

    def re_pointed(self, *args):
        r = self.tool("archtest_request.py", self.request, *args, env=self.environment)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_a_source_that_moved_nowhere_is_refused(self):
        (self.request.parent / "../../../rtl/common/uart.sv").resolve().unlink()
        r = self.tool("archtest_request.py", self.request, env=self.environment)
        self.assertEqual(r.returncode, 1)
        self.assertIn("../../../rtl/common/uart.sv", r.stderr)

    def test_a_usage_error_names_the_arguments(self):
        for args in ([], [self.request, "--testcase"], [self.request, "--testcase", ""]):
            with self.subTest(args=args):
                self.assertEqual(self.tool("archtest_request.py", *args, env=self.environment).returncode, 2)


class NegativeControl(Tree):
    def check(self, code=3, text=EXPECTED, *, testcase=TEST, depth=3):
        prefix = self.prefix(depth)
        prefix.parent.mkdir(parents=True, exist_ok=True)
        filtered = copy.deepcopy(json.loads(self.request.read_text()))
        if testcase:
            filtered["testbench"]["testcase"] = testcase
        Path(f"{prefix}.request.json").write_text(json.dumps(filtered))
        r = self.tool("check_archtest_negative.py", self.klt, self.request.parent, prefix,
                      env=self.answer(code, text))
        return r, prefix

    def test_the_act4_failure_of_the_perturbed_test_passes_the_control(self):
        r, prefix = self.check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, f"archtest-negative: corrupted reference result rejected: {TEST}.S: ACT4 self-check FAILED\n")
        self.assertEqual(json.loads(Path(f"{prefix}.json").read_text())["status"], "fail")
        self.assertEqual((self.fake / "args").read_text().split(),
                         ["functional-verification", "-", "-o", str(prefix), "--format", "json"])

    def test_klt_reads_the_request_from_the_bench_directory_with_the_perturbation(self):
        self.check()
        self.assertEqual(Path((self.fake / "cwd").read_text().strip()), self.request.parent)
        self.assertEqual(json.loads((self.fake / "stdin").read_text())["testbench"]["testcase"], TEST)
        self.assertEqual((self.fake / "perturb").read_text(), TEST + "\n")

    def test_an_unrelated_klt_error_fails_the_control(self):
        for code in (0, 1, 2):
            with self.subTest(exit=code):
                r, _ = self.check(code, "{}" if code == 0 else "")
                self.assertEqual(r.returncode, 1)
                self.assertIn(f"klt exited {code}, not 3", r.stderr)

    def test_a_failure_that_is_not_act4_s_own_fails_the_control(self):
        r, _ = self.check(text=report((TEST, HUNG)))
        self.assertEqual(r.returncode, 1)
        self.assertIn("not through ACT4's self-check", r.stderr)

    def test_a_self_check_failure_on_a_later_test_case_fails_the_control(self):
        # That is a DUT failing the test for its own reasons, not the corrupted first result.
        r, _ = self.check(text=report((TEST, LATER_CASE)))
        self.assertEqual(r.returncode, 1)
        self.assertIn("not on its first test case", r.stderr)
        self.assertIn('"test: 7;', r.stderr)

    def test_another_test_failing_fails_the_control(self):
        r, _ = self.check(text=report(("rv32i/I/I-addi-00", ACT4_FAILURE)))
        self.assertEqual(r.returncode, 1)
        self.assertIn("1 ran, failed: ['rv32i/I/I-addi-00']", r.stderr)

    def test_more_than_one_failure_fails_the_control(self):
        r, _ = self.check(text=report((TEST, ACT4_FAILURE), ("rv32i/I/I-addi-00", ACT4_FAILURE)))
        self.assertEqual(r.returncode, 1)
        self.assertIn("2 ran", r.stderr)

    def test_a_passing_test_fails_the_control(self):
        r, _ = self.check(text=report())
        self.assertEqual(r.returncode, 1)
        self.assertIn("expected rv32i/I/I-add-00 alone to run and fail", r.stderr)

    def test_a_report_that_is_not_json_fails_the_control(self):
        r, _ = self.check(text="")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no JSON report", r.stderr)

    def test_a_request_that_runs_more_than_the_one_test_is_refused(self):
        r, _ = self.check(testcase=None)
        self.assertEqual(r.returncode, 1)
        self.assertIn("selects None, not 'rv32i/I/I-add-00' alone", r.stderr)
        self.assertFalse((self.fake / "args").exists())

    def test_a_request_that_is_missing_or_not_json_is_refused(self):
        prefix = self.prefix()
        prefix.parent.mkdir(parents=True, exist_ok=True)
        for text in (None, "", "not json"):
            with self.subTest(request=text):
                Path(f"{prefix}.request.json").unlink(missing_ok=True)
                if text is not None:
                    Path(f"{prefix}.request.json").write_text(text)
                r = self.tool("check_archtest_negative.py", self.klt, self.request.parent, prefix,
                              env=self.environment)
                self.assertEqual(r.returncode, 1)
                self.assertIn("is not a readable JSON request", r.stderr)
                self.assertFalse((self.fake / "args").exists())

    def test_an_output_directory_at_another_depth_is_refused_before_klt_runs(self):
        for depth in (2, 4):
            with self.subTest(depth=depth):
                r, _ = self.check(depth=depth)
                self.assertEqual(r.returncode, 1)
                self.assertIn("not three directories below the repository root", r.stderr)
                self.assertFalse((self.fake / "args").exists())

    def test_an_earlier_report_does_not_stand_in_for_this_run(self):
        prefix = self.prefix()
        prefix.parent.mkdir(parents=True)
        Path(f"{prefix}.json").write_text(report((TEST, ACT4_FAILURE)))
        r, prefix = self.check(code=1, text="")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(Path(f"{prefix}.json").read_text(), "")

    def test_a_usage_error_names_the_arguments(self):
        r = self.tool("check_archtest_negative.py", self.klt, self.request.parent, env=self.environment)
        self.assertEqual(r.returncode, 2)


class MakeTargets(Tree):
    def fake_args(self):
        return (self.fake / "args").read_text().split()

    def test_archtest_runs_the_re_pointed_request_from_the_bench_directory(self):
        r = self.make("archtest")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.root / "verification" / "sim_build" / "archtest"
        self.assertEqual(self.fake_args(), ["functional-verification", "-", "-o", str(out), "--format", "text"])
        self.assertEqual(Path((self.fake / "cwd").read_text().strip()), self.request.parent)
        self.assertEqual(json.loads((self.fake / "stdin").read_text())["sources"], RE_POINTED)
        self.assertEqual(json.loads((out.parent / "archtest.request.json").read_text())["sources"], RE_POINTED)

    def test_a_test_failure_fails_the_target(self):
        self.assertEqual(self.make("archtest", env=self.answer(3, EXPECTED)).returncode, 2)
        self.assertEqual(self.make("archtest", env=self.answer(1, "")).returncode, 2)

    def test_full_suite_rejects_inherited_selection_before_build_or_report(self):
        for name in ("COCOTB_TEST_FILTER", "COCOTB_TESTCASE", "ARCHTEST_MANIFEST"):
            for output in ([], ["ARCHTEST_REPORT=report.json"]):
                with self.subTest(name=name, output=output):
                    env = {**self.answer(0, PASSING), name: "I-add-00"}
                    r = self.make("archtest", *output, env=env)
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn(name, r.stderr)
                    self.assertFalse((self.fake / "build-klt").exists())
                    self.assertFalse((self.root / "verification/report.json").exists())

    def test_archtest_requires_behavioural_sram_before_building(self):
        for goal in ("archtest-build", "archtest", "archtest-negative"):
            with self.subTest(goal=goal):
                r = self.make(goal, "SRAM_MODEL=seam")
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("SRAM_MODEL=behavioural", r.stderr)
                self.assertFalse((self.fake / "build-klt").exists())

    def test_both_runs_use_the_selected_rtl(self):
        alternate = self.root / "alternate"
        alternate.mkdir()
        for path in (self.root / "rtl/common").glob("*.sv"):
            self.touch(alternate / path.name)
        sources = [path.replace("../../../rtl/common/", "../../../alternate/") for path in RE_POINTED]
        for goal, code, result in (("archtest", 0, PASSING), ("archtest-negative", 3, EXPECTED)):
            with self.subTest(goal=goal):
                r = self.make(goal, "RTL=../alternate", env=self.answer(code, result))
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(json.loads((self.fake / "stdin").read_text())["sources"], sources)
                r = self.make(goal, "RTL=../empty", env=self.answer(code, result))
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("empty/obi_xbar.sv", r.stderr)

    def test_both_runs_use_the_converted_core_at_the_selected_destination(self):
        default = self.root / "build/cve2/cve2_top.v"
        alternate = self.root / "build/alternate core/cve2_top.v"
        for goal, code, result in (("archtest", 0, PASSING), ("archtest-negative", 3, EXPECTED)):
            for stale_default in (True, False):
                with self.subTest(goal=goal, stale_default=stale_default):
                    default.unlink(missing_ok=True)
                    alternate.unlink(missing_ok=True)
                    if stale_default:
                        default.write_text("stale\n")
                    r = self.make(goal, "CVE2_BUILD=../build/alternate core", env=self.answer(code, result))
                    self.assertEqual(r.returncode, 0, r.stderr)
                    sources = json.loads((self.fake / "stdin").read_text())["sources"]
                    core, = [self.request.parent / path for path in sources if path.endswith("/cve2_top.v")]
                    self.assertEqual(core.resolve(), alternate)
                    self.assertEqual(core.read_text(), "converted\n")
                    if stale_default:
                        self.assertEqual(default.read_text(), "stale\n")
                    else:
                        self.assertFalse(default.exists())

    def test_archtest_report_takes_klt_s_json_report(self):
        # A relative report path is seen from where make was invoked (verification/), not the run directory.
        r = self.make("archtest", "ARCHTEST_REPORT=report.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.fake_args()[-1], "json")
        target = self.root / "verification" / "report.json"
        self.assertEqual(json.loads(target.read_text())["status"], "pass")
        self.assertIn(f"report: {target}\n", r.stdout)
        self.assertEqual(sorted(p.name for p in self.request.parent.iterdir()),
                         ["fv_request.json", "soc_top_archtest.sv"])  # nothing landed in the run directory

    def test_the_build_script_gets_the_klt_as_an_absolute_path(self):
        klt = self.executable("verification/tools/klt.sh", FAKE_KLT)
        for value in (klt, "tools/klt.sh"):  # the relative one is seen from `make -C verification`
            with self.subTest(klt=value):
                r = self.make("archtest", klt=value)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual((self.fake / "build-klt").read_text().strip(), str(klt))

    def test_the_build_script_gets_a_relative_converter_as_an_absolute_path(self):
        converter = self.root / "verification/tools/alternate converter"
        r = self.make("archtest", "SV2V=tools/alternate converter")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.fake / "build-sv2v").read_text().strip(), str(converter))

    def test_archtest_negative_passes_only_on_the_act4_failure(self):
        r = self.make("archtest-negative", env=self.answer(3, EXPECTED))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("corrupted reference result rejected", r.stdout)
        for code, text in ((1, ""), (0, PASSING), (3, report((TEST, HUNG))), (3, report((TEST, LATER_CASE)))):
            with self.subTest(exit=code, text=text[:24]):
                r = self.make("archtest-negative", env=self.answer(code, text))
                self.assertEqual(r.returncode, 2)
                self.assertIn("archtest-negative:", r.stderr)

    def test_the_output_directory_must_keep_its_depth(self):
        for out in ("a", "a/b/c", "a/b/c/d", "/tmp/out/archtest", "../out"):
            for goal in ("archtest", "archtest-negative"):
                with self.subTest(ARCHTEST_SIM=out, goal=goal):
                    r = self.make(f"ARCHTEST_SIM={out}", "-n", goal)
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn("three directories below the repository root", r.stderr)
        for out in ("sim_build/x", "./sim_build/x", "sim_build/../sim_build/x", "a/b"):
            with self.subTest(ARCHTEST_SIM=out):
                r = self.make(f"ARCHTEST_SIM={out}", "archtest")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.fake_args()[3], str((self.root / "verification" / out).resolve()))

    def test_symlink_alias_of_the_sim_directory_uses_its_physical_depth(self):
        real = self.root / "verification/sim_build"
        real.mkdir()
        (self.root / "alias").symlink_to(real, target_is_directory=True)
        r = self.make("archtest", "ARCHTEST_SIM=../alias/x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.fake_args()[3], str(real / "x"))

    def test_escaping_destinations_are_refused_before_any_output(self):
        out = self.root / "verification/sim_build/archtest"
        out.parent.mkdir()
        with tempfile.TemporaryDirectory() as other:
            external = Path(other)
            marker = external / "keep"
            marker.write_text("original")
            for goal, path, args in (
                ("archtest", out, []),
                ("archtest-negative", Path(f"{out}-negative"), []),
                ("archtest", Path(f"{out}.request.json"), []),
                ("archtest-negative", Path(f"{out}-negative.log.txt"), []),
                ("archtest", out.parent / "report.json", ["ARCHTEST_REPORT=sim_build/report.json"]),
            ):
                with self.subTest(path=path):
                    path.symlink_to(external if path.suffix == "" else marker)
                    r = self.make(goal, *args)
                    self.assertNotEqual(r.returncode, 0)
                    self.assertFalse((self.fake / "build-klt").exists())
                    self.assertFalse(out.exists() and path != out)
                    self.assertTrue(path.is_symlink())
                    self.assertEqual(marker.read_text(), "original")
                    path.unlink()


if __name__ == "__main__":
    unittest.main()
