"""Exit-status tests for scripts/fetch-arch-test.sh against a local fixture.

    python3 -I verification/tools/tests/test_fetch_arch_test.py

The entry point fetches riscv-arch-test as one tarball and verifies the whole
tree against the manifest reuse.lock.json names. The fixture is a tarball with
one top-level directory, as GitHub serves a commit, and a manifest that lists
its files and symlinks. No network: the lock, output directory and archive are
a fixture tree, served over file:// or by the loopback HTTP upstream of
loopback_http.py. TMPDIR points at nothing, so a fetcher that staged there would
fail.

The retry budget of the archive download is exercised against that upstream,
which answers 503 a set number of times before serving the tarball. The retry
delay is a whole second at least, so those tests set
FETCH_IMPORT_RETRY_DELAY=1 rather than wait out the backoff of 1, 2, 4, 8, 16
and 32 s that a real download gets.
"""
import hashlib
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "fetch-arch-test.sh"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import loopback_http  # noqa: E402

COMMIT = "00112233445566778899aabbccddeeff00112233"
OTHER = "89abcdef0123456789abcdef0123456789abcdef"
A = b"module a; endmodule\n"
B = b"module b; endmodule\n"
NOT_AS_LOCKED = "archive member type, path or link target differs from the lock"
RETRIES = 6  # curl --retry in scripts/fetch-import.sh


class FetchArchTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        # path -> file bytes, or ("symlink" | "hardlink", target) for a link member
        self.tree = {"rtl/a.sv": A, "rtl/b.sv": B, "link.ld": ("symlink", "rtl/b.sv")}
        self.commit = COMMIT
        self.manifest_commit = COMMIT
        self.extra = None  # an archive member the manifest does not list
        self.out = self.root / "out"

    def pack(self, listed=True, archive_url=None):
        """Write the fixture archive, and with it the lock and the manifest of
        the fixture tree as it was first packed; returns the archive's path.
        The lock names archive_url, or the archive's file:// URI."""
        archive = self.root / "act.tgz"
        with tarfile.open(archive, "w:gz") as tar:
            for name, content in self.tree.items():
                info = tarfile.TarInfo(f"riscv-arch-test-{COMMIT}/{name}")
                if isinstance(content, tuple):
                    kind, target = content
                    info.type = tarfile.SYMTYPE if kind == "symlink" else tarfile.LNKTYPE
                    info.linkname = target if kind == "symlink" else f"riscv-arch-test-{COMMIT}/{target}"
                    tar.addfile(info)
                else:
                    info.size = len(content)
                    tar.addfile(info, io.BytesIO(content))
            if self.extra:
                info = tarfile.TarInfo(f"riscv-arch-test-{COMMIT}/{self.extra[0]}")
                info.size = len(self.extra[1])
                tar.addfile(info, io.BytesIO(self.extra[1]))
        lock = {"imports": [{"from": "riscv-non-isa/riscv-arch-test", "commit": self.commit, "mode": "fetched",
                             "archive": archive_url or archive.as_uri(), "manifest": "act_manifest.json"}]}
        (self.root / "reuse.lock.json").write_text(json.dumps(lock))
        if listed:
            (self.root / "act_manifest.json").write_text(json.dumps({
                "from": "riscv-non-isa/riscv-arch-test", "commit": self.manifest_commit,
                "files": {n: hashlib.sha256(c).hexdigest() for n, c in self.tree.items() if isinstance(c, bytes)},
                "symlinks": {n: c[1] for n, c in self.tree.items() if isinstance(c, tuple)}}))
        return archive

    def run_script(self, **extra_env):
        env = {"PATH": "/usr/bin:/bin", "TMPDIR": str(self.root / "no-tmp"),
               "ARCHTEST_LOCK": str(self.root / "reuse.lock.json"), "ARCHTEST_OUT": str(self.out), **extra_env}
        r = subprocess.run([str(SCRIPT)], capture_output=True, text=True, env=env, check=False)
        staged = [p.name for p in self.root.glob(".fetch-import.*")]
        self.assertEqual(staged, [], "the fetcher left its staging directory behind")
        return r

    def assert_refused(self, r, message):
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn(message, r.stderr)
        self.assertFalse(self.out.exists())

    def test_clean_fetch_exits_zero_with_the_tree_in_place(self):
        self.pack()
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.out / "rtl/a.sv").read_bytes(), A)
        self.assertEqual((self.out / "link.ld").is_symlink(), True)
        self.assertEqual((self.out / "link.ld").readlink(), Path("rtl/b.sv"))
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["link.ld", "rtl"])
        self.assertIn(f"ok    fetched 2 riscv-arch-test files @ {COMMIT} into {self.out}", r.stdout)

    def test_a_refetch_replaces_the_old_tree(self):
        self.pack()
        self.assertEqual(self.run_script().returncode, 0)
        (self.out / "stale.sv").write_text("// from an earlier fetch\n")
        self.assertEqual(self.run_script().returncode, 0)
        self.assertFalse((self.out / "stale.sv").exists())

    def test_sha256_mismatch_exits_one_naming_the_file(self):
        self.pack()
        manifest = json.loads((self.root / "act_manifest.json").read_text())
        manifest["files"]["rtl/b.sv"] = hashlib.sha256(b"another content\n").hexdigest()
        (self.root / "act_manifest.json").write_text(json.dumps(manifest))
        self.assert_refused(self.run_script(), "FAIL  rtl/b.sv: sha256")

    def test_a_file_missing_from_the_archive_exits_one(self):
        self.pack()
        del self.tree["rtl/b.sv"]
        self.pack(listed=False)  # the manifest still lists it
        self.assert_refused(self.run_script(), "FAIL  rtl/b.sv: not in the fetched tree")

    def test_a_file_absent_from_the_manifest_exits_one(self):
        self.extra = ("rtl/c.sv", b"module c; endmodule\n")
        self.pack()
        self.assert_refused(self.run_script(), f"FAIL  rtl/c.sv: {NOT_AS_LOCKED}")

    def test_a_symlink_to_another_target_exits_one(self):
        self.pack()
        self.tree["link.ld"] = ("symlink", "rtl/a.sv")
        self.pack(listed=False)
        self.assert_refused(self.run_script(), f"FAIL  link.ld: {NOT_AS_LOCKED}")

    def test_a_regular_file_where_the_lock_lists_a_symlink_is_refused(self):
        self.pack()
        self.tree["link.ld"] = b"module link; endmodule\n"
        self.pack(listed=False)
        self.assert_refused(self.run_script(), f"FAIL  link.ld: {NOT_AS_LOCKED}")

    def test_an_archive_member_that_escapes_its_root_is_refused(self):
        self.extra = ("../escape.sv", b"module escape; endmodule\n")
        self.pack()
        self.assert_refused(self.run_script(), "FAIL  unexpected archive path: ")
        self.assertFalse((self.root / "escape.sv").exists())

    def test_a_hard_link_in_place_of_a_locked_file_is_refused(self):
        self.tree["rtl/copy.sv"] = B  # locked as a regular file, with b.sv's bytes
        self.pack()
        self.tree["rtl/copy.sv"] = ("hardlink", "rtl/b.sv")
        self.pack(listed=False)
        self.assert_refused(self.run_script(), f"FAIL  rtl/copy.sv: {NOT_AS_LOCKED}")

    def test_a_symlink_in_place_of_a_locked_file_is_refused(self):
        self.pack()
        self.tree["rtl/b.sv"] = ("symlink", "rtl/a.sv")
        self.pack(listed=False)
        self.assert_refused(self.run_script(), f"FAIL  rtl/b.sv: {NOT_AS_LOCKED}")

    def test_a_manifest_for_another_commit_exits_one_and_names_it(self):
        self.pack()
        self.manifest_commit = OTHER
        self.pack()
        r = self.run_script()
        self.assert_refused(r, f"describes riscv-non-isa/riscv-arch-test@{OTHER}")
        self.assertIn(f"the lock pins riscv-non-isa/riscv-arch-test@{COMMIT}", r.stderr)

    def test_a_lock_without_the_import_is_refused(self):
        self.pack()
        (self.root / "reuse.lock.json").write_text(json.dumps({"imports": []}))
        self.assert_refused(self.run_script(), "StopIteration")

    def test_an_archive_that_is_not_a_tarball_exits_one(self):
        self.pack()
        (self.root / "act.tgz").write_text("not a tarball\n")
        self.assert_refused(self.run_script(), "tarfile.ReadError")

    def test_an_archive_that_cannot_be_downloaded_exits_one(self):
        archive = self.pack()
        archive.unlink()
        self.assert_refused(self.run_script(), "FAIL  archive download failed")

    def test_three_503s_then_the_archive_publishes_the_tree_in_one_invocation(self):
        archive = self.pack()
        upstream = loopback_http.Upstream({"/act.tgz": archive.read_bytes()}, outages=3)
        self.addCleanup(upstream.close)
        self.pack(archive_url=upstream.url + "/act.tgz")
        r = self.run_script(FETCH_IMPORT_RETRY_DELAY="1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.out / "rtl/a.sv").read_bytes(), A)
        self.assertEqual((self.out / "link.ld").readlink(), Path("rtl/b.sv"))
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["link.ld", "rtl"])
        self.assertIn(f"ok    fetched 2 riscv-arch-test files @ {COMMIT} into {self.out}", r.stdout)
        self.assertEqual(upstream.hits, ["/act.tgz"] * 4)

    def test_persistent_503s_exhaust_the_retry_budget_and_leave_the_old_tree(self):
        self.pack()
        self.out.mkdir()
        (self.out / "stale.sv").write_text("// from an earlier fetch\n")
        upstream = loopback_http.Upstream({}, outages=None)
        self.addCleanup(upstream.close)
        self.pack(archive_url=upstream.url + "/act.tgz")
        r = self.run_script(FETCH_IMPORT_RETRY_DELAY="1")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn(f"FAIL  archive download failed ({upstream.url}/act.tgz)", r.stderr)
        self.assertEqual(r.stderr.count("curl: (22) The requested URL returned error: 503"), RETRIES + 1)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["stale.sv"])
        self.assertEqual((self.out / "stale.sv").read_text(), "// from an earlier fetch\n")
        self.assertEqual(upstream.hits, ["/act.tgz"] * (RETRIES + 1))


if __name__ == "__main__":
    unittest.main()
