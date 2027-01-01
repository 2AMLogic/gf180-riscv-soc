"""Retrieval and grading of a store-held route with klt and a test store.

    STORED_ROUTE_KLT="<klt that grades a store-held layout>" \\
    STORED_ROUTE_PINNED_KLT="<klt at .github/klt-version>" \\
        python3 -I layout/tests/test-stored-route-klt.py

An isolated compatibility test (scripts/check.sh stored): it needs a klt with
the offline grading of a store-held layout (2AMLogic/klayout-tools#12465),
which no release up to 0.10.18 has, so it is not part of the harness and the
production pin stays where it is. Each variable is a command line.

The store is layout/tests/store_broker.py on 127.0.0.1, filled here with the
three large outputs of the tracked route by `klt artifact put`. The graded
tree is a git checkout of this repository without those outputs. Nothing
reaches the fleet store, so this shows how the tools behave, not that the
fleet store holds anything.
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parents[1]
sys.path.insert(0, str(TESTS))

import store_broker
import store_fixture
import stored_route
from stored_route import BLOCK, LVS_REPORT, MANIFEST, NETLIST, OUTPUTS, STREAM, VERIFICATION

REVISION = "fixture"
DIRECTORY = f"{stored_route.STORE}/{REVISION}"
MANIFEST_PATH = f"{DIRECTORY}/{MANIFEST}"
ATTESTATION = "manifests/item2.attest.json"


def command(variable):
    value = os.environ.get(variable)
    if not value:
        sys.exit(f"{variable} is not set: see the head of {Path(__file__).name}")
    return shlex.split(value)


class StoredRouteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.klt_command = command("STORED_ROUTE_KLT")
        cls.pinned_command = command("STORED_ROUTE_PINNED_KLT")
        missing = [name for name in OUTPUTS if not (REPO / name).is_file()]
        if missing:
            raise AssertionError(f"this test stores the tracked outputs, and the checkout lacks {missing}")
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.scratch = Path(scratch.name)
        cls.root = cls.scratch / "checkout"
        store_fixture.clean_checkout(REPO, cls.root)
        cls.store = store_broker.Store(cls.scratch / "store").start()
        cls.addClassCleanup(cls.store.shutdown)
        head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], check=True, capture_output=True,
                              text=True).stdout.strip()
        (cls.root / DIRECTORY).mkdir(parents=True)
        for name in OUTPUTS:
            cls.klt("artifact", "put", str(REPO / name), "--name", name,
                    "--media-type", store_fixture.MEDIA_TYPES[Path(name).suffix],
                    "--repo", stored_route.REPOSITORY, "--commit", head, "--manifest", MANIFEST_PATH, store=True)
        cls.entries = json.loads((cls.root / MANIFEST_PATH).read_text())["entries"]
        (cls.root / DIRECTORY / VERIFICATION).write_text(
            cls.klt("artifact", "verify", MANIFEST_PATH, "--format", "json", store=True).stdout)
        store_fixture.adopt(cls.root, REVISION, cls.entries, recorded=True)
        store_fixture.commit(cls.root, "adopt the stored route")

    @classmethod
    def klt(cls, *argv, store=False, ok=(0,), cwd=None, pinned=False):
        environment = {key: value for key, value in os.environ.items() if key != "KLT_ARTIFACT_BROKER"}
        if store:
            environment["KLT_ARTIFACT_BROKER"] = cls.store.url
        result = subprocess.run([*(cls.pinned_command if pinned else cls.klt_command), *argv], cwd=cwd or cls.root,
                                env=environment, text=True, capture_output=True)
        if ok is not None and result.returncode not in ok:
            raise AssertionError(f"klt {' '.join(argv)}: exit {result.returncode}\n{result.stdout}\n{result.stderr}")
        return result

    def grade(self, **arguments):
        """`klt signoff` of the block manifest, with no store to ask: {item: row}.
        The tier is incomplete either way, so the exit status is 3."""
        result = self.klt("signoff", "--manifest", BLOCK, "--format", "json", ok=(3,), **arguments)
        return {item["id"]: item for item in json.loads(result.stdout)["items"]}

    def verdicts(self, rows):
        return {item: (rows[item]["status"], rows[item]["reason"]) for item in (2, 4, 11)}

    def stored(self, name):
        return self.store.path_of(self.record[name]["uri"].removeprefix("artifact:"))

    @property
    def record(self):
        return {entry["name"]: entry for entry in self.entries}

    def test_1_the_tools_record_is_one_the_repository_accepts(self):
        self.assertEqual(stored_route.adoption_problems(self.root), [])
        for entry in self.entries:
            self.assertEqual((entry["sha256"], entry["size"]), stored_route.file_identity(REPO / entry["name"]))
            self.assertGreater(entry["size"], stored_route.LIMIT_BYTES)
        self.assertEqual(stored_route.tracked(self.root, OUTPUTS), set())
        report = json.loads((self.root / DIRECTORY / VERIFICATION).read_text())
        self.assertEqual((report["mode"], report["status"], report["entry_count"]), ("store", "ok", 3))
        result = subprocess.run([sys.executable, "-I", "layout/check_layout.py"], cwd=self.root, text=True,
                                capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("no layout was read", result.stdout)

    def test_2_item_2_is_graded_from_the_committed_verification_without_the_layout(self):
        rows = self.grade()
        self.assertEqual(self.verdicts(rows), {2: ("met", None), 4: ("unmet", "unreadable_evidence"),
                                               11: ("unmet", "unreadable_evidence")})
        citation = rows[2]["citation"]
        self.assertEqual(citation["content_hash_basis"], "artifact_verification")
        self.assertIs(citation["artifact_verification"]["layout_read"], False)
        self.assertEqual({key: citation["artifact_verification"][key] for key in stored_route.IDENTITY},
                         {key: self.record[STREAM][key] for key in stored_route.IDENTITY})
        self.assertIsNone(citation["input_verified"])
        self.assertIn("input_verified", citation["artifact_binding"])
        self.assertIsNone(citation["artifact_binding"]["input_verified"])

    def test_3_item_2_fails_without_the_attestation_with_another_pin_and_on_the_production_pin(self):
        attestation, block = self.root / ATTESTATION, self.root / BLOCK
        saved = attestation.read_bytes()
        attestation.unlink()
        try:
            self.assertNotEqual(self.grade()[2]["status"], "met")
        finally:
            attestation.write_bytes(saved)
        saved = block.read_bytes()
        pinned = json.loads(saved)
        pinned["evidence"]["2"]["content_hash"] = "sha256:" + self.record[NETLIST]["sha256"]
        block.write_text(json.dumps(pinned, indent=2) + "\n")
        try:
            self.assertNotEqual(self.grade()[2]["status"], "met")
        finally:
            block.write_bytes(saved)
        # The release .github/klt-version pins does not grade the same tree:
        # the pin has to move in the change that adopts a stored route.
        self.assertEqual(self.verdicts(self.grade(pinned=True))[2], ("unmet", "unverifiable_provenance"))
        self.assertEqual(self.grade()[2]["status"], "met")

    def test_4_each_output_is_verified_and_fetched_on_its_own(self):
        for name in OUTPUTS:
            with self.subTest(name=name):
                report = json.loads(self.klt("artifact", "verify", f"{MANIFEST_PATH}#{name}", "--format", "json",
                                             store=True).stdout)
                self.assertEqual([(row["name"], row["status"]) for row in report["entries"]], [(name, "ok")])
                self.assertEqual(report["mode"], "store")
                fetched = self.scratch / "fetched" / name
                fetched.parent.mkdir(parents=True, exist_ok=True)
                self.klt("artifact", "get", f"{MANIFEST_PATH}#{name}", "-o", str(fetched), store=True)
                self.assertEqual(stored_route.compare_problems(self.record, name, fetched), [])
        # Regenerated bytes are compared offline with the selected manifest.
        compare = [sys.executable, "-I", "layout/stored_route.py", "compare", STREAM]
        result = subprocess.run([*compare, str(REPO / STREAM)], cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        changed = self.scratch / "changed.gds"
        data = bytearray((self.scratch / "fetched" / STREAM).read_bytes())
        data[len(data) // 2] ^= 1
        changed.write_bytes(bytes(data))
        result = subprocess.run([*compare, str(changed)], cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, 1, result.stdout)
        # Without a store the fetch fails and writes nothing.
        absent = self.scratch / "no-store.gds"
        result = self.klt("artifact", "get", f"{MANIFEST_PATH}#{STREAM}", "-o", str(absent), ok=None)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(absent.exists())

    def test_5_the_fetched_lvs_report_grades_items_4_and_11_as_the_tracked_route_does(self):
        report = self.root / LVS_REPORT
        self.klt("artifact", "get", f"{MANIFEST_PATH}#{LVS_REPORT}", "-o", LVS_REPORT, store=True)
        try:
            self.assertEqual(stored_route.tracked(self.root, [LVS_REPORT]), set())
            rows = self.grade()
            self.assertEqual(self.verdicts(rows), {2: ("met", None), 4: ("met", None), 11: ("unmet", "check_failed")})
            # Both citations of the report are read: item 4's, and the one
            # among item 11's three. Without the report item 11 is
            # `unreadable_evidence` (test 2). With it, what is left is the
            # route's `ok_partial`, exactly as on the tracked route.
            evidence = json.loads((self.root / BLOCK).read_text())["evidence"]
            self.assertEqual(evidence["4"]["file"], LVS_REPORT)
            self.assertIn(LVS_REPORT, [cited["file"] for cited in evidence["11"]])
            self.assertEqual(rows[4]["citation"]["file"], LVS_REPORT)
            self.assertEqual(rows[11]["detail"]["lef_rule_skips"]["route_status"], "ok_partial")
            tracked = self.grade(cwd=REPO)
            self.assertEqual({item: self.verdicts(tracked)[item] for item in (4, 11)},
                             {4: ("met", None), 11: ("unmet", "check_failed")})
            self.assertEqual(rows[11]["detail"], tracked[11]["detail"])
            # A verification that records the report missing does not change
            # the grade: the tool binds the layout only. The repository's own
            # check is what rejects it.
            verification = self.root / DIRECTORY / VERIFICATION
            saved = verification.read_bytes()
            verification.write_text(json.dumps(
                store_fixture.store_report(MANIFEST_PATH, self.entries, {LVS_REPORT: "missing"})))
            try:
                self.assertEqual(self.verdicts(self.grade()),
                                 {2: ("met", None), 4: ("met", None), 11: ("unmet", "check_failed")})
                self.assertIn(f"{LVS_REPORT}: the store run reported `missing`",
                              stored_route.adoption_problems(self.root))
            finally:
                verification.write_bytes(saved)
        finally:
            report.unlink()

    def test_6_a_missing_or_a_corrupt_object_fails_verification_retrieval_and_custody(self):
        def flip(path):
            data = bytearray(path.read_bytes())
            data[len(data) // 2] ^= 1
            path.write_bytes(bytes(data))

        for name, damage, status in ((LVS_REPORT, Path.unlink, "missing"), (STREAM, flip, "hash_mismatch"),
                                     (NETLIST, flip, "hash_mismatch")):
            with self.subTest(name=name, status=status):
                stored = self.stored(name)
                saved = self.scratch / "saved-object"
                shutil.copyfile(stored, saved)
                damage(stored)
                try:
                    one = self.klt("artifact", "verify", f"{MANIFEST_PATH}#{name}", "--format", "json", store=True,
                                   ok=(3,))
                    self.assertEqual([row["status"] for row in json.loads(one.stdout)["entries"]], [status])
                    whole = json.loads(self.klt("artifact", "verify", MANIFEST_PATH, "--format", "json", store=True,
                                                ok=(3,)).stdout)
                    self.assertEqual(whole["status"], "failed")
                    problems = stored_route.custody_problems(MANIFEST_PATH, self.entries, whole)
                    self.assertEqual(problems, [f"{name}: the store run reported `{status}`"])
                    fetched = self.scratch / "damaged-fetch"
                    result = self.klt("artifact", "get", f"{MANIFEST_PATH}#{name}", "-o", str(fetched), store=True,
                                      ok=None)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(fetched.exists())
                finally:
                    shutil.copyfile(saved, stored)
        self.klt("artifact", "verify", MANIFEST_PATH, store=True)

    def test_7_a_local_run_passes_the_tool_and_is_not_custody(self):
        # A manifest that also lists a file the checkout has, here the sidecar:
        # `verify --local` exits 0 with the sidecar ok and the stream absent.
        sidecar = STREAM + ".sha256"
        manifest = "build/local-run/artifacts.manifest.json"
        (self.root / manifest).parent.mkdir(parents=True)
        shutil.copyfile(self.root / MANIFEST_PATH, self.root / manifest)
        try:
            self.klt("artifact", "put", sidecar, "--name", sidecar, "--media-type", "text/plain",
                     "--repo", stored_route.REPOSITORY, "--manifest", manifest, store=True)
            entries = json.loads((self.root / manifest).read_text())["entries"]
            report = json.loads(self.klt("artifact", "verify", manifest, "--local", "--format", "json").stdout)
            statuses = {row["name"]: row["status"] for row in report["entries"]}
            self.assertEqual((report["status"], report["mode"]), ("ok", "local"))
            self.assertEqual((statuses[sidecar], statuses[STREAM]), ("ok", "absent"))
            problems = stored_route.custody_problems(manifest, entries, report)
            self.assertEqual(len(problems), 1)
            self.assertIn("mode 'local', not against the store", problems[0])
        finally:
            shutil.rmtree(self.root / "build")


if __name__ == "__main__":
    unittest.main()
