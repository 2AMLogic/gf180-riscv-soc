"""Test for archtest_manifest.py: the checks between an ACT4 build and the bench.

    python3 -I verification/tools/tests/test_archtest_manifest.py

The tool turns an ACT4 selection and its ELFs into the manifest
verification/tests/archtest/test_archtest.py loads. Its inputs are faked here
(a one-segment ELF written byte by byte, shell scripts standing in for the
toolchain's objcopy and nm), so the test needs no toolchain: what is checked is
that a consistent build becomes a manifest and a selection listing, and that
every inconsistency the tool promises to refuse fails with a message naming
the cause.
"""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "archtest_manifest.py"

COMMIT = "00112233445566778899aabbccddeeff00112233"
PATCH_PIN = "9929db1c3a84f90f808f39f21678d9cd98776147"
SM_PATH = "generators/testgen/src/testgen/priv/extensions/Sm.py"
OLD_GUARD = "#ifdef RVMODEL_MTIME_ADDRESS"
NEW_GUARD = "#if defined(RVMODEL_MTIME_ADDRESS) && (defined(ZICNTR_SUPPORTED) || defined(UDB_TIME_CSR_IMPLEMENTED))"
# Sm.py:1477-1483 from the pinned import, including the hunk's context.
SM_EXCERPT = '''    )
    lines.extend(
        [
            "#ifdef RVMODEL_MTIME_ADDRESS",
            f"LI(x{r1}, 42)        # value to write to mtime",
            f"LA(x{r2}, RVMODEL_MTIME_ADDRESS)        # load address of mtime",
            f"SREG x{r1}, 0(x{r2})        # write mtime = 42 using memory-mapped I/O",
'''
RAM_ORIGIN = 0x10000000
RAM_LENGTH = 0x80000
TEST_BASE = 0x10004000
WORDS = (0x12345678, 0x9ABCDEF0)
FILE_OFFSET = 0x1000


def elf(entry=TEST_BASE, address=TEST_BASE, machine=243):
    """A little-endian ELF32 RISC-V executable with one PT_LOAD of two words."""
    ident = b"\x7fELF" + bytes([1, 1, 1, 0]) + bytes(8)
    header = ident + struct.pack("<2H5I6H", 2, machine, 1, entry, 52, 0, 0, 52, 32, 1, 40, 0, 0)
    segment = struct.pack("<8I", 1, FILE_OFFSET, address, address, 8, 8, 5, 0x1000)
    data = bytearray(header + segment)
    data += bytes(FILE_OFFSET - len(data))
    data += struct.pack("<2I", *WORDS)
    return bytes(data)


class Fixture:
    """One build on disk: selection, ELF, request, linker script, lock, fake binutils."""

    def __init__(self, root, *, elf_bytes=None, aw=17, symbols=None, locked=True, deselected=None):
        self.root = Path(root)
        out = self.root / "build"
        work = out / "work" / "sky130-riscv-soc"
        (work / "elfs" / "rv32i" / "I").mkdir(parents=True, exist_ok=True)
        (work / "elfs" / "rv32i" / "I" / "I-add-00.elf").write_bytes(elf_bytes if elf_bytes is not None else elf())
        selection = {
            "config": "sky130-riscv-soc",
            "implemented_extensions": ["I"],
            "selected": ["rv32i/I/I-add-00.S"],
            "deselected": deselected if deselected is not None else [
                {"name": "rv32i/F/F-add-00.S", "reasons": ["extension: needs F, which the configuration does not implement"]},
                {"name": "rv32i/F/F-sub-00.S", "reasons": ["extension: needs F, which the configuration does not implement"]},
            ],
        }
        (out / "selection.json").write_text(json.dumps(selection))
        (out / "dut").mkdir(exist_ok=True)
        (out / "dut" / "link.ld").write_text(f"RAM_ORIGIN = {RAM_ORIGIN:#x};\nRAM_LENGTH = {RAM_LENGTH:#x};\nTEST_BASE = {TEST_BASE:#x};\n")
        (out / "request.json").write_text(json.dumps({"parameters": {"ISRAM_AW": aw}}))
        imports = [{"from": "riscv-non-isa/riscv-arch-test", "commit": COMMIT}] if locked else []
        (out / "lock.json").write_text(json.dumps({"schema": 1, "imports": imports}))
        (out / "bin").mkdir(exist_ok=True)
        (out / "bin" / "objcopy").write_text(f'#!/bin/sh\ndd if="$3" of="$4" bs=1 skip={FILE_OFFSET} count=8 2>/dev/null\n')
        symbols = symbols if symbols is not None else f"{TEST_BASE + 4:x} D begin_signature\n{TEST_BASE + 8:x} D end_signature\n"
        (out / "bin" / "nm").write_text(f"#!/bin/sh\nprintf '%s\\n' '{symbols}'\n")
        for tool in ("objcopy", "nm"):
            (out / "bin" / tool).chmod(0o755)
        self.out = out
        self.listing = out / "committed-selection.txt"

    def commit_listing(self, text):
        self.listing.write_text(text)

    def run(self):
        return subprocess.run(
            [sys.executable, "-I", str(MANIFEST), str(self.out / "selection.json"), str(self.out / "work"),
             str(self.out), str(self.out / "dut" / "link.ld"), str(self.out / "request.json"),
             str(self.out / "bin" / "objcopy"), str(self.out / "lock.json"), str(self.listing)],
            check=False, capture_output=True, text=True)

    def manifest(self):
        return json.loads((self.out / "manifest.json").read_text())


class ConsistentBuild(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fx = Fixture(self._tmp.name)

    def listing(self, **kwargs):
        """The listing the tool renders for this fixture, committed ahead of a run."""
        fx = Fixture(self._tmp.name, **kwargs)
        fx.listing.unlink(missing_ok=True)
        self.assertEqual(fx.run().returncode, 1)  # refused: nothing committed yet
        return (fx.out / "selection.txt").read_text()

    def test_build_matches_the_committed_listing_and_becomes_a_manifest(self):
        self.fx.commit_listing(self.listing())
        r = self.fx.run()
        self.assertEqual(r.returncode, 0, r.stderr)
        m = self.fx.manifest()
        self.assertEqual(m["ram"], {"base": RAM_ORIGIN, "words": RAM_LENGTH // 4, "aw": 17})
        self.assertEqual(m["halt"], {"word": 0, "pass_code": 123456789, "fail_code": 1})
        self.assertEqual(m["riscv_arch_test"], COMMIT)
        (test,) = m["tests"]
        self.assertEqual(test["name"], "rv32i/I/I-add-00.S")
        self.assertEqual((test["load_address"], test["entry"]), (TEST_BASE, TEST_BASE))
        self.assertEqual(test["signature"], [TEST_BASE + 4, TEST_BASE + 8])
        self.assertEqual(len(test["elf_sha256"]), 64)
        image = self.fx.out / test["image"]
        self.assertEqual(image.read_bytes(), struct.pack("<2I", *WORDS))  # the ELF's bytes, flattened
        self.assertEqual(test["image_sha256"], hashlib.sha256(image.read_bytes()).hexdigest())
        self.assertEqual(image.parent, self.fx.out / "images" / "rv32i" / "I")

    def build_fixture(self, pin, source=SM_EXCERPT):
        root = self.fx.root / "checkout"
        scripts = root / "scripts"
        tools = root / "verification" / "tools"
        dut = root / "verification" / "tests" / "archtest" / "dut"
        firmware = root / "firmware"
        for directory in (scripts, tools, dut, firmware):
            directory.mkdir(parents=True)
        for name in ("build-archtest.sh", "fetch-arch-test.sh", "fetch-import.sh"):
            shutil.copy(MANIFEST.parents[2] / "scripts" / name, scripts)
        patches = MANIFEST.parents[2] / "scripts" / "patches"
        shutil.copytree(patches, scripts / "patches")
        shutil.copy(MANIFEST, tools)
        shutil.copy(self.fx.out / "dut" / "link.ld", dut)
        shutil.copy(self.fx.out / "request.json", dut.parent / "fv_request.json")
        (dut / "archtest_rom.S").touch()
        (dut.parent / "selection.txt").write_text(self.listing().replace(COMMIT, pin))

        # The relative lock and file:// archive are independent of the checkout's default.
        gemfile = self.fx.root / "Gemfile"
        gemfile.write_text("# fixture source\n")
        archive = self.fx.root / "act.tgz"
        member = "framework/src/act/data/Gemfile"
        generator = self.fx.root / "Sm.py"
        generator.write_text(source)
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(generator, arcname=f"upstream/{SM_PATH}")
            tar.add(gemfile, arcname=f"upstream/{member}")
        lock = json.loads((self.fx.out / "lock.json").read_text())
        lock["imports"][0].update(commit=pin, archive=archive.as_uri(), files=[
            {"upstream": SM_PATH, "sha256": hashlib.sha256(generator.read_bytes()).hexdigest()},
            {"upstream": member, "sha256": hashlib.sha256(gemfile.read_bytes()).hexdigest()},
        ])
        (self.fx.root / "selected.lock").write_text(json.dumps(lock))
        shutil.copy(MANIFEST.parents[2] / "reuse.lock.json", root)

        def stub(path, body):
            path.write_text("#!/bin/sh\nset -eu\n" + body + "\n")
            path.chmod(0o755)

        # Stand in for the external toolchain. Bundler and every uv invocation
        # must see the staged files. A marker models uv writing into its cwd.
        for path in (scripts / "setup-env.sh", scripts / "fetch-cve2.sh",
                     scripts / "convert-cve2.sh", firmware / "build-image.sh"):
            stub(path, "exit 0")
        bin_dir = self.fx.out / "bin"
        stub(bin_dir / "bundle", 'cmp "$BUNDLE_GEMFILE" "$FIXTURE/Gemfile"')
        expected = source.replace(OLD_GUARD, NEW_GUARD) if pin == PATCH_PIN else source
        (self.fx.root / "expected.py").write_text(expected)
        stub(bin_dir / "uv", f'''touch "$FIXTURE/uv-called"
cmp "{member}" "$FIXTURE/Gemfile"
cmp "{SM_PATH}" "$FIXTURE/expected.py"
if [ "$1" = sync ]; then
    test ! -e uv-marker
    touch uv-marker
fi
case "${{4:-}}" in
    act) mkdir -p "$7" && cp -R "$FIXTURE/build/work/." "$7/" ;;
    python) cat "$FIXTURE/build/selection.json" ;;
esac''')
        for name in ("objcopy", "nm"):
            (bin_dir / f"riscv64-unknown-elf-{name}").symlink_to(name)

        # Run outside the checkout with relative overrides, like make -C.
        def run(archtest_out="alternate source", **overrides):
            return subprocess.run(
                [scripts / "build-archtest.sh"], cwd=self.fx.root, check=False, capture_output=True, text=True,
                env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "FIXTURE": str(self.fx.root),
                     "ARCHTEST_OUT": archtest_out, "ARCHTEST_LOCK": "selected.lock", **overrides},
            )

        return run, root / "build" / "archtest"

    def check_build_copy(self, pin):
        run, build = self.build_fixture(pin)
        for attempt in ("cold", "repeat"):
            with self.subTest(build=attempt):
                result = run()
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                fetched = self.fx.root / "alternate source"
                self.assertEqual((fetched / SM_PATH).read_bytes(), (self.fx.root / "Sm.py").read_bytes())
                self.assertFalse((fetched / "uv-marker").exists())
                self.assertFalse((build / "upstream").exists())
                manifest = json.loads((build / "manifest.json").read_text())
                self.assertEqual(manifest["riscv_arch_test"], pin)
                self.assertEqual([t["name"] for t in manifest["tests"]], ["rv32i/I/I-add-00.S"])

    def test_builder_patches_only_the_copy_at_the_authorized_pin(self):
        self.check_build_copy(PATCH_PIN)

    def test_builder_uses_alternate_lock_and_leaves_other_pins_unpatched(self):
        self.check_build_copy(COMMIT)

    def test_patch_mismatch_stops_before_generation(self):
        run, build = self.build_fixture(PATCH_PIN, SM_EXCERPT.replace(OLD_GUARD, "#if 1"))
        result = run()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Sm.py", result.stdout + result.stderr)
        self.assertFalse((self.fx.root / "uv-called").exists())
        self.assertFalse((build / "manifest.json").exists())

    def test_overlapping_archtest_out_is_refused_and_leaves_destination_intact(self):
        run, build = self.build_fixture(PATCH_PIN)

        # A disjoint caller-relative sibling inside build/archtest/ keeps only the verified import.
        result = run("checkout/build/archtest/other")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(sorted(p.name for p in (build / "other").iterdir()), ["framework", "generators"])
        self.assertEqual((build / "other" / SM_PATH).read_bytes(), (self.fx.root / "Sm.py").read_bytes())
        (self.fx.root / "uv-called").unlink()

        (build / "rom" / "keep.txt").write_text("existing rom content\n")
        (build / "manifest.json.tmp").write_text("pending manifest\n")
        (build.parent / "cve2" / "upstream").mkdir(parents=True)
        (build.parent / "cve2" / "upstream" / "keep.sv").write_text("// existing cve2\n")
        (self.fx.root / "link-to-rom").symlink_to("checkout/build/archtest/rom")
        (build / "rom" / "import").symlink_to("../other")
        # The CVE2 fetch also replaces its final symlink, so protect its parent.
        cve2_out = Path("cve2 cache/upstream")
        (self.fx.root / cve2_out.parent).mkdir()
        (self.fx.root / cve2_out).symlink_to(build.parent / "cve2" / "upstream")

        def snapshot(path):
            if path.is_symlink():
                return ("symlink", os.readlink(path), snapshot(path.resolve()))
            if path.is_file():
                return ("file", path.read_bytes())
            return (
                "dir",
                {
                    str(p.relative_to(path)): ("symlink", os.readlink(p)) if p.is_symlink() else p.read_bytes()
                    for p in sorted(path.rglob("*"))
                    if p.is_symlink() or p.is_file()
                },
            )

        manifest_before = (build / "manifest.json").read_bytes()
        for dest in (
            "checkout/build/archtest/source",
            "checkout/build/archtest/work",
            "checkout/build/archtest/work/sky130-riscv-soc",
            "checkout/build/archtest/rom",
            "checkout/build/archtest/images",
            "checkout/build/archtest/manifest.json",
            "checkout/build/archtest/manifest.json.tmp",
            "checkout/build/archtest/selection.json",
            "checkout/build/archtest/selection.txt",
            "checkout/build/archtest",
            "checkout",
            "checkout/build/cve2",
            "checkout/build/cve2/upstream",
            "link-to-rom",
            "checkout/build/archtest/rom/import",
            "link-to-rom/import",
            "cve2 cache",
        ):
            with self.subTest(archtest_out=dest):
                target = self.fx.root / dest
                before = snapshot(target)
                result = run(dest, CVE2_OUT=str(cve2_out))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ARCHTEST_OUT", result.stderr)
                self.assertEqual(snapshot(target), before)
                self.assertEqual((build / "manifest.json").read_bytes(), manifest_before)
                self.assertFalse((self.fx.root / "uv-called").exists())

    def test_listing_names_every_selected_and_deselected_test(self):
        text = self.listing()
        self.assertIn(f"riscv-arch-test commit: {COMMIT}\n", text)
        self.assertIn("Candidates: 3   selected: 1   deselected: 2\n", text)
        self.assertIn("\n## Selected\nrv32i/I/I-add-00.S\n", text)
        self.assertIn("\nrv32i/F/ (2 tests): extension: needs F, which the configuration does not implement\n", text)

    def test_listing_covers_a_directory_whose_tests_fail_differently(self):
        text = self.listing(deselected=[
            {"name": "rv32i/F/F-add-00.S", "reasons": ["extension: needs F, which the configuration does not implement"]},
            {"name": "rv32i/F/F-sub-00.S", "reasons": ["extension: needs F, which the configuration does not implement"]},
            {"name": "rv32i/F/F-sub-01.S", "reasons": ["parameter: MXLEN is 32 in the configuration, the test needs 64"]},
        ])
        self.assertIn("\nrv32i/F/ (2 tests, the rest of this directory): extension: needs F", text)
        self.assertIn("\nrv32i/F/F-sub-01.S: parameter: MXLEN is 32", text)

    def test_changed_selection_stops_the_build(self):
        listing = self.listing()
        self.fx.commit_listing(listing)
        self.assertEqual(self.fx.run().returncode, 0)
        self.assertTrue(self.fx.manifest()["tests"])
        self.fx.commit_listing(listing + "stale line\n")
        r = self.fx.run()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("does not list what riscv-arch-test", r.stderr)
        self.assertFalse((self.fx.out / "manifest.json").exists(), "a refused build left a manifest")

    def test_lock_without_the_import_is_refused(self):
        fx = Fixture(self._tmp.name, locked=False)
        r = fx.run()
        self.assertEqual(r.returncode, 1)
        self.assertIn("expected one riscv-non-isa/riscv-arch-test import, found 0", r.stderr)

    def check_refused(self, message, **kwargs):
        """A build refused for a reason other than its listing: the listing the
        fixture renders is committed first, so that check passes."""
        fx = Fixture(self._tmp.name, **kwargs)
        fx.listing.unlink(missing_ok=True)
        self.assertEqual(fx.run().returncode, 1)
        fx.commit_listing((fx.out / "selection.txt").read_text())
        r = fx.run()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(message, r.stderr)
        self.assertFalse((fx.out / "manifest.json").exists(), "a refused build left a manifest")

    def test_request_depth_must_match_the_linker_script(self):
        self.check_refused("parameters.ISRAM_AW is 16", aw=16)

    def test_entry_point_must_be_test_base(self):
        self.check_refused("entry point 0x10004004 is not TEST_BASE", elf_bytes=elf(entry=TEST_BASE + 4))

    def test_segment_outside_the_ram_is_refused(self):
        self.check_refused("outside the test RAM", elf_bytes=elf(address=RAM_ORIGIN - 0x1000))

    def test_non_riscv_elf_is_refused(self):
        self.check_refused("not a little-endian ELF32 RISC-V executable", elf_bytes=elf(machine=62))

    def test_signature_outside_the_image_is_refused(self):
        self.check_refused("signature", symbols=f"{TEST_BASE + 8:x} D begin_signature\n{TEST_BASE + 16:x} D end_signature\n")

    def test_elf_without_signature_symbols_is_refused(self):
        self.check_refused("no begin_signature/end_signature symbols", symbols="10004000 D rvtest_entry_point\n")

    def test_selected_test_without_an_elf_is_refused(self):
        fx = Fixture(self._tmp.name)
        fx.commit_listing(self.listing())
        self.assertEqual(fx.run().returncode, 0)
        (fx.out / "work" / "sky130-riscv-soc" / "elfs" / "rv32i" / "I" / "I-add-00.elf").unlink()
        r = fx.run()
        self.assertEqual(r.returncode, 1)
        self.assertIn("selected test was not built", r.stderr)
        self.assertFalse((fx.out / "manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
