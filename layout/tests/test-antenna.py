"""Toolchain-free antenna record and runner regressions."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LAYOUT = Path(__file__).resolve().parents[1]
ANTENNA = LAYOUT / "antenna"
sys.path.insert(0, str(ANTENNA))

from classify import classify, collapse_passes, repair_table
from compare_trials import figures, report
from klt_manifest import validate_report
from parse_lyrdb import read_items
from router_nets import NET_LIST, ROUTE_METRICS, logical_lines, parse, router_passes, validate_passes, validate_record

ROUTE_OUT = LAYOUT / "out"
REPAIR_BLOCK = """\
===KLT_ANTENNA_CANDIDATES_BEGIN===
KLT_ANTENNA_REPAIR_PASS pass=1 of 1
Net: net_a
  Pin:   u1/I (inv_1)
    Layer: Metal1
      Partial area ratio:    1.13
      Required ratio:    0.00 (Gate area)
    Layer: Metal3
      Partial area ratio:  444.23
      Required ratio:  400.00 (Side area) (VIOLATED)
  Pin:   u2/I (inv_1)
    Layer: Metal3
      Partial area ratio:  10.00
      Required ratio:  400.00 (Side area)
[INFO ANT-0002] Found 1 net violations.
[INFO ANT-0001] Found 1 pin violations.
===KLT_ANTENNA_CANDIDATES_END===
"""
FINAL_BLOCK = """\
===KLT_ANTENNA_VIOLATIONS_BEGIN===
[INFO ANT-0002] Found 0 net violations.
[INFO ANT-0001] Found 0 pin violations.
===KLT_ANTENNA_VIOLATIONS_END===
"""
REPAIR_COUNTS = {"route_pass:0__antenna__violating__nets": 1, "route_pass:0__antenna__violating__pins": 1}
EVIDENCE = json.loads((ANTENNA / "evidence-files.json").read_text())
# What klt erc and the PDK deck must say of each control: flagged or not.
CONTROL_VERDICTS = {"unprotected": (True, True), "diode": (True, False), "thin": (False, True),
                    "no_wire": (False, False)}
# Stands in for uvx (klt, and klt's python) and for klayout. It logs each call
# and writes the smallest outputs the toolchain-free scripts accept.
TOOL_STUB = r"""
import gzip, hashlib, json, os, sys
from pathlib import Path

name, args = Path(sys.argv[0]).name, sys.argv[1:]
with open(os.environ["ANTENNA_TEST_CALLS"], "a") as calls:
    calls.write(json.dumps([name, *args]) + "\n")
fail = os.environ.get("ANTENNA_TEST_FAIL")
FLAGGED = {"unprotected": (1, 3), "diode": (1, 0), "thin": (0, 3), "no_wire": (0, 0)}  # klt gates, deck items


def control(gds):
    return Path(gds).stem.removeprefix("antenna_ctrl_")


if name == "klayout":
    options = dict(args[i + 1].split("=", 1) for i, arg in enumerate(args) if arg == "-rd")
    items = 1 if (fail, control(options["input"])) == ("control verdict", "diode") else \
        FLAGGED.get(control(options["input"]), (1, 0))[1]
    item = "<item><category>'ANT.16_i_ANT.2'</category><cell>c</cell><values/></item>"
    Path(options["report"]).write_text(f"<report-database><top-cell>{options['topcell']}</top-cell>"
                                       f"<items>{item * items}</items></report-database>")
    sys.exit()
args = args[3:]  # after --from klayout-tools==<pin> klt|python
if args[:2] == ["pdk", "find"]:
    # As klt does for another open_pdks revision: it names the root and exits 6.
    print(json.dumps({"root": os.environ["ANTENNA_TEST_PDK"]}))
    sys.exit(6 if fail == "lookup" else 0)
if args[:2] == ["erc", "--check"]:
    print(json.dumps({"status": "match"}))
elif args[0] == "erc":
    gds, report = Path(args[1]), Path(args[args.index("-o") + 1])
    if (fail, control(gds)) == ("control erc", "thin"):
        sys.exit(1)
    violate = FLAGGED.get(control(gds), (1, 0))[0]
    data = json.dumps({
        "pdk": "gf180mcu", "status": "violations" if violate else "clean", "erc_status": "clean", "gate_count": 1,
        "gates": [{"gate_id": "gate1", "antenna_verdict": "violate" if violate else "pass"}],
        "provenance": {"input": {"content_hash": "sha256:" + hashlib.sha256(gds.read_bytes()).hexdigest()}},
    }).encode()
    report.write_bytes(gzip.compress(data) if report.suffix == ".gz" else data)
    sys.exit(3 if violate else 0)
elif args[0].endswith("make_controls.py"):
    for key in FLAGGED:
        Path(args[2], f"antenna_ctrl_{key}.gds").write_text(key)
elif args[0].endswith("check_deck_report.py"):
    print(Path(args[1]).read_text().count("<item>"))
elif args[0].endswith("name_nets.py"):
    gates = json.loads(Path(args[3]).read_text())["violating_gates"]
    Path(args[5]).write_text(json.dumps({"deck_items": 0, "deck": [],
                                         "klt": [{**gate, "net": None} for gate in gates]}))
else:
    sys.exit(f"unexpected tool call: {sys.argv}")
"""
# Run the script argv[2] on the arguments after it, then report on stderr how
# many times it opened a file named argv[1]. Only io.open reports a mode; on
# Python 3.9 a pathlib open also reports the os.open beneath it, without one.
COUNT_OPENS = """\
import atexit, os, runpy, sys
name, script = sys.argv[1:3]
opens = []
sys.addaudithook(lambda event, args: event == "open" and args[1] and str(args[0]).endswith(name) and opens.append(event))
atexit.register(lambda: print(f"{name}: {len(opens)} opens", file=sys.stderr))
del sys.argv[:2]
sys.path.insert(0, os.path.dirname(script))
runpy.run_path(script, run_name="__main__")
"""


def stage_stream(root):
    """Give the scratch tree `root` the route's stream: the committed file, or
    the store record that stands for it when the checkout does not have it."""
    stream = ROUTE_OUT / "soc_top.gds"
    if stream.is_file():
        (root / "layout/out/soc_top.gds").symlink_to(stream)
        return
    shutil.copytree(ROUTE_OUT / "store", root / "layout/out/store")
    (root / "manifests").mkdir()
    shutil.copy(LAYOUT.parent / "manifests/gf180-riscv-soc.json", root / "manifests")


def tree(directory):
    """Every path under `directory`, with each file's bytes."""
    return {path.relative_to(directory).as_posix(): path.read_bytes() if path.is_file() else None
            for path in directory.rglob("*")}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RecordTest(unittest.TestCase):
    def test_report_verdict_must_agree_with_exit_status(self):
        for verdict, status in (("pass", "clean"), ("pass_partial", "clean_partial"), ("violate", "violations")):
            report = {"pdk": "gf180mcu", "status": status, "gate_count": 1, "gates": [{"antenna_verdict": verdict}]}
            exit_code = 3 if verdict == "violate" else 0
            validate_report(report, exit_code)
            with self.assertRaises(ValueError):
                validate_report(report, 1)
            with self.assertRaises(ValueError):
                validate_report(report, 3 - exit_code)
            with self.assertRaises(ValueError):
                validate_report({**report, "gates": []}, exit_code)

    def test_klt_runner_rejects_error_and_missing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "control.erc.json"
            env = {**os.environ, "ANTENNA_HELPER": str(ANTENNA / "run_common.sh"),
                   "ANTENNA_TEST_REPORT": str(report)}
            script = """
                set -euo pipefail
                source "$ANTENNA_HELPER"
                klt=(fake_klt)
                fake_klt() { return "$ANTENNA_TEST_EXIT"; }
                run_klt_erc control.gds antenna_ctrl "$ANTENNA_TEST_REPORT"
            """
            report.write_text("old report")
            for exit_code in (0, 1, 3):
                with self.subTest(exit_code=exit_code):
                    result = subprocess.run(["bash", "-c", script], check=False, text=True, capture_output=True,
                                            env={**env, "ANTENNA_TEST_EXIT": str(exit_code)})
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("already exists", result.stderr)
            report.unlink()
            for exit_code, error in ((1, "exit 1"), (0, "did not write"), (3, "did not write")):
                with self.subTest(exit_code=exit_code):
                    result = subprocess.run(["bash", "-c", script], check=False, text=True, capture_output=True,
                                            env={**env, "ANTENNA_TEST_EXIT": str(exit_code)})
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(error, result.stderr)

    def test_group_and_rule_totals_are_independent_of_candidate_count(self):
        deck = [
            {"rule": "ANT.16_i_ANT.4", "items": 5, "candidates": [
                {"net": "a", "geometry_matches": True},
                {"net": "b", "geometry_matches": True},
            ]},
            {"rule": "ANT.8", "items": 3, "candidates": []},
            {"rule": "ANT.16_ii_ANT.3", "items": 2, "candidates": [
                {"net": "c", "geometry_matches": False},
            ]},
        ]
        report = {"deck_items": 10, "deck": deck, "klt": [
            {"gate_id": "gate1", "net": None}, {"gate_id": "gate2", "net": "a"}, {"gate_id": "gate3", "net": "c"},
        ]}
        result = classify(report, {})
        summary = result["summary"]
        self.assertEqual(summary["deck_items"], 10)
        self.assertEqual(summary["deck_groups"], 3)
        self.assertEqual(summary["deck_associations"]["supported"], {"groups": 1, "items": 5})
        self.assertEqual(summary["deck_associations"]["provisional"], {"groups": 1, "items": 2})
        self.assertEqual(summary["deck_rules"]["ANT.8"], {"groups": 1, "items": 3})
        self.assertEqual([group["klt_overlap"] for group in result["deck"]], ["observed", "unknown", "unknown"])
        self.assertEqual([gate["deck_overlap"] for gate in result["klt"]], ["unknown", "observed", "unknown"])
        with self.assertRaises(ValueError):
            classify({**report, "deck_items": 9}, {})

    def test_router_passes_come_from_the_scoped_route_metrics(self):
        metrics = {"route_pass:0__antenna__violating__nets": 242, "route_pass:0__antenna__violating__pins": 293,
                   "route_pass:2__antenna__violating__nets": 0, "antenna__violating__nets": 0,
                   "route_pass:1__antenna__violating__nets": 16}
        self.assertEqual(router_passes(metrics), [
            {"detailed_route_pass": 0, "antenna_violating_nets": 242, "antenna_violating_pins": 293},
            {"detailed_route_pass": 1, "antenna_violating_nets": 16, "antenna_violating_pins": None},
            {"detailed_route_pass": 2, "antenna_violating_nets": 0, "antenna_violating_pins": None}])
        self.assertEqual(router_passes({}), [])
        counted = {"route_pass:%d__antenna__violating__nets" % i: n for i, n in enumerate([5, 0, 0, 3, 0])}
        self.assertEqual(collapse_passes(router_passes(counted)),
                         [(5, None, "0"), (0, None, "1 to 2"), (3, None, "3"), (0, None, "4")])

    def test_route_log_parser_keeps_the_violated_levels_per_pass(self):
        passes = parse((REPAIR_BLOCK + FINAL_BLOCK).splitlines())
        validate_passes(passes, {
            **REPAIR_COUNTS,
            "antenna__violating__nets": 0, "antenna__violating__pins": 0,
        })
        self.assertEqual(passes[0]["nets"], {"net_a": [
            {"pin": "u1/I", "master": "inv_1", "violated_levels": [
                {"layer": "Metal3", "model": "Side area", "ratio": 444.23, "limit": 400.0}]}]})

    def test_log_read_line_by_line_splits_like_the_whole_text(self):
        cases = {
            "lf": b"[INFO P-001] a\nb\n",
            "blank lines": b"\n\n\n",
            "crlf": b"a\r\n\r\nb\r\n",
            "cr": b"a\r\rb\r",
            "mixed newlines": b"a\r\nb\rc\n\rd",
            "no final newline": b"a\nb",
            "form feed and vertical tab": b"a\vb\x0bc\n\vd\x0b",
            "other separators": "a\x1cb\x1dc\x1ee\x85f\u2028g\u2029h\n".encode(),
            "only a separator": b"\v",
            "empty": b"",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "route.log"
            for case, data in cases.items():
                with self.subTest(case=case):
                    path.write_bytes(data)
                    with path.open() as stream:
                        self.assertEqual(list(logical_lines(stream)), path.read_text().splitlines())

    def test_cli_output_does_not_depend_on_line_separators(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            metrics = root / "metrics.json"
            metrics.write_text(json.dumps({
                **REPAIR_COUNTS, "antenna__violating__nets": 0, "antenna__violating__pins": 0}))
            text = "[INFO P-001] routing\n" + REPAIR_BLOCK + FINAL_BLOCK + "[INFO] finished"
            outputs = []
            for case, data in {"lf": text, "crlf": text.replace("\n", "\r\n"),
                               "other separators": text.replace("\n", "\v")}.items():
                with self.subTest(case=case):
                    log, out = root / f"{case}.log", root / f"{case}.json"
                    log.write_bytes(data.encode())
                    result = subprocess.run([sys.executable, "-I", str(ANTENNA / "router_nets.py"),
                                             str(log), str(metrics), str(out)], text=True, capture_output=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    outputs.append(out.read_bytes())
            self.assertEqual(len(set(outputs)), 1)
            self.assertEqual(json.loads(outputs[0])["passes"][0]["repair_pass"], 1)

    def test_published_router_net_list_matches_the_route_metrics(self):
        path = ROUTE_OUT / "antenna" / NET_LIST
        passes = validate_record(path, ROUTE_OUT / ROUTE_METRICS)
        self.assertEqual(passes, json.loads(path.read_text())["passes"])

    def test_counts_only_final_check_adds_no_repair_row(self):
        passes = parse((REPAIR_BLOCK + FINAL_BLOCK.replace("Found 0", "Found 1")).splitlines())
        validate_passes(passes, {**REPAIR_COUNTS, "antenna__violating__nets": 1, "antenna__violating__pins": 1})
        self.assertIsNone(passes[-1]["nets"])
        deck = [{"candidates": [{"net": "net_a", "association": "supported"}]}]
        self.assertEqual(repair_table(deck, passes)[2:], ["| 1 | `net_a` | `u1/I` | Metal3 | 444.23 | 400 |"])

    def test_margin_88_pre_repair_matches_use_full_routed_bus_names(self):
        grade = ROUTE_OUT / "antenna-trials/grades/m88"
        deck = json.loads((grade / "soc_top.antenna-classification.json").read_text())["deck"]
        checks = json.loads((grade / NET_LIST).read_text())["passes"]
        prefix = "u_fabric/g_isram_1rw.u_isram/u_array/"
        rows = repair_table(deck, checks)[2:]
        self.assertEqual(rows, [
            f"| 1 | `{prefix}macro_q[0][6]` | `{prefix}_50_/I0` | Metal3 | 1141.29 | 400 |",
            f"| 1 | `{prefix}macro_q[0][7]` | `{prefix}_49_/I0` | Metal3 | 515.17 | 400 |",
            f"| 2 | `{prefix}macro_q[0][3]` | `{prefix}_53_/I0` | Metal3 | 875.97 | 400 |",
        ])

    def test_paired_read_final_router_matches_reproduce_the_published_grade(self):
        trials = ROUTE_OUT / "antenna-trials"
        grade = trials / "grades/paired-read"
        shard = trials / "rs-20261230T221552Z-f73c1f03-2c047dfa985b53202e7e04d9f9a1a2e5/s00/files/build/fleet"
        filename = "soc_top.antenna-classification.json"
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / filename
            subprocess.run([sys.executable, "-I", str(ANTENNA / "classify.py"), str(grade / "soc_top.antenna-nets.json"),
                            str(shard / "run/soc_top_route_metrics.json"), str(output),
                            "--route-response", str(shard / "place_and_route.response.json")], check=True)
            self.assertEqual(output.read_bytes(), (grade / filename).read_bytes())
            classification = json.loads(output.read_text())

        summary = classification["summary"]
        manifest = json.loads((grade / "manifest.json").read_text())
        self.assertEqual(manifest["classification"], {"file": filename, **summary})
        self.assertEqual(summary["router_overlap"], "observed")
        self.assertEqual(summary["final_router_listing"], "complete")
        prefix = "u_fabric/u_dsram/u_array/macro_q"
        expected = {
            prefix + "[3][15]": (415.54, "gate67799", ["Metal4", "Metal5"]),
            prefix + "[0][25]": (411.49, "gate67153", ["Metal3", "Metal4", "Metal5"]),
            prefix + "[0][7]": (406.29, "gate67634", ["Metal5"]),
        }
        matched = [net for group in classification["deck"] for net in group["final_router_nets"]]
        self.assertCountEqual(matched, list(expected))
        self.assertEqual(sum(not group["final_router_nets"] for group in classification["deck"]), 45)
        gates = {gate["gate_id"]: gate for gate in classification["klt"]}
        self.assertCountEqual([m["net"] for m in summary["final_router_matches"]], list(expected))
        for match in summary["final_router_matches"]:
            net = match["net"]
            ratio, gate_id, layers = expected[net]
            violation, = match["router_violations"]
            self.assertEqual((violation["layer"], violation["ratio"], violation["limit"]), ("Metal2", ratio, 400))
            self.assertEqual((match["deck_layer"], round(match["deck_ratio"], 2)), ("Metal2", ratio))
            self.assertEqual(match["klt_gates_on_net"], [{"gate_id": gate_id, "violating_layers": layers}])
            self.assertEqual(gates[gate_id]["net"], net)
            self.assertEqual([level["layer"] for level in gates[gate_id]["violating_levels"]], layers)

    def test_sized_read_grade_reproduces_its_single_deck_group(self):
        trials = ROUTE_OUT / "antenna-trials"
        grade = trials / "grades/sized-read"
        shard = trials / "rs-20261231T000841Z-56178b27-4f071792f53c281b54d0930220185a02/s00/files/build/fleet"
        filename = "soc_top.antenna-classification.json"
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / filename
            subprocess.run([sys.executable, "-I", str(ANTENNA / "classify.py"), str(grade / "soc_top.antenna-nets.json"),
                            str(shard / "run/soc_top_route_metrics.json"), str(output),
                            "--route-response", str(shard / "place_and_route.response.json")], check=True)
            self.assertEqual(output.read_bytes(), (grade / filename).read_bytes())
            classification = json.loads(output.read_text())

        group, = classification["deck"]
        self.assertEqual((group["rule"], group["layer"], group["items"]), ("ANT.16_ii_ANT.3", "Metal2", 2))
        self.assertEqual(group["final_router_nets"], ["u_fabric/net2065"])
        self.assertEqual(len(classification["klt"]), 48)

    def test_sized_read_comparison_reports_named_corner_setup_slack(self):
        trials = ROUTE_OUT / "antenna-trials"
        corner_name = "ss_125C_3v00"
        groups = (
            "rs-20261230T162714Z-75241539-8b2b497a3d916eafd3cb1f7030eac14d",  # margin 92
            "rs-20261230T221552Z-f73c1f03-2c047dfa985b53202e7e04d9f9a1a2e5",  # paired
            "rs-20261231T000841Z-56178b27-4f071792f53c281b54d0930220185a02",  # sized
        )
        expected = []
        for group in groups:
            path = trials / group / "s00/files/build/fleet/place_and_route.response.json"
            response = json.loads(path.read_text())
            corner, = [c for c in response["corners"] if c["name"] == corner_name]
            expected.append(f"{corner['setup_slack_ns']:.2f}")

        readme = (trials / "README.md").read_text()
        section = readme.split("\n## Larger-receiver route,", 1)[1].split("\n## ", 1)[0]
        row, = [line for line in section.splitlines() if line.startswith(f"| Setup slack at `{corner_name}`")]
        _, _margin85, *published = (cell.strip() for cell in row.strip("|").split("|"))
        self.assertEqual(published, expected)

    def test_sized_margin_grades_clear_the_router_and_the_deck(self):
        trials = ROUTE_OUT / "antenna-trials"
        filename = "soc_top.antenna-classification.json"
        for margin, group, gates in (
                (91, "rs-20261231T022555Z-af99a908-8756e2bdbf91d9c1979c5e79b037e912", 48),
                (93, "rs-20261231T022442Z-68fee8df-b23215aa9d296719aa1803a22dcaf221", 50)):
            with self.subTest(margin=margin), tempfile.TemporaryDirectory() as tmp:
                grade = trials / f"grades/m{margin}-sized"
                shard = trials / group / "s00/files/build/fleet"
                output = Path(tmp) / filename
                subprocess.run([sys.executable, "-I", str(ANTENNA / "classify.py"),
                                str(grade / "soc_top.antenna-nets.json"),
                                str(shard / "run/soc_top_route_metrics.json"), str(output),
                                "--route-response", str(shard / "place_and_route.response.json")], check=True)
                self.assertEqual(output.read_bytes(), (grade / filename).read_bytes())
                classification = json.loads(output.read_text())
                stream = (shard / "soc_top.gds.sha256").read_text().split()[0]
                manifest = json.loads((grade / "manifest.json").read_text())
                self.assertEqual(manifest["stream"]["sha256"], stream)
                self.assertEqual(classification["deck"], [])
                self.assertEqual(classification["summary"]["router"]["antenna__violating__nets"], 0)
                self.assertEqual(len(classification["klt"]), gates)

    def test_final_router_overlap_uses_only_supported_full_names(self):
        named = {"deck_items": 1, "deck": [{
            "rule": "ANT.16_ii_ANT.3", "layer": "Metal2", "ratio": 401.0, "items": 1,
            "candidates": [{"net": "sram/q[1]", "geometry_matches": True},
                           {"net": "sram/q[2]", "geometry_matches": False}],
        }], "klt": []}
        entry = {"net": r"sram/q\[1\]", "instance": "mux", "pin": "I0", "check": "partial_side_area",
                 "layer": "Metal2", "ratio": 401.0, "limit": 400.0}
        entries = [entry, {**entry, "layer": "Metal3"}, {**entry, "net": "sram/q[2]", "pin": "I1"},
                   {**entry, "net": "other/q[1]", "instance": "other/mux"}]
        metrics = {"antenna__violating__nets": 3, "antenna__violating__pins": 3}
        response = {"antenna_violation_count": 3, "antenna_violation_entry_count": 4, "antenna_violations": entries}
        result = classify(named, metrics, response)
        self.assertEqual(result["deck"][0]["final_router_nets"], ["sram/q[1]"])
        match, = result["summary"]["final_router_matches"]
        self.assertEqual([v["layer"] for v in match["router_violations"]], ["Metal2", "Metal3"])
        self.assertEqual(match["klt_gates_on_net"], [])

        partial = classify(named, metrics, {**response, "antenna_violations": entries[:1]})["summary"]
        self.assertEqual((partial["final_router_listing"], partial["router_overlap"]), ("partial", "observed"))
        for unavailable in (None, {**response, "antenna_violations": None, "antenna_violation_entry_count": None}):
            self.assertEqual(classify(named, metrics, unavailable)["summary"]["router_overlap"], "unknown")
        with self.assertRaisesRegex(ValueError, "route metrics"):
            classify(named, {**metrics, "antenna__violating__nets": 2}, response)
        with self.assertRaisesRegex(ValueError, "route metrics"):
            classify(named, {**metrics, "antenna__violating__pins": 4}, response)

    def test_published_trial_evidence(self):
        required = json.loads((ANTENNA / "evidence-files.json").read_text())
        grades = ROUTE_OUT / "antenna-trials/grades"
        # These historical snapshots published only the SoC reports.
        historical = {"base", "m60", "m75", "m85"}
        for grade in sorted(grades.iterdir()):
            if not grade.is_dir() or grade.name in historical:
                continue
            files = json.loads((grade / "manifest.json").read_text())["files"]
            self.assertEqual(set(files), set(required), grade.name)
            for name in required:
                with self.subTest(grade=grade.name, file=name):
                    data = (grade / name).read_bytes()
                    self.assertEqual(len(data), files[name]["bytes"])
                    self.assertEqual(hashlib.sha256(data).hexdigest(), files[name]["sha256"])
                    if name.startswith("controls/") and name.endswith(".erc.json"):
                        source = name.removesuffix(".erc.json") + ".gds"
                        self.assertEqual(json.loads(data)["provenance"]["input"]["content_hash"],
                                         "sha256:" + files[source]["sha256"])

    def test_klt_net_comparison_uses_distinct_supported_names(self):
        def trial(names):
            gates = [{"net": name, "violating_levels": []} for name in names]
            return figures({"deck": [], "klt": gates, "summary": {"router": {}}})

        comparison = report({"reference": trial(["a", "b", "c", None]), "trial": trial(["c", "d", "d"])})
        self.assertIn("| Supported nets | 3 | 2 |", comparison)
        self.assertIn("| Supported nets cleared | 0 | 2 |", comparison)
        self.assertIn("| Supported nets new | 0 | 1 |", comparison)

    def test_retained_deck_ratio_compares_worst_supported_group_on_same_rule_and_layer(self):
        def group(ratio, rule="A", layer="Metal3", association="supported"):
            candidate = {"net": "q[0][7]", "net_candidates": ["q[0][7]"], "association": association}
            return {"rule": rule, "layer": layer, "candidates": [candidate], "ratio": ratio, "items": 1}

        def trial(*groups):
            return figures({"deck": groups, "klt": [], "summary": {"router": {}}})

        reference = trial(group(449.484), group(430))
        higher = trial(group(549.720), group(450))
        other = trial(group(600, layer="Metal2"), group(610, rule="B"), group(620, association="provisional"))
        comparison = report({"ref": reference, "higher": higher, "other": other})
        self.assertIn("| `A` Metal3 `q[0][7]` | 449.484 | 549.720 | — |", comparison)
        self.assertNotIn("Retained deck nets", report({"ref": higher, "lower": reference, "other": other}))

    def test_manifest_publishes_final_counts_without_pin_details(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            layout_out = root / "layout/out"
            out = layout_out / "antenna"
            shutil.copytree(ROUTE_OUT / "antenna", out)
            docs = [out / "README.md", Path(shutil.copy(ROUTE_OUT / "stage-evidence.json", layout_out))]
            published = [path.read_bytes() for path in docs]
            stage_stream(root)
            metrics_path = layout_out / ROUTE_METRICS
            metrics_path.parent.mkdir()
            metrics = {
                **REPAIR_COUNTS,
                "antenna__violating__nets": 1, "antenna__violating__pins": 1,
            }
            metrics_path.write_text(json.dumps(metrics))
            named = json.loads((out / "soc_top.antenna-nets.json").read_text())
            (out / "soc_top.antenna-classification.json").write_text(json.dumps(classify(named, metrics)))

            log = root / "route.log"
            log.write_text(REPAIR_BLOCK + FINAL_BLOCK.replace("Found 0", "Found 1"))
            router = out / NET_LIST
            result = subprocess.run([sys.executable, "-I", str(ANTENNA / "router_nets.py"),
                                     str(log), str(metrics_path), str(router)],
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(router.read_text())["passes"][-1], {
                "repair_pass": None, "of": None, "nets": None, "net_violations": 1, "pin_violations": 1,
            })

            manifest_path = out / "manifest.json"
            manifest_path.unlink()
            result = subprocess.run([sys.executable, str(ANTENNA / "record_manifest.py"), str(out)],
                                    cwd=root, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = manifest_path.read_bytes()
            self.assertEqual(json.loads(manifest)["files"][NET_LIST], {
                "sha256": hashlib.sha256(router.read_bytes()).hexdigest(), "bytes": router.stat().st_size})
            self.assertEqual([path.read_bytes() for path in docs], published)

            # The refresh reads the net list once to check it and once for its
            # digest, and renders the tables from the passes it checked.
            result = subprocess.run([sys.executable, "-c", COUNT_OPENS, NET_LIST, str(ANTENNA / "record_manifest.py"),
                                     str(out), "--update-docs"], cwd=root, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"{NET_LIST}: 2 opens", result.stderr)
            self.assertEqual(manifest_path.read_bytes(), manifest)
            tables = docs[0].read_text()
            self.assertIn("and 1 nets and 1 pins on the final route", tables)
            self.assertIn("No supported deck net appears in the router's pre-repair violation lists.", tables)
            self.assertEqual(json.loads(docs[1].read_text())["antenna"]["router"], metrics)

    def test_manifest_refuses_incomplete_router_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            layout_out = root / "layout/out"
            out = layout_out / "antenna"
            shutil.copytree(ROUTE_OUT / "antenna", out)
            stage_stream(root)
            (layout_out / ROUTE_METRICS).parent.mkdir()
            shutil.copy(ROUTE_OUT / ROUTE_METRICS, layout_out / ROUTE_METRICS)
            outputs = [out / "manifest.json", out / "README.md",
                       Path(shutil.copy(ROUTE_OUT / "stage-evidence.json", layout_out))]
            published = [path.read_bytes() for path in outputs]
            source = json.loads((out / NET_LIST).read_text())
            passes = source["passes"]
            cases = {
                "wrong stage": ([], "ordered repair passes"),
                "final only": (passes[-1:], "ordered repair passes"),
                "out of order": ([passes[1], passes[0], *passes[2:]], "ordered repair passes"),
                "missing final": (passes[:-1], "ordered repair passes"),
                "wrong pass total": ([{**passes[0], "of": 1}, *passes[1:]], "inconsistent repair pass total"),
                "wrong net count": ([{**passes[0], "net_violations": 0}, *passes[1:]], "repair pass 1 reports"),
                "wrong final count": (
                    [*passes[:-1], {**passes[-1], "pin_violations": 1, "nets": None}], "final block reports"),
                "missing net listing": ([{**passes[0], "nets": {}}, *passes[1:]], "repair pass 1 lists"),
                "unavailable repair listing": ([{**passes[0], "nets": None}, *passes[1:]], "invalid net listing"),
            }
            records = {case: ({**source, "passes": states}, error) for case, (states, error) in cases.items()}
            records["wrong schema"] = ({**source, "schema": source["schema"] + "0"}, "unexpected router net list schema")
            for case, (record, error) in records.items():
                (out / NET_LIST).write_text(json.dumps(record))
                for flags in ([], ["--update-docs"]):
                    with self.subTest(case=case, flags=flags):
                        result = subprocess.run([sys.executable, str(ANTENNA / "record_manifest.py"), str(out), *flags],
                                                cwd=root, text=True, capture_output=True)
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertIn("record_manifest: invalid router antenna evidence: ", result.stderr)
                        self.assertIn(error, result.stderr)
                        self.assertEqual([path.read_bytes() for path in outputs], published)

    def test_grading_rejects_missing_or_incomplete_log_before_tool_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            scratch = Path(tmp)
            out = scratch / "out"
            tool = scratch / "uvx"
            tool.write_text("#!/bin/sh\ntouch \"$ANTENNA_TEST_TOOL_MARKER\"\nexit 1\n")
            tool.chmod(0o755)
            marker = scratch / "invoked"
            env = {**os.environ, "PATH": f"{scratch}:{os.environ['PATH']}",
                   "ANTENNA_TEST_TOOL_MARKER": str(marker)}
            final_only = scratch / "final.log"
            final_only.write_text(FINAL_BLOCK)
            unclosed = scratch / "unclosed.log"
            unclosed.write_text(FINAL_BLOCK.removesuffix("===KLT_ANTENNA_VIOLATIONS_END===\n"))
            cases = {
                "omitted": ([], 2, "OUT_DIR ROUTE_LOG"),
                "wrong stage": ([ROUTE_OUT / "route/run_pnr.stderr.txt"], 1, "ordered repair passes"),
                "final only": ([final_only], 1, "ordered repair passes"),
                "unclosed final": ([unclosed], 1, "unterminated antenna block"),
            }
            for case, (args, code, error) in cases.items():
                with self.subTest(case=case):
                    result = subprocess.run(["bash", str(ANTENNA / "run_antenna.sh"), str(out), *args],
                                            text=True, capture_output=True, env=env)
                    self.assertEqual(result.returncode, code, result.stderr)
                    self.assertIn(error, result.stderr)
                    self.assertFalse(marker.exists(), "grading invoked uvx")
                    self.assertFalse((out / NET_LIST).exists())

    def test_published_deck_results(self):
        record = LAYOUT / "out/antenna"
        classification = json.loads((record / "soc_top.antenna-classification.json").read_text())
        markers = read_items(record / "soc_top.pdk-antenna.lyrdb")
        self.assertEqual(sum(item["multiplicity"] for item in markers), classification["summary"]["deck_items"])
        for control, flagged in (("unprotected", True), ("diode", False), ("thin", True), ("no_wire", False)):
            with self.subTest(control=control):
                items = list(read_items(record / "controls" / f"antenna_ctrl_{control}.lyrdb"))
                self.assertEqual(bool(items), flagged)


class RunnerTest(unittest.TestCase):
    """Both runners end to end on a scratch tree, with uvx and klayout stubbed."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = root = self.tmp / "repo"
        shutil.copytree(ANTENNA, root / "layout/antenna", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(LAYOUT / "stored_route.py", root / "layout")
        (root / ".github").mkdir()
        for pin in ("klt-version", "open-pdks-revision"):
            shutil.copy(LAYOUT.parent / ".github" / pin, root / ".github")
        metrics = root / "layout/out" / ROUTE_METRICS
        metrics.parent.mkdir(parents=True)
        metrics.write_text(json.dumps({**REPAIR_COUNTS, "antenna__violating__nets": 0,
                                       "antenna__violating__pins": 0}))
        (root / "layout/out/soc_top.gds").write_text("stream")
        self.log = self.tmp / "route.log"
        self.log.write_text(REPAIR_BLOCK + FINAL_BLOCK)
        tools = self.tmp / "bin"
        tools.mkdir()
        for name in ("uvx", "klayout"):
            (tools / name).write_text(f"#!{sys.executable} -I{TOOL_STUB}")
            (tools / name).chmod(0o755)
        self.calls = self.tmp / "calls"
        self.pdk = self.tmp / "pdk"
        self.env = {**os.environ, "PATH": f"{tools}:{os.environ['PATH']}",
                    "ANTENNA_TEST_CALLS": str(self.calls), "ANTENNA_TEST_PDK": str(self.pdk)}
        self.env.pop("ANTENNA_TEST_FAIL", None)

    def run_script(self, script, *args, fail=None):
        """Run a runner of the scratch tree. Returns its result and the tool calls it made."""
        self.calls.write_text("")
        result = subprocess.run(["bash", str(self.root / "layout/antenna" / script), *map(str, args)],
                                text=True, capture_output=True,
                                env=self.env if fail is None else {**self.env, "ANTENNA_TEST_FAIL": fail})
        return result, [json.loads(line) for line in self.calls.read_text().splitlines()]

    def assert_one_pinned_lookup(self, calls):
        version, revision = ((LAYOUT.parent / ".github" / pin).read_text().strip()
                             for pin in ("klt-version", "open-pdks-revision"))
        pinned = ["uvx", "--from", f"klayout-tools=={version}"]
        self.assertEqual([call for call in calls if call[4:6] == ["pdk", "find"]], [[
            *pinned, "klt", "pdk", "find", "--pdk", "gf180mcuD", "--expect-version", f"open_pdks {revision}",
            "--format", "json"]])
        # Every later call uses that pin and the deck of the root the lookup named.
        deck = f"{self.pdk}/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc"
        for call in calls:
            if call[0] == "klayout":
                self.assertEqual(call[1:4], ["-b", "-r", deck])
            else:
                self.assertEqual(call[:3], pinned)

    def assert_controls(self, directory):
        self.assertEqual(sorted(tree(directory)),
                         sorted(name.removeprefix("controls/") for name in EVIDENCE if name.startswith("controls/")))
        for control, verdict in CONTROL_VERDICTS.items():
            with self.subTest(control=control):
                stem = f"antenna_ctrl_{control}"
                report = json.loads((directory / f"{stem}.erc.json").read_text())
                self.assertEqual(report["provenance"]["input"]["content_hash"],
                                 "sha256:" + sha256(directory / f"{stem}.gds"))
                self.assertEqual((report["status"] == "violations",
                                  bool(list(read_items(directory / f"{stem}.lyrdb")))), verdict)

    def test_full_grade_resolves_the_deck_once_and_publishes_its_manifest(self):
        out = self.tmp / "fresh/out"
        result, calls = self.run_script("run_antenna.sh", out, self.log)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_one_pinned_lookup(calls)
        self.assertEqual(sum(call[0] == "klayout" for call in calls), 5, "the SoC and the four controls")

        # The published record is the 22 files and their manifest: no scratch is left.
        published = tree(out)
        self.assertEqual(sorted(published), sorted([*EVIDENCE, "manifest.json", "controls"]))
        manifest = json.loads(published["manifest.json"])
        self.assertEqual(list(manifest["files"]), EVIDENCE)
        for name, entry in manifest["files"].items():
            self.assertEqual(entry, {"sha256": sha256(out / name), "bytes": len(published[name])}, name)
        stream = sha256(self.root / "layout/out/soc_top.gds")
        self.assertEqual(manifest["stream"]["sha256"], stream)
        graded = json.loads(published["soc_top.klt-erc-antenna.manifest.json"])
        self.assertEqual(graded["provenance"]["input"]["content_hash"], "sha256:" + stream)
        self.assert_controls(out / "controls")

    def test_standalone_controls_resolve_the_deck_once(self):
        supplied = self.tmp / "supplied"
        for args, out in (([supplied], supplied), ([], self.root / "build/antenna/controls")):
            with self.subTest(args=args):
                result, calls = self.run_script("run_controls.sh", *args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assert_one_pinned_lookup(calls)
                self.assertEqual(sum(call[0] == "klayout" for call in calls), 4)
                self.assert_controls(out)

    def test_failed_lookup_or_control_publishes_nothing(self):
        full, controls = self.tmp / "full", self.tmp / "controls"
        for prior in (full / "manifest.json", full / NET_LIST, full / "controls/antenna_ctrl_thin.gds",
                      controls / "antenna_ctrl_thin.gds"):
            prior.parent.mkdir(parents=True, exist_ok=True)
            prior.write_text("prior")
        errors = {"lookup": "", "control erc": "klt erc failed for",
                  "control verdict": "unexpected tool verdict for antenna_ctrl_diode"}
        for script, out, args in (("run_antenna.sh", full, [self.log]), ("run_controls.sh", controls, [])):
            before = tree(out)
            for fail, error in errors.items():
                with self.subTest(script=script, fail=fail):
                    result, calls = self.run_script(script, out, *args, fail=fail)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(error, result.stderr)
                    self.assertNotIn(": ok", result.stdout)
                    self.assert_one_pinned_lookup(calls)
                    # A failed lookup grades nothing. A control fails the full grade after its SoC stage.
                    if fail == "lookup":
                        self.assertEqual(len(calls), 1)
                    else:
                        self.assertEqual(any(call[4:5] == ["layout/antenna/name_nets.py"] for call in calls),
                                         script == "run_antenna.sh")
                    self.assertEqual(tree(out), before, "prior output changed or scratch left behind")


if __name__ == "__main__":
    unittest.main()
