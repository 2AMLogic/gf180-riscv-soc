"""Exit-status tests for scripts/fetch-sram-model.sh against a local file:// upstream.

    python3 -I verification/tools/tests/test_fetch_sram_model.py
"""
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "fetch-sram-model.sh"

EDGE = "0123456789abcdef0123456789abcdef01234567"
OTHER = "89abcdef0123456789abcdef0123456789abcdef"
MODEL = "module sram_256x32; endmodule\n"


class FetchSramModel(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.upstream = self.root / "up" / EDGE / "views"
        self.upstream.mkdir(parents=True)
        (self.upstream / "sram_256x32.v").write_text(MODEL)
        self.out = self.root / "out"
        self.lock = self.root / "reuse.lock.json"
        self.lock.write_text(json.dumps({
            "edges": [{"name": "gf180-sram", "commit": EDGE}],
            "imports": [{"from": "2AMLogic/gf180-sram", "commit": EDGE, "mode": "fetched",
                         "files": [{"upstream": "views/sram_256x32.v",
                                    "sha256": hashlib.sha256(MODEL.encode()).hexdigest()}]}],
        }))

    def rewrite(self, **change):
        data = json.loads(self.lock.read_text())
        data["edges"][0]["commit"] = change.get("edge", EDGE)
        data["imports"][0]["commit"] = change.get("imp", EDGE)
        if change.get("no_imp"):
            data["imports"] = []
        self.lock.write_text(json.dumps(data))

    def run_script(self, *args):
        env = {"PATH": "/usr/bin:/bin", "SRAM_MODEL_LOCK": str(self.lock),
               "SRAM_MODEL_OUT": str(self.out), "SRAM_MODEL_BASE_URL": f"file://{self.root}/up"}
        return subprocess.run([str(SCRIPT), *args], capture_output=True, text=True, env=env, check=False)

    def test_clean_fetch_exits_zero_with_the_model_in_place(self):
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.out / "sram_256x32.v").read_text(), MODEL)

    def test_sha256_mismatch_exits_non_zero_without_a_partial_tree(self):
        (self.upstream / "sram_256x32.v").write_text(MODEL + "// drift\n")
        r = self.run_script()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("sha256", r.stderr)
        self.assertFalse(self.out.exists())

    def test_missing_file_exits_non_zero_without_a_partial_tree(self):
        (self.upstream / "sram_256x32.v").unlink()
        r = self.run_script()
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(self.out.exists())

    def test_import_commit_must_equal_the_edge_commit(self):
        self.rewrite(imp=OTHER)
        r = self.run_script()
        self.assertNotEqual(r.returncode, 0)
        for token in (EDGE, OTHER):
            self.assertIn(token, r.stderr)
        self.assertFalse(self.out.exists())

    def test_missing_import_is_refused(self):
        self.rewrite(no_imp=True)
        self.assertNotEqual(self.run_script().returncode, 0)

    def test_check_passes_on_the_fetched_model_without_network(self):
        self.assertEqual(self.run_script().returncode, 0)
        (self.upstream / "sram_256x32.v").unlink()
        r = self.run_script("--check")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ok", r.stdout)

    def test_check_fails_when_the_model_was_never_fetched(self):
        r = self.run_script("--check")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("scripts/fetch-sram-model.sh", r.stderr)

    def test_check_fails_on_a_model_that_no_longer_matches_the_lock(self):
        self.assertEqual(self.run_script().returncode, 0)
        (self.out / "sram_256x32.v").write_text(MODEL + "// drift\n")
        r = self.run_script("--check")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("scripts/fetch-sram-model.sh", r.stderr)

    def test_check_fails_when_the_import_commit_is_not_the_edge_commit(self):
        self.assertEqual(self.run_script().returncode, 0)
        self.rewrite(imp=OTHER)
        r = self.run_script("--check")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(EDGE, r.stderr)
        self.assertIn(OTHER, r.stderr)


if __name__ == "__main__":
    unittest.main()
