"""Report tests for scripts/setup-env.sh --check and --check-act4, with every
tool a stub.

    python3 -I verification/tools/tests/test_setup_env_check.py

Both checks are local (not stamped) and the real ACT4 toolchain is not in CI,
so what is tested is their verdict logic: the pins they read, the lock
--check-act4 compares them with, the cocotb version it asks the selected klt
for, and the open_pdks revision --check reads from .github/open-pdks-revision.
Each pinned tool is a stub whose version comes from the environment; the
system programs the script itself needs are symlinked into the stub directory.
"""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "setup-env.sh"
PIN_FILE = REPO / ".github" / "open-pdks-revision"
OTHER_REV = "0" * 40

PINS = dict(re.findall(r'^(PIN_[A-Z0-9_]+)="([^"]*)"', SCRIPT.read_text(), re.MULTILINE))
KLT_PIN = (REPO / ".github" / "klt-version").read_text().strip()
GEMS = dict(zip(("udb", "udb-gen", "udb_helpers", "idlc"), PINS["PIN_ACT_UDB"].split()))

STUBS = {
    "sail_riscv_sim": '#!/bin/sh\necho "$FAKE_SAIL"\n',
    "riscv64-unknown-elf-gcc": '#!/bin/sh\necho "$FAKE_GCC"\n',
    "ruby": ('#!/bin/sh\ncase "$1" in\n'
             '  --version) echo "ruby $FAKE_RUBY (2026-09-23 revision 592f1ffdb3) +PRISM [x86_64-linux-gnu]" ;;\n'
             '  -e) printf "udb %s\\nudb-gen %s\\nudb_helpers %s\\nidlc %s\\n" "$FAKE_UDB" "$FAKE_UDB_GEN" "$FAKE_UDB_HELPERS" "$FAKE_IDLC" ;;\n'
             'esac\n'),
    "uv": '#!/bin/sh\necho "uv 0.13.9 (x86_64-unknown-linux-gnu)"\n',
    "iverilog": '#!/bin/sh\necho "Icarus Verilog version $FAKE_IVERILOG (stable) (v13_0)"\n',
    "sv2v": '#!/bin/sh\necho "sv2v $FAKE_SV2V"\n',
    "klt": ('#!/usr/bin/env python3\n'
            'import json, os, sys\n'
            'if sys.argv[1:] == ["--version"]:\n'
            '    print("klt " + os.environ["FAKE_KLT"])\n'
            'elif sys.argv[1] == "functional-verification":\n'
            '    print(json.dumps({"environment": {"cocotb_version": os.environ["FAKE_COCOTB"]}}))\n'
            'else:\n'
            '    sys.exit(2)\n'),
}
CHECK_STUBS = {
    "iverilog": STUBS["iverilog"],
    "sv2v": STUBS["sv2v"],
    "python3": '#!/bin/sh\necho "$FAKE_COCOTB"\n',  # --check asks python3 only for cocotb's version
}
SYSTEM = ("bash", "env", "dirname", "head", "tail", "tr", "cat", "python3", "jq", "patch")


def lines(r, status):
    return re.findall(rf"^{status} +(\S+)", r.stdout + r.stderr, re.MULTILINE)


def write_stubs(root, sources):
    """Write a stub tool per {name: text} into root/bin."""
    stubs = root / "bin"
    stubs.mkdir()
    for name, text in sources.items():
        path = stubs / name
        path.write_text(text)
        path.chmod(0o755)
    return stubs


def link_system(root, names):
    """Symlink the system programs the script itself needs into root/tools."""
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    for name in names:
        if not (tools / name).exists():
            found = subprocess.run(["sh", "-c", f"command -v {name}"], capture_output=True, text=True)
            if found.returncode != 0:
                raise RuntimeError(f"{name} is needed to test scripts/setup-env.sh")
            (tools / name).symlink_to(found.stdout.strip())
    return tools


class CheckAct4(unittest.TestCase):
    lines = staticmethod(lines)

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.bin = write_stubs(self.root, STUBS)
        self.versions = {
            "FAKE_SAIL": PINS["PIN_SAIL"], "FAKE_GCC": PINS["PIN_ACT_GCC"],
            "FAKE_RUBY": PINS["PIN_ACT_RUBY"], "FAKE_IVERILOG": PINS["PIN_IVERILOG"],
            "FAKE_SV2V": PINS["PIN_SV2V"],
            "FAKE_KLT": KLT_PIN, "FAKE_COCOTB": PINS["PIN_COCOTB"],
            "FAKE_UDB": GEMS["udb"], "FAKE_UDB_GEN": GEMS["udb-gen"],
            "FAKE_UDB_HELPERS": GEMS["udb_helpers"], "FAKE_IDLC": GEMS["idlc"],
        }

    def run_check(self, without=(), lock=None, sv2v=None, script=SCRIPT):
        """Run --check-act4 with the stubs first on PATH; `without` names tools left out."""
        tools = link_system(self.root, [name for name in SYSTEM if name not in without])
        for name in STUBS:
            if name in without:
                (self.bin / name).unlink(missing_ok=True)
        env = {"PATH": f"{self.bin}:{tools}", **self.versions}
        if lock:
            env["ARCHTEST_LOCK"] = str(lock)
        if sv2v is not None:
            env["SV2V"] = str(sv2v)
        return subprocess.run([str(script), "--check-act4"], capture_output=True, text=True, env=env, check=False)

    def test_the_pinned_toolchain_passes(self):
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.lines(r, "ok"), ["act4-lock", "sail", "act-gcc", "ruby", "udb", "uv",
                                               "klt", "cocotb", "jq", "patch", "iverilog", "sv2v"])
        self.assertEqual(self.lines(r, "FAIL"), [])
        self.assertIn("environment matches the ACT4 pins", r.stdout)

    def test_check_act4_needs_no_pdk_pin(self):
        # A tree without .github/open-pdks-revision still checks the ACT4 toolchain.
        tree = self.root / "tree"
        for name in ("scripts/setup-env.sh", ".github/klt-version", "verification/tools/klt_cocotb_version.py"):
            (tree / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / name, tree / name)
        r = self.run_check(script=tree / "scripts" / "setup-env.sh", lock=REPO / "reuse.lock.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.lines(r, "FAIL"), [])

    def test_cocotb_is_the_one_the_selected_klt_runs(self):
        r = self.run_check()
        self.assertIn(f"ok    cocotb     {PINS['PIN_COCOTB']} (the one klt runs)", r.stdout)

    def test_a_wrong_version_fails_its_own_line_only(self):
        pinned = dict(self.versions)
        for variable, line in (("FAKE_SAIL", "sail"), ("FAKE_GCC", "act-gcc"), ("FAKE_RUBY", "ruby"),
                               ("FAKE_UDB_GEN", "udb"), ("FAKE_IVERILOG", "iverilog"),
                               ("FAKE_COCOTB", "cocotb"), ("FAKE_SV2V", "sv2v")):
            with self.subTest(variable=variable):
                self.versions = {**pinned, variable: "0.0.0"}
                r = self.run_check()
                self.assertEqual(r.returncode, 1)
                self.assertEqual(self.lines(r, "FAIL"), [line])
                self.assertIn("environment does not match the ACT4 pins", r.stderr)

    def test_a_klt_that_is_not_the_release_is_refused_before_its_cocotb_is_asked(self):
        for version in (f"{KLT_PIN}.dev1", "0.0.1"):
            with self.subTest(klt=version):
                self.versions = {**self.versions, "FAKE_KLT": version}
                r = self.run_check()
                self.assertEqual(r.returncode, 1)
                self.assertEqual(self.lines(r, "FAIL"), ["klt"])
                self.assertNotIn("cocotb", "".join(self.lines(r, "ok")))

    def test_a_missing_tool_fails_naming_it(self):
        r = self.run_check(without=("sail_riscv_sim", "jq", "klt", "sv2v"))
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.lines(r, "FAIL"), ["sail", "klt", "jq", "sv2v"])
        self.assertIn("'sail_riscv_sim' not on PATH", r.stderr)
        self.assertIn("FAIL  jq         not on PATH", r.stderr)

    def test_preflight_checks_sv2v_override_instead_of_the_default(self):
        override = self.bin / "alternate converter"
        override.touch(mode=0o755)
        for version, code, expected in ((PINS["PIN_SV2V"], 0, "ok"), ("v0.0.12", 1, "FAIL")):
            with self.subTest(version=version):
                override.write_text(f'#!/bin/sh\necho "sv2v {version}"\n')
                self.versions["FAKE_SV2V"] = "v0.0.12" if code == 0 else PINS["PIN_SV2V"]
                r = self.run_check(sv2v=override)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                self.assertIn("sv2v", self.lines(r, expected))

    def test_a_klt_that_cannot_run_cocotb_fails_the_cocotb_line(self):
        # --version still answers; the functional-verification probe cannot run.
        (self.bin / "klt").write_text('#!/usr/bin/env python3\nimport os, sys\n'
                                     'if sys.argv[1:] == ["--version"]:\n'
                                     '    print("klt " + os.environ["FAKE_KLT"])\n'
                                     'else:\n'
                                     '    sys.exit(1)\n')
        r = self.run_check()
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.lines(r, "FAIL"), ["cocotb"])
        self.assertIn("could not read a cocotb version", r.stderr)

    def test_a_lock_that_disagrees_with_the_pins_fails(self):
        lock = json.loads((REPO / "reuse.lock.json").read_text())
        lock["act4_toolchain"]["ruby"]["gems"]["idlc"] = "0.0.0"
        path = self.root / "drifted.lock.json"
        path.write_text(json.dumps(lock))
        r = self.run_check(lock=path)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.lines(r, "FAIL"), ["act4-lock"])
        self.assertIn(f"{path} differs from the ACT4 pins", r.stderr)

    def test_without_any_tool_every_line_fails(self):
        r = self.run_check(without=tuple(STUBS) + ("jq", "patch"))
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.lines(r, "ok"), ["act4-lock"])
        self.assertEqual(len(self.lines(r, "FAIL")), 10)

    def test_without_a_mode_it_prints_the_usage(self):
        r = subprocess.run([str(SCRIPT)], capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("usage:", r.stderr)
        self.assertIn("--check-act4", r.stderr)


class CheckPdk(unittest.TestCase):
    """--check reads the open_pdks revision from .github/open-pdks-revision."""

    @classmethod
    def setUpClass(cls):
        cls.pin = PIN_FILE.read_text()
        cls.revision = cls.pin.strip()

    def run_check(self, pin, revision):
        """Run --check from a scratch tree whose pin file holds `pin` (None: no
        file) and whose deck's SOURCES names `revision` (None: no deck)."""
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        script = root / "scripts" / "setup-env.sh"
        script.parent.mkdir()
        shutil.copy(SCRIPT, script)
        (root / ".github").mkdir()
        shutil.copy(REPO / ".github" / "klt-version", root / ".github" / "klt-version")
        if pin is not None:
            (root / ".github" / "open-pdks-revision").write_text(pin)
        sources = root / "pdk" / "gf180mcuD" / "SOURCES"
        sources.parent.mkdir(parents=True)
        if revision is not None:
            sources.write_text(f"open_pdks {revision}\n")
        bin = write_stubs(root, CHECK_STUBS)
        tools = link_system(root, ("bash", "env", "dirname", "head", "tr", "awk"))
        env = {"PATH": f"{bin}:{tools}", "PDK_ROOT": str(root / "pdk"),
               "FAKE_IVERILOG": PINS["PIN_IVERILOG"], "FAKE_SV2V": PINS["PIN_SV2V"],
               "FAKE_COCOTB": PINS["PIN_COCOTB"]}
        return subprocess.run([str(script), "--check"], capture_output=True, text=True, env=env, check=False)

    def test_a_deck_at_the_pinned_revision_passes(self):
        r = self.run_check(self.pin, self.revision)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(lines(r, "ok"), ["pdk", "iverilog", "cocotb", "sv2v"])
        self.assertEqual(lines(r, "FAIL"), [])
        self.assertIn(f"ok    pdk        gf180mcuD open_pdks {self.revision}", r.stdout)
        self.assertIn("environment matches the pins", r.stdout)

    def test_the_revision_comes_from_the_pin_file(self):
        r = self.run_check(f" {OTHER_REV}\n\n", OTHER_REV)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"ok    pdk        gf180mcuD open_pdks {OTHER_REV}", r.stdout)

    def test_a_deck_at_another_revision_fails_the_pdk_line(self):
        r = self.run_check(self.pin, OTHER_REV)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(lines(r, "FAIL"), ["pdk"])
        self.assertIn(f"FAIL  pdk        open_pdks {OTHER_REV}, pinned {self.revision}", r.stderr)
        self.assertIn("environment does not match the pins", r.stderr)

    def test_a_missing_deck_names_the_pinned_revision(self):
        r = self.run_check(self.pin, None)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(lines(r, "FAIL"), ["pdk"])
        self.assertIn(f"fetch gf180mcuD at {self.revision} with ciel", r.stderr)

    def test_a_missing_or_empty_pin_fails_before_the_deck_is_read(self):
        for pin in (None, "", "\n", " \n"):
            with self.subTest(pin=pin):
                r = self.run_check(pin, self.revision)
                self.assertEqual(r.returncode, 1)
                self.assertNotIn("pdk", lines(r, "ok"))
                self.assertIn("FAIL  pdk        .github/open-pdks-revision is missing or empty", r.stderr)
                self.assertIn("environment does not match the pins", r.stderr)


if __name__ == "__main__":
    unittest.main()
