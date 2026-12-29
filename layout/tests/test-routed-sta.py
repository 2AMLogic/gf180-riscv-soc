#!/usr/bin/env python3
"""Tests of layout/timing/routed_sta.py (issue #277); no OpenROAD, no PDK."""
import gzip
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "layout/timing"))
import routed_sta as r
from checkpoint import sha256


def fails(call, text):
    try:
        call()
    except ValueError as error:
        assert text in str(error), error
    else:
        raise AssertionError(f"no failure mentioning {text}")


def test_inputs():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "soc_top.def").write_text("def")
        digest = hashlib.sha256(b"def").hexdigest()
        adopted = {"def": (digest, "soc_top.def", "copy.def")}
        manifest = {"entries": [{"name": f"{r.SHARD}/files/build/fleet/soc_top.def", "sha256": digest}]}

        def run(m=manifest):
            return r.adopted_inputs(tmp, tmp, m, restore=False, adopted=adopted)

        fails(run, "missing committed def")
        (tmp / "copy.def").write_text("other")
        fails(run, "committed def digest mismatch")
        (tmp / "copy.def").write_text("def")
        assert run()["def"] == tmp / "soc_top.def"
        fails(lambda: run({"entries": []}), "0 times")
        fails(lambda: run({"entries": [dict(manifest["entries"][0], sha256="0")]}), "not the adopted def")
        (tmp / "soc_top.def").write_text("changed")
        fails(run, "shard def digest mismatch")
        (tmp / "soc_top.def").unlink()
        fails(run, "missing shard def")


NETS = {
    "clk_i": [("clk_i", "", "INPUT"), ("b/I", "x__clkbuf_1", "INPUT")],
    "clk1": [("b/Z", "x__clkbuf_1", "OUTPUT"), ("f/CLK", "x__dffq_1", "INPUT")],
    "q": [("f/Q", "x__dffq_1", "OUTPUT"), ("m/A[0]", "sram_256x32", "INPUT"),
          ("d/I", "x__antenna", "INPUT")],
    "open": [("f/QN", "x__dffq_1", "OUTPUT")],
}


def nets():
    return {n: {"type": "SIGNAL", "routed": True, "terms": t} for n, t in NETS.items()}


def test_nets_and_coverage():
    groups = r.classify_nets(nets())
    assert groups == {"eligible": {"clk_i", "clk1", "q"}, "clock": {"clk_i", "clk1"},
                      "sram_facing": {"q"}, "antenna_diode": {"q"}}
    found = r.coverage(groups, {"clk_i", "q"})
    assert found["clock"] == {"eligible": 2, "annotated": 1, "missing": ["clk1"]}
    with tempfile.TemporaryDirectory() as tmp:
        spef = Path(tmp) / "a.spef"
        spef.write_text("*NAME_MAP\n*1 a\\[0\\]\n*2 b\n\n*PORTS\n*D_NET *1 0.1\n*CAP\n*RES\n1 x y 2\n*END\n"
                        "*D_NET *2 0.1\n*CAP\n*END\n")
        assert r.spef_nets(spef) == {"a[0]"}


def test_violations():
    data = nets()
    pins = r.pin_index(data)
    block = ("max slew\n\nPin   Limit   Slew   Slack\n------\n"
             "m/A[0]   1.0000   2.5000  -1.5000 (VIOLATED)\n\n"
             "max capacitance\n\nPin Limit Cap Slack\nf/Q  0.1000  0.2000  -0.1000 (VIOLATED)\n")
    slew, cap = r.violations(block, data, pins)
    assert (slew["check"], slew["net"], slew["driver_cell"], slew["pin_cell"], slew["value"], slew["limit"]) == (
        "max_transition", "q", "x__dffq_1", "sram_256x32", 2.5, 1.0)
    assert (cap["check"], cap["value"]) == ("max_capacitance", 0.2)
    assert r.path_nets("  0.1  0.2 ^ f/CLK (x__dffq_1)\n  0.1 v m/A[0] (sram_256x32)\n", pins) == {"clk1", "q"}
    fails(lambda: r.violations("max slew\nodd (VIOLATED)\n", data, pins), "unparsed")


def test_committed_record():
    """The committed record is complete, matches its reports and names the adopted inputs."""
    out = r.OUT
    record = json.loads((out / "record.json").read_text())
    assert record["adopted_sha256"] == {k: v[0] for k, v in r.ADOPTED.items()}
    lock = json.loads((ROOT / "layout/timing/sram-liberty.lock.json").read_text())
    assert {(x["logic"], x["rc"]) for x in record["runs"]} == {
        (c["logic"], n) for c in lock["corners"] for n in r.RC_CORNERS}
    assert len(record["runs"]) == len(lock["corners"]) * len(r.RC_CORNERS)
    for name, digest in record["scripts_sha256"].items():
        assert sha256(ROOT / "layout/timing" / name) == digest, f"{name} changed since the record"
    for corner in record["interconnect"]["corners"].values():
        for group in corner["coverage"].values():
            assert group["annotated"] + len(group["missing"]) == group["eligible"]
    for run in record["runs"]:
        report = out / f"{run['logic']}.{run['rc']}.txt.gz"
        assert sha256(report) == run["report_sha256"]
        _, by_period = r.periods(gzip.decompress(report.read_bytes()).decode())
        for period, block in by_period.items():
            kept = run["periods"][str(period)]["result"]
            parsed = r.parse(block, 8)
            for cls, checks in parsed["paths"].items():
                for check, path in checks.items():
                    assert (path is None) == (kept["paths"][cls][check] is None)
                    if path:
                        assert path["slack_ns"] == kept["paths"][cls][check]["slack_ns"]
    assert sha256(out / "violations.csv.gz") == record["violations_sha256"]
    assert (out / "tables.md").read_text() == r.tables(record, json.loads(r.PRE_ROUTE.read_text()))


if __name__ == "__main__":
    for name, test in sorted(globals().items()):
        if name.startswith("test_"):
            test()
            print(f"ok {name}")
