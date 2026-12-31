"""Offline report replay and input-identity tests for the macro STA flow (#263)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "timing"))
import macro_sta

RUN = Path(__file__).resolve().parents[1] / "timing/runs/macro-sta"


class Recorded(unittest.TestCase):
    """The committed ss_125C report, and mutations of it."""

    @classmethod
    def setUpClass(cls):
        cls.text = (RUN / "ss_125C_3v00.txt").read_text()

    def refused(self, old, new, message):
        self.assertIn(old, self.text)
        with self.assertRaisesRegex(ValueError, message):
            macro_sta.parse(self.text.replace(old, new, 1), 8)

    def test_recorded_report_parses(self):
        record = json.loads((RUN / "record.json").read_text())
        for corner in record["corners"]:
            with self.subTest(logic=corner["logic"]):
                report = RUN / f"{corner['logic']}.txt"
                self.assertEqual(macro_sta.sha256(report), corner["report_sha256"])
                result = macro_sta.parse(report.read_text(), 8)
                self.assertEqual(result.pop("uncovered_paths"), corner["uncovered_paths"])
                self.assertEqual(result, corner["result"])
                self.assertIsNone(result["paths"]["between"]["setup"])
                self.assertIn("clk_to_q_ns", result["paths"]["leave"]["setup"])

    def test_archived_checkpoint_evidence(self):
        proof = json.loads((RUN / "checkpoint.json").read_text())
        design = json.loads((RUN / "record.json").read_text())["design"]
        for key, value in proof.items():
            self.assertEqual(design[key], value, key)
        self.assertEqual(proof["response_sha256"], macro_sta.sha256(RUN / "response.json"))
        self.assertEqual(proof["request_sha256"], macro_sta.sha256(RUN / "request.json"))

    def test_instance_count(self):
        with self.assertRaisesRegex(ValueError, "expected 9"):
            macro_sta.parse(self.text, 9)

    def test_unresolved_instance(self):
        self.refused("sram_256x32__ss_125C_2v97 sram_256x32", "NONE NONE", "not resolved")

    def test_engine_error(self):
        self.refused("===M263_INSTANCES_BEGIN===", "Error: x\n===M263_INSTANCES_BEGIN===", "Error: x")

    def test_missing_section(self):
        self.refused("===M263_PINS_END===", "", "no PINS section")

    def test_path_outside_the_classes(self):
        head, tail = self.text.split("===M263_PATH_all_setup_BEGIN===")
        value = macro_sta.path_result(tail)["slack_ns"]
        tail = tail.replace(f"{value:.4f}   slack", f"{value - 1:.4f}   slack", 1)
        with self.assertRaisesRegex(ValueError, "outside the path classes"):
            macro_sta.parse(head + "===M263_PATH_all_setup_BEGIN===" + tail, 8)

    def test_uncovered_corner_has_blank_slack(self):
        table = macro_sta.tables({"corners": [{"logic": "l", "sram": "s", "voltage_offset_mv": 0,
                                               "covered": False, "reason": "missing"}]})
        rows = table.splitlines()[2:]
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(row.split("|")[6].strip() == "" for row in rows))


    def test_missing_arc_and_pin_evidence(self):
        for cls, check, pattern, replacement, reason in (
                ("enter", "hold", r"library hold time", "other check", "input timing check"),
                ("leave", "setup", r"(/Q\[\d+\]) \(sram_256x32\)", r"\1 (missing)", "CLK-to-Q arc")):
            with self.subTest(cls=cls, check=check):
                block = macro_sta.section(self.text, f"PATH_{cls}_{check}")
                replay = self.text.replace(block, re.sub(pattern, replacement, block), 1)
                with self.assertRaises(macro_sta.MissingPaths) as caught:
                    macro_sta.parse(replay, 8)
                self.assertIn(reason, caught.exception.uncovered_paths[cls][check])

        pins = macro_sta.section(self.text, "PINS")
        replay = self.text.replace(pins, re.sub(r" \S+ \S+$", " INF INF", pins, flags=re.MULTILINE))
        with self.assertRaises(macro_sta.MissingPaths) as caught:
            macro_sta.parse(replay, 8)
        gaps = caught.exception.uncovered_paths
        for check in ("setup", "hold"):
            self.assertIn("finite slack", gaps["enter"][check])
            self.assertIn("finite slack", gaps["leave"][check])


class ProbeReplay(unittest.TestCase):
    """Run the three CLI entry points in a scratch repo with tiny input files.

    klt emits a CTS checkpoint and response. OpenROAD replays the corresponding
    archived report. All fetches, hash checks and coverage decisions are real.
    """

    def put(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def write_probe_request(self, request):
        netlist = Path("synth/probe.v")
        request["netlist"] = str(Path("..") / netlist)
        self.put(self.root / "layout/place_and_route.json", json.dumps(request))
        self.netlist = self.put(self.root / netlist, "probe netlist")

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.run = self.root / "build/timing/test"
        for name in ("layout/timing/macro_sta.py", "layout/timing/checkpoint.py",
                     "layout/timing/probe.sh", "layout/timing/fetch-sram-liberty.sh",
                     "scripts/fetch-import.sh", ".github/klt-version"):
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(macro_sta.ROOT / name, dest)

        request = json.loads((macro_sta.ROOT / "layout/place_and_route.json").read_text())
        self.write_probe_request(request)
        response = json.loads((RUN / "response.json").read_text())
        response["provenance"]["input"]["content_hash"] = "sha256:" + macro_sta.sha256(self.netlist)
        self.put(self.root / "fixture-response.json", json.dumps(response))
        self.put(self.root / "bin/klt", """#!/bin/sh
set -eu
if [ "$1" = "--version" ]; then cat .github/klt-version; exit; fi
mkdir build/timing/test/out
echo CTS > build/timing/test/out/soc_top_cts.odb
cat fixture-response.json
""").chmod(0o755)
        self.put(self.root / "bin/openroad", """#!/bin/sh
set -eu
echo "$1" >> engine-calls
if [ "$1" = "-version" ]; then echo replay; exit; fi
name=${OPENROAD_MSTA_STD_LIB##*__}
cat "reports/${name%.lib}.txt"
""").chmod(0o755)

        self.lock = json.loads((macro_sta.ROOT / "layout/timing/sram-liberty.lock.json").read_text())
        placed = json.loads((macro_sta.ROOT / "layout/macro-views.lock.json").read_text())
        self.mirror = self.root / "mirror" / self.lock["commit"]
        for view in self.lock["corners"] + self.lock["macro_identity"] + self.lock["supporting"] + placed["files"]:
            upstream = view["upstream"]
            view["sha256"] = macro_sta.sha256(self.put(self.mirror / upstream, upstream))
            if "dest" in view:
                self.put(self.root / "build/sram" / view["dest"], upstream)
        self.put(self.root / "layout/timing/sram-liberty.lock.json", json.dumps(self.lock))
        self.put(self.root / "layout/macro-views.lock.json", json.dumps(placed))

        pdk = self.root / "pdk/gf180mcuD"
        self.put(pdk / "SOURCES", "fixture PDK")
        library = "gf180mcu_fd_sc_mcu7t5v0"
        for corner in self.lock["corners"]:
            logic = corner["logic"]
            self.put(pdk / "libs.ref" / library / "lib" / f"{library}__{logic}.lib", logic)
            self.put(self.root / "reports" / f"{logic}.txt", (RUN / f"{logic}.txt").read_text())

        self.env = dict(os.environ, PATH=str(self.root / "bin") + os.pathsep + os.environ["PATH"],
                        PDK_ROOT=str(pdk.parent), PDK_VARIANT=pdk.name,
                        SRAM_VIEWS_BASE_URL=self.mirror.parent.as_uri(), SRAM_LIBERTY_OUT=str(self.mirror))

    def invoke(self, script, *args):
        return subprocess.run([self.root / "layout/timing" / script, *args], cwd=self.root,
                              env=self.env, text=True, capture_output=True, check=False)

    def probe(self):
        result = self.invoke("probe.sh", "test")
        self.assertEqual(result.returncode, 0, result.stderr)

    def analyze(self, status):
        result = self.invoke("macro_sta.py", "test")
        self.assertEqual(result.returncode, status, result.stderr)
        return json.loads((self.run / "macro-sta/record.json").read_text())

    def assert_stopped_before_sta(self, message):
        result = self.invoke("macro_sta.py", "test")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)
        self.assertFalse((self.root / "engine-calls").exists())
        self.assertFalse((self.run / "macro-sta/record.json").exists())

    def test_probe_fixture_preserves_an_absolute_netlist(self):
        with tempfile.TemporaryDirectory() as external:
            working_netlist = self.put(Path(external) / "working.v", "developer netlist")
            request_path = self.root / "layout/place_and_route.json"
            request = json.loads(request_path.read_text())
            request["netlist"] = str(working_netlist)
            self.write_probe_request(request)
            self.probe()
            self.assertEqual(working_netlist.read_text(), "developer netlist")

    def test_no_sram_paths_in_all_five_reports(self):
        self.probe()
        for report in (self.root / "reports").glob("*.txt"):
            text = report.read_text()
            for cls in ("enter", "leave"):
                for check in ("setup", "hold"):
                    text = text.replace(macro_sta.section(text, f"PATH_{cls}_{check}"), "No paths found.\n", 1)
            text = re.sub(r"^(pin \S+ \S+) \S+ \S+$", r"\1 INF INF", text, flags=re.MULTILINE)
            report.write_text(text)
        corners = self.analyze(1)["corners"]
        self.assertEqual(len(corners), 5)
        for corner in corners:
            self.assertFalse(corner["covered"])
            self.assertNotIn("result", corner)
            for cls in ("enter", "leave", "between"):
                self.assertEqual(corner["uncovered_paths"][cls], {"setup": "no timed path", "hold": "no timed path"})
        rows = (self.run / "macro-sta/tables.md").read_text().splitlines()[2:]
        self.assertEqual(len(rows), 40)
        self.assertTrue(all(row.split("|")[6].strip() == "" and "uncovered" in row for row in rows))

    def test_missing_only_sram_output_hold(self):
        self.probe()
        report = self.root / "reports/ff_n40C_3v60.txt"
        text = report.read_text()
        report.write_text(text.replace(macro_sta.section(text, "PATH_leave_hold"), "No paths found.\n"))
        uncovered = [c for c in self.analyze(1)["corners"] if not c["covered"]]
        self.assertEqual([c["logic"] for c in uncovered], ["ff_n40C_3v60"])
        self.assertEqual(uncovered[0]["uncovered_paths"]["leave"], {"hold": "no timed path"})

    def test_stale_or_unverifiable_checkpoint(self):
        self.probe()
        for name, reason in (("out/soc_top_cts.odb", "checkpoint record"),
                             ("request.json", "checkpoint record"), ("response.json", "checkpoint record")):
            with self.subTest(name=name):
                path = self.run / name
                contents = path.read_bytes()
                path.write_bytes(contents + b" ")
                self.assert_stopped_before_sta(reason)
                path.write_bytes(contents)
        self.netlist.write_text("another design")
        self.assert_stopped_before_sta("netlist digest differs from the place-and-route response")
        self.netlist.write_text("probe netlist")
        (self.run / "checkpoint.json").unlink()
        self.assert_stopped_before_sta("checkpoint.json")

    def test_old_physical_views_at_probe_time(self):
        lef = self.root / "build/sram/sram_256x32.lef"
        current = lef.read_bytes()
        lef.write_bytes(b"older LEF, same cell name")
        self.probe()
        lef.write_bytes(current)
        self.assert_stopped_before_sta("locked SRAM LEF")

    def test_shared_identity_required_even_with_all_liberties(self):
        self.probe()
        (self.mirror / self.lock["macro_identity"][0]["upstream"]).write_text("wrong schematic")
        self.assert_stopped_before_sta("shared SRAM evidence")
        self.env["SRAM_LIBERTY_OUT"] = str(self.root / "clean-fetch")
        result = self.invoke("fetch-sram-liberty.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "clean-fetch").exists())

    def test_missing_or_corrupt_tt_leaves_four_verified_pairs(self):
        self.probe()
        dest = self.root / "build/sram-liberty"
        self.env["SRAM_LIBERTY_OUT"] = str(dest)
        tt = next(c for c in self.lock["corners"] if c["logic"] == "tt_025C_3v30")
        upstream = self.mirror / tt["upstream"]
        for state in ("missing", "corrupt"):
            with self.subTest(state=state):
                if state == "missing":
                    upstream.unlink()
                else:
                    self.put(dest / tt["upstream"], tt["upstream"])  # stale success from a prior fetch
                    upstream.write_text("wrong Liberty")
                result = self.invoke("fetch-sram-liberty.sh")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(tt["logic"], result.stderr)
                self.assertFalse((dest / tt["upstream"]).exists())
                corners = self.analyze(1)["corners"]
                self.assertEqual(sum(c["covered"] for c in corners), 4)
                for corner in corners:
                    if corner["logic"] == tt["logic"]:
                        self.assertIn("missing Liberty", corner["reason"])
                        self.assertNotIn("result", corner)
                    else:
                        self.assertEqual(set(corner["uncovered_paths"]), {"between"})
                        self.assertIn("clk_to_q_ns", corner["result"]["paths"]["leave"]["hold"])


if __name__ == "__main__":
    unittest.main()
