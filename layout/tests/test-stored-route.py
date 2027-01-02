"""The record of a store-held route, on fixtures: no store, no EDA tool.

The last class builds a git checkout of this repository without the route's
three large outputs, adopts a fixture record of them and runs the hosted
checks there. Set STORED_ROUTE_KLAYOUT=1 to include the KLayout antenna tests
(scripts/check.sh lint does).
"""
import copy
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parents[1]
sys.path.insert(0, str(TESTS))

import store_fixture
import stored_route
from stored_route import LVS_REPORT, MANIFEST, NETLIST, OUTPUTS, STREAM, SUMMARY, VERIFICATION, RecordError

BYTES = {STREAM: b"revision a stream", NETLIST: b"module soc_top(); endmodule\n", LVS_REPORT: b'{"status": "match"}'}


def run(root, *argv):
    return subprocess.run([sys.executable, "-I", *argv], cwd=root, text=True, capture_output=True)


class Fixture(unittest.TestCase):
    """A scratch tree with small stand-ins for the three outputs."""

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name, "tree")
        self.write(BYTES)
        self.entries = store_fixture.entries_of(self.root, OUTPUTS)
        self.manifest_path = f"{stored_route.STORE}/a/{MANIFEST}"

    def write(self, files):
        for name, data in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def remove_outputs(self):
        for name in OUTPUTS:
            (self.root / name).unlink(missing_ok=True)

    def custody(self, report):
        return stored_route.custody_problems(self.manifest_path, self.entries, report)

    def assertProblem(self, problems, text):
        self.assertTrue(any(text in problem for problem in problems), f"{text!r} not in {problems}")


class ManifestTest(Fixture):
    def test_an_entry_names_its_repository_path_uri_size_digest_and_media_type(self):
        manifest = {"schema_version": 1, "entries": self.entries}
        self.assertEqual(stored_route.manifest_problems(manifest), [])
        digest = self.entries[0]["sha256"]
        cases = {
            "name": [None, "", "/abs/soc_top.gds", "../soc_top.gds", "layout/../soc_top.gds", "./soc_top.gds"],
            "uri": [None, "s3://bucket/" + digest, "artifact:evidence/x/" + "0" * 64, "artifact:"],
            "size": [None, 0, -1, True, "54727348"],
            "sha256": [None, digest.upper(), digest[:12]],
            "media_type": [None, "", 3],
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    entries = copy.deepcopy(self.entries)
                    entries[0][field] = value
                    self.assertTrue(stored_route.manifest_problems({"schema_version": 1, "entries": entries}))
                    del entries[0][field]
                    self.assertTrue(stored_route.manifest_problems({"schema_version": 1, "entries": entries}))
        for manifest in (None, [], {"schema_version": 2, "entries": self.entries}, {"schema_version": 1, "entries": []}):
            self.assertTrue(stored_route.manifest_problems(manifest))

    def test_a_second_revision_cannot_be_appended_to_a_manifest(self):
        later = store_fixture.entry(STREAM, "1" * 64, 17)
        problems = stored_route.manifest_problems({"schema_version": 1, "entries": [*self.entries, later]})
        self.assertProblem(problems, f"{STREAM}: named by more than one entry")


class CustodyTest(Fixture):
    def test_a_completed_store_run_with_one_ok_row_per_entry_holds(self):
        self.assertEqual(self.custody(store_fixture.store_report(self.manifest_path, self.entries)), [])

    def test_a_local_run_with_the_sidecar_ok_and_the_stream_absent_is_rejected(self):
        # `klt artifact verify --local` exits 0 here: the sidecar matches and an
        # absent entry is not a failure. It never asked the store anything.
        sidecar = STREAM + ".sha256"
        self.write({sidecar: b"digest  soc_top.gds\n"})
        self.remove_outputs()
        entries = [*self.entries, *store_fixture.entries_of(self.root, [sidecar])]
        report = store_fixture.local_report(self.manifest_path, entries, self.root)
        self.assertEqual((report["status"], report["failed_count"]), ("ok", 0))
        self.assertEqual({row["name"]: row["status"] for row in report["entries"]}[STREAM], "absent")
        self.assertEqual({row["name"]: row["status"] for row in report["entries"]}[sidecar], "ok")
        problems = stored_route.custody_problems(self.manifest_path, entries, report)
        self.assertProblem(problems, "mode 'local', not against the store")
        # Not even when every row says ok, or when it is relabelled as a store run.
        for row in report["entries"]:
            row["status"] = "ok"
        self.assertTrue(stored_route.custody_problems(self.manifest_path, entries, report))
        self.assertTrue(stored_route.custody_problems(self.manifest_path, entries, {**report, "mode": "store"}))

    def test_a_missing_failed_ambiguous_or_mismatched_row_is_rejected(self):
        good = store_fixture.store_report(self.manifest_path, self.entries)

        def edited(change):
            report = copy.deepcopy(good)
            change(report)
            return report

        def row(report, name=STREAM):
            return next(item for item in report["entries"] if item["name"] == name)

        def drop(report, name):
            report["entries"] = [item for item in report["entries"] if item["name"] != name]
            report["entry_count"] -= 1

        other = "artifact:evidence/another__repo/" + self.entries[0]["sha256"][:2] + "/" + self.entries[0]["sha256"]
        cases = {
            "the LVS object is missing from the store": (
                store_fixture.store_report(self.manifest_path, self.entries, {LVS_REPORT: "missing"}),
                f"{LVS_REPORT}: the store run reported `missing`"),
            "a corrupt object": (
                store_fixture.store_report(self.manifest_path, self.entries, {STREAM: "hash_mismatch"}),
                f"{STREAM}: the store run reported `hash_mismatch`"),
            "no row for the netlist": (edited(lambda r: drop(r, NETLIST)), f"{NETLIST}: the verification has no row"),
            "a selector run of the stream alone": (
                store_fixture.store_report(self.manifest_path, self.entries[:1]), "has no row"),
            "two rows for the stream": (
                edited(lambda r: (r["entries"].append(dict(row(r))), r.update(entry_count=4))), "has 2 rows"),
            "another URI": (edited(lambda r: row(r).update(uri=other)), "uri differ"),
            "another size": (edited(lambda r: row(r).update(size=18)), "size differ"),
            "another digest": (edited(lambda r: row(r).update(sha256="2" * 64)), "sha256 differ"),
            "another name": (edited(lambda r: row(r).update(name="layout/out/other.gds")), "has no row"),
            "a row that read a local path": (edited(lambda r: row(r).update(path="/tmp/soc_top.gds")), "not a completed"),
            "another manifest": (edited(lambda r: r.update(manifest="layout/out/store/b/" + MANIFEST)), "not of"),
            "an aborted run": (edited(lambda r: r.update(error={"code": "broker_refused"})), "not a completed"),
            "a count that is not its rows": (edited(lambda r: r.update(entry_count=2)), "not a completed"),
            "an ok summary over a failed row": (edited(lambda r: row(r).update(status="missing")), "summary disagrees"),
            "an unknown status": (edited(lambda r: row(r).update(status="skipped")), "not a completed"),
            "no mode": (edited(lambda r: r.pop("mode")), "not against the store"),
            "not a report": ([], "not a JSON object"),
        }
        for case, (report, problem) in cases.items():
            with self.subTest(case=case):
                self.assertProblem(self.custody(report), problem)

    def test_nothing_but_the_verification_shows_custody(self):
        # A manifest that validates, a summary, the regenerated bytes in the
        # checkout and a published copy: all present, and still no custody.
        publication = store_fixture.publication_of(self.entries)
        directory = store_fixture.write_revision(self.root, "a", self.entries, publication=publication)
        self.assertEqual(set(stored_route.load_revision(self.root, directory)), set(OUTPUTS))
        (self.root / directory / VERIFICATION).unlink()
        self.assertEqual(stored_route.manifest_problems(json.loads((self.root / directory / MANIFEST).read_text())), [])
        self.assertEqual(stored_route.compare_problems({e["name"]: e for e in self.entries}, STREAM, self.root / STREAM), [])
        with self.assertRaisesRegex(RecordError, "store verification .* is unreadable"):
            stored_route.load_revision(self.root, directory)
        store_fixture.write_json(self.root / directory / VERIFICATION,
                                 store_fixture.local_report(self.manifest_path, self.entries, self.root))
        with self.assertRaisesRegex(RecordError, "mode 'local'"):
            stored_route.load_revision(self.root, directory)


class SummaryTest(Fixture):
    def test_the_summary_gives_the_revision_pins_commands_and_checks(self):
        good = store_fixture.summary("a", self.entries)
        self.assertEqual(stored_route.summary_problems(good, "a", self.entries), [])
        self.assertProblem(stored_route.summary_problems(good, "b", self.entries), "not b")
        cases = {
            "design_revision": [None, {"commit": "abc1234", "netlist": "n.v", "netlist_sha256": "0" * 64}],
            "tools": [None, {}, {"klayout": "0.30.14"}, {"klt": ""}],
            "pdk": [None, {"variant": "gf180mcuD", "open_pdks": "f6eeac7"}],
            "outputs": [None, {}, {STREAM: good["outputs"][STREAM]},
                        {**good["outputs"], STREAM: {"sha256": "3" * 64, "producing_command": "x"}},
                        {**good["outputs"], STREAM: {"sha256": good["outputs"][STREAM]["sha256"]}}],
            "checks": [None, [], [{"name": "route gate"}]],
            "schema": [None, "another/1"],
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assertTrue(stored_route.summary_problems({**good, field: value}, "a", self.entries))


class RegeneratedBytesTest(Fixture):
    def test_matching_bytes_pass_and_a_one_byte_change_fails(self):
        directory = store_fixture.write_revision(self.root, "a", self.entries)
        record = stored_route.load_revision(self.root, directory)
        regenerated = self.root / "build/soc_top.gds"
        regenerated.parent.mkdir()
        regenerated.write_bytes(BYTES[STREAM])
        self.assertEqual(stored_route.compare_problems(record, STREAM, regenerated), [])
        changed = bytearray(BYTES[STREAM])
        changed[3] ^= 1
        regenerated.write_bytes(bytes(changed))
        self.assertProblem(stored_route.compare_problems(record, STREAM, regenerated), "the manifest records")
        regenerated.write_bytes(BYTES[STREAM] + b"\0")
        self.assertProblem(stored_route.compare_problems(record, STREAM, regenerated), "the manifest records")
        self.assertProblem(stored_route.compare_problems(record, "layout/out/other.gds", regenerated), "not an entry")

    def test_the_command_compares_offline(self):
        shutil.copytree(REPO / "layout", self.root / "layout", dirs_exist_ok=True,
                        ignore=lambda directory, names: [n for n in names if n in ("out", "tests", ".klt")])
        directory = store_fixture.write_revision(self.root, "a", self.entries)
        regenerated = self.root / "regenerated.gds"
        regenerated.write_bytes(BYTES[STREAM])
        argv = ["layout/stored_route.py", "compare", STREAM, str(regenerated), "--revision", directory]
        result = run(self.root, *argv)
        self.assertEqual((result.returncode, result.stdout.split(" (")[0]), (0, "stored_route: ok"), result.stdout)
        regenerated.write_bytes(BYTES[STREAM][:-1] + b"!")
        result = run(self.root, *argv)
        self.assertEqual(result.returncode, 1)
        self.assertIn("the manifest records", result.stdout)
        result = run(self.root, "layout/stored_route.py", "compare", STREAM, str(regenerated))
        self.assertIn("no revision is selected", result.stderr)


class AdoptionTest(Fixture):
    """What selecting a revision in the block manifest requires."""

    def adopt(self, **arguments):
        self.directory = store_fixture.adopt(self.root, "a", self.entries, **arguments)
        self.remove_outputs()

    def test_an_adopted_revision_stands_for_the_absent_outputs(self):
        self.assertIsNone(stored_route.load(self.root))
        self.assertEqual(stored_route.adoption_problems(self.root), [])
        self.adopt()
        self.assertEqual(stored_route.adoption_problems(self.root), [])
        self.assertEqual(stored_route.identity(self.root, STREAM), (self.entries[0]["sha256"], len(BYTES[STREAM])))

    def test_a_copy_in_the_checkout_must_be_the_stored_bytes(self):
        self.adopt()
        self.write({LVS_REPORT: BYTES[LVS_REPORT]})
        self.assertEqual(stored_route.adoption_problems(self.root), [])
        self.write({LVS_REPORT: BYTES[LVS_REPORT] + b" "})
        self.assertProblem(stored_route.adoption_problems(self.root), f"{LVS_REPORT}: the copy in the checkout is not")
        with self.assertRaisesRegex(RecordError, "the copy in the checkout is not"):
            stored_route.identity(self.root, LVS_REPORT)

    def test_an_output_in_neither_place_fails(self):
        self.entries = self.entries[:2]
        self.adopt()
        self.assertProblem(stored_route.adoption_problems(self.root), f"{LVS_REPORT}: neither in the checkout nor")
        with self.assertRaisesRegex(RecordError, "neither in the checkout"):
            stored_route.identity(self.root, LVS_REPORT)

    def test_the_block_manifest_names_both_files_of_one_revision_and_pins_the_stream(self):
        self.adopt()
        block_path = self.root / stored_route.BLOCK
        block = json.loads(block_path.read_text())
        for change in ({"artifact_verification": None}, {"artifact_manifest": None},
                       {"artifact_verification": f"{stored_route.STORE}/b/{VERIFICATION}"},
                       {"artifact_manifest": "storage.json", "artifact_verification": "verify.json"}):
            with self.subTest(change=change):
                edited = copy.deepcopy(block)
                for key, value in change.items():
                    edited["evidence"]["2"].pop(key) if value is None else edited["evidence"]["2"].update({key: value})
                store_fixture.write_json(block_path, edited)
                self.assertTrue(stored_route.adoption_problems(self.root))
        block["evidence"]["2"]["content_hash"] = "sha256:" + "4" * 64
        store_fixture.write_json(block_path, block)
        self.assertProblem(stored_route.adoption_problems(self.root), "content_hash is not the stored stream")

    def test_a_production_pin_that_cannot_grade_a_stored_layout_is_rejected(self):
        for pin in ("0.10.14", "0.10.15", "0.10.18", "0.9.99", "main"):
            with self.subTest(pin=pin):
                self.write(BYTES)
                self.adopt(klt=pin)
                self.assertProblem(stored_route.adoption_problems(self.root), "pin a release from 0.10.19 on")
        for pin in ("0.10.19", "0.11.0", "1.0.0"):
            with self.subTest(pin=pin):
                self.write(BYTES)
                self.adopt(klt=pin)
                self.assertEqual(stored_route.adoption_problems(self.root), [])

    def test_a_large_stored_output_is_not_also_committed(self):
        large = b"\0" * (stored_route.LIMIT_BYTES + 1)
        self.write({STREAM: large})
        self.entries = store_fixture.entries_of(self.root, OUTPUTS)
        self.directory = store_fixture.adopt(self.root, "a", self.entries)
        store_fixture.commit(self.root, "the bytes of a stored output, committed", init=True)
        self.assertProblem(stored_route.adoption_problems(self.root), f"{STREAM}: over 5000000 bytes and tracked")
        subprocess.run(["git", "-C", str(self.root), "rm", "-q", "--cached", STREAM], check=True)
        self.assertEqual(stored_route.adoption_problems(self.root), [])

    def test_a_new_revision_has_its_own_manifest_and_leaves_the_earlier_record_alone(self):
        first = store_fixture.write_revision(self.root, "a", self.entries)
        store_fixture.commit(self.root, "revision a, its outputs still tracked", init=True)
        before = {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file() and ".git" not in path.parts}
        self.write({STREAM: b"revision b stream"})
        later = store_fixture.entries_of(self.root, [STREAM])
        subprocess.run(["git", "-C", str(self.root), "checkout", "-q", "--", STREAM], check=True)
        second = store_fixture.write_revision(self.root, "b", later)
        store_fixture.commit(self.root, "revision b, recorded beside revision a")
        self.assertNotEqual(first, second)
        self.assertEqual({path: path.read_bytes() for path in before}, before)
        self.assertEqual(stored_route.load_revision(self.root, first)[STREAM]["sha256"], self.entries[0]["sha256"])
        self.assertEqual(stored_route.load_revision(self.root, second)[STREAM]["sha256"], later[0]["sha256"])
        log = subprocess.run(["git", "-C", str(self.root), "log", "--format=%s"], check=True, capture_output=True,
                             text=True).stdout.splitlines()
        self.assertEqual(log, ["revision b, recorded beside revision a", "revision a, its outputs still tracked"])
        for directory in ("layout/out/a", "layout/out/store/a/b", "../store/a", "layout/out/store"):
            with self.subTest(directory=directory), self.assertRaises(RecordError):
                stored_route.load_revision(self.root, directory)


class PublicationTest(Fixture):
    def adopt(self, compression="gzip"):
        publication = store_fixture.publication_of(self.entries, compression)
        self.directory = store_fixture.adopt(self.root, "a", self.entries)
        store_fixture.write_revision(self.root, "a", self.entries, publication=publication)
        self.record = stored_route.load_revision(self.root, self.directory)
        self.remove_outputs()

    def problems(self, asset=None):
        if asset is None:
            return stored_route.publication_problems(self.root, self.directory, self.record)
        return stored_route.asset_problems(self.root, self.directory, self.record, asset)

    def test_the_downloaded_asset_is_decompressed_and_compared_with_both_digests(self):
        self.adopt()
        asset = self.root / "soc_top.gds.gz"
        asset.write_bytes(gzip.compress(BYTES[STREAM]))
        self.assertEqual(self.problems(asset), [])
        asset.write_bytes(gzip.compress(BYTES[STREAM][:-1] + b"!"))
        self.assertProblem(self.problems(asset), "the published and stored stream is")
        asset.write_bytes(BYTES[STREAM])
        self.assertProblem(self.problems(asset), "unreadable as a gzip asset")
        self.adopt("none")
        self.assertEqual(self.problems(asset), [])
        asset.write_bytes(gzip.compress(BYTES[STREAM]))
        self.assertProblem(self.problems(asset), "the published and stored stream is")

    def test_adoption_needs_the_asset_its_digest_and_the_readme_link(self):
        self.adopt()
        self.assertEqual(self.problems(), [])
        summary_path = self.root / self.directory / SUMMARY
        summary = json.loads(summary_path.read_text())
        readme = self.root / "README.md"
        linked = readme.read_text()

        readme.write_text(f"[stream]({STREAM})\n")
        self.assertProblem(self.problems(), "README.md does not link the published stream")
        self.assertProblem(self.problems(), f"README.md still links {STREAM}")
        self.assertTrue(stored_route.adoption_problems(self.root))
        readme.write_text(linked)
        for publication in (None, {**summary["publication"], "asset_url": "https://example.com/soc_top.gds"},
                            {**summary["publication"], "asset_url": summary["publication"]["asset_url"] + " x"},
                            {**summary["publication"], "compression": "zstd"},
                            {**summary["publication"], "sha256": "5" * 64}):
            with self.subTest(publication=publication):
                store_fixture.write_json(summary_path, {**summary, "publication": publication})
                self.assertTrue(self.problems())
                self.assertTrue(stored_route.adoption_problems(self.root))

    def test_the_current_links_stay_until_a_revision_is_adopted(self):
        if stored_route.selected_revision(REPO) is None:
            self.assertIn(f"]({STREAM})", (REPO / "README.md").read_text())
            self.assertEqual(stored_route.adoption_problems(REPO), [])


class CleanCheckoutTest(unittest.TestCase):
    """The hosted checks on this repository's own records, in a git checkout
    that has none of the three large outputs and no store to ask."""

    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.root = Path(scratch.name, "checkout")
        store_fixture.clean_checkout(REPO, cls.root)
        if stored_route.selected_revision(REPO) is None:
            # The route is tracked: adopt a fixture record of the tracked bytes.
            cls.entries = [store_fixture.entry(name, *stored_route.file_identity(REPO / name)) for name in OUTPUTS]
            store_fixture.adopt(cls.root, "fixture", cls.entries)
            store_fixture.commit(cls.root, "adopt the fixture record of the route")
        cls.environment = {key: value for key, value in os.environ.items() if key != "KLT_ARTIFACT_BROKER"}

    def run_check(self, *argv):
        return subprocess.run([sys.executable, "-I", *argv], cwd=self.root, text=True, capture_output=True,
                              env=self.environment)

    def test_1_the_checkout_has_no_large_output_and_tracks_none(self):
        for name in OUTPUTS:
            self.assertFalse((self.root / name).exists(), name)
        self.assertEqual(stored_route.tracked(self.root, OUTPUTS), set())
        record = stored_route.load(self.root)
        self.assertEqual(set(record), set(OUTPUTS))
        for entry in record.values():
            self.assertGreater(entry["size"], stored_route.LIMIT_BYTES)
        status = subprocess.run(["git", "-C", str(self.root), "status", "--porcelain"], check=True,
                                capture_output=True, text=True).stdout
        self.assertEqual(status, "")

    def test_2_the_layout_check_passes_without_reading_a_layout(self):
        result = self.run_check("layout/check_layout.py")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ok (8 macros, macro-level LEF, pinned views)", result.stdout)
        self.assertIn("the routed stream is in the artifact store", result.stdout)
        self.assertIn("no layout was read", result.stdout)
        self.assertIn("stored_route: ok (check", self.run_check("layout/stored_route.py", "check").stdout)

    def test_3_the_antenna_record_tests_still_run_every_assertion(self):
        result = self.run_check("layout/tests/test-antenna.py", "-v")
        self.assertEqual(result.returncode, 0, result.stderr[-3000:])
        self.assertRegex(result.stderr, r"Ran 24 tests")
        self.assertNotIn("skipped", result.stderr)
        self.assertIn("test_manifest_publishes_final_counts_without_pin_details", result.stderr)

    @unittest.skipUnless(os.environ.get("STORED_ROUTE_KLAYOUT") == "1", "needs the KLayout wheel: scripts/check.sh lint")
    def test_4_the_klayout_antenna_tests_still_run_every_assertion(self):
        result = subprocess.run([sys.executable, "-I", "layout/tests/test-antenna-klayout.py", "-v"], cwd=self.root,
                                text=True, capture_output=True, env=self.environment)
        self.assertEqual(result.returncode, 0, result.stderr[-3000:])
        self.assertRegex(result.stderr, r"Ran 7 tests")
        self.assertNotIn("skipped", result.stderr)
        self.assertIn("test_sram_bus_pin_uses_msb_first_concatenation", result.stderr)

    def test_5_a_record_that_no_longer_holds_fails_the_layout_check(self):
        def failing(path, change, message):
            original = path.read_bytes()
            try:
                change(path)
                result = self.run_check("layout/check_layout.py")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(message, result.stdout)
            finally:
                path.write_bytes(original)

        def edit_json(change):
            def apply(path):
                value = json.loads(path.read_text())
                change(value)
                path.write_text(json.dumps(value))
            return apply

        directory = Path(self.root, stored_route.selected_revision(self.root))
        failing(self.root / "layout/out/antenna/manifest.json",
                edit_json(lambda m: m["stream"].update(sha256="6" * 64)), "antenna record names another stream")
        failing(self.root / "layout/out/soc_top.gds.sha256",
                lambda path: path.write_text("7" * 64 + "  soc_top.gds\n"), "soc_top.gds.sha256 does not match")
        failing(self.root / ".github/klt-version", lambda path: path.write_text("0.10.14\n"),
                "pin a release from 0.10.19 on")
        failing(directory / VERIFICATION,
                edit_json(lambda r: (r["entries"][2].update(status="missing"), r.update(status="failed", failed_count=1))),
                f"{LVS_REPORT}: the store run reported `missing`")
        failing(directory / VERIFICATION, lambda path: path.write_text("{}"), "not against the store")
        failing(self.root / "layout/out/route/soc_top.macros.source.json",
                edit_json(lambda r: r.update(netlist_sha256="8" * 64)), "cut from another netlist")
        failing(self.root / "layout/out/route/soc_top.macros.v",
                lambda path: path.write_text(path.read_text().replace("macro_q", "macro_r", 1)),
                "does not match the digest in its record")
        conflicting = self.root / STREAM
        try:
            conflicting.write_bytes(b"another stream at the stored path")
            result = self.run_check("layout/check_layout.py")
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn(f"{STREAM}: the copy in the checkout is not the stored object", result.stdout)
        finally:
            conflicting.unlink()
        self.assertEqual(self.run_check("layout/check_layout.py").returncode, 0)

    def test_6_the_tracked_route_is_compared_with_its_files_as_before(self):
        if stored_route.selected_revision(REPO) is not None:
            self.skipTest("the route of this checkout is store-held")
        record = {entry["name"]: entry for entry in self.entries}
        for name in OUTPUTS:
            self.assertEqual(stored_route.compare_problems(record, name, REPO / name), [])
            self.assertEqual(stored_route.identity(REPO, name), (record[name]["sha256"], record[name]["size"]))


if __name__ == "__main__":
    unittest.main()
