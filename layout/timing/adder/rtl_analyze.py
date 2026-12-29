#!/usr/bin/env python3
"""Collect the #268 results into layout/timing/adder/results/.

    python3 -I layout/timing/adder/rtl_analyze.py

Run from the repo root after rtl_synth.sh, place-and-route and sta_corners.sh
(rtl_run.sh does all of it). Writes results/rtl/, results/rtl-keep/ and
results/rtl_summary.json, and prints the Markdown tables of RTL.md next to the
committed #261 baseline and cell-level figures (results/summary.json).
"""
import json
import os
import sys
from collections import Counter
from functools import cache
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import analyze  # noqa: E402
import equiv  # noqa: E402
import rtl_compare  # noqa: E402

VARIANTS = ["rtl", "rtl-keep"]


def source_net(net, aliases):
    net = net.strip()
    while net in aliases:
        net = aliases[net]
    return net


def output_pins(cells):
    return {net.strip(): (name, pin) for name, (_, pins) in cells.items()
            for pin, net in pins.items() if pin in analyze.OUTPUTS}


def depth(cells, aliases, operands, sums):
    """Longest path from a named operand bit to any of the 34 sum drivers."""
    drivers = output_pins(cells)
    operands = {source_net(net, aliases) for net in operands}
    reached = set()

    @cache
    def at(net):
        if net in operands:
            reached.add(net)
            return 0
        if net in ("1'b0", "1'b1"):
            return None
        if net not in drivers:
            raise ValueError(f"undriven net in the adder cone: {net}")
        name, _ = drivers[net]
        master, pins = cells[name]
        if analyze.family(master) in ("tiel", "tieh"):
            return None
        lengths = [at(source_net(n, aliases)) for p, n in pins.items() if p not in analyze.OUTPUTS]
        longest = max((n for n in lengths if n is not None), default=None)
        return longest + 1 if longest is not None else None

    longest = 0
    for i, net in enumerate(sums):
        length = at(source_net(net, aliases))
        if length is None:
            raise ValueError(f"no operand path to y[{i}]")
        longest = max(longest, length)
    if reached != operands:
        raise ValueError(f"operand bits missing from the sum cone: {sorted(operands - reached)}")
    return longest


def module_depth(path, flat=None):
    """Use mapped output driver pins to locate the same sums after flattening."""
    cells, aliases = analyze.parse_cells(equiv.module(Path(path).read_text(), "soc_exp_adder"))
    sums = [f"y[{i}]" for i in range(34)]
    operands = {f"{port}[{i}]" for port in ("a", "b") for i in range(33)}
    if flat is None:
        return {"cells": len(cells), "longest_path_cells": depth(cells, aliases, operands, sums)}

    # Flattening merges the sum nets with their consumers (e.g. data_addr).
    # The mapped instance/output pin, unlike the wire name, survives CTS.
    drivers = output_pins(cells)
    sum_pins = [drivers[source_net(net, aliases)] for net in sums]
    cells, aliases = analyze.parse_netlist(flat)
    inside = {n: c for n, c in cells.items() if n.startswith(analyze.ADDER)}
    sums = [inside[analyze.ADDER + name][1][pin] for name, pin in sum_pins]
    operands = {rf"\{analyze.ALU}adder_in_{port} [{i}]" for port in ("a", "b") for i in range(33)}
    # Repair buffers can be outside u_adder. Keep them in the walk while
    # excluding the operand-generation and downstream logic of the SoC.
    cone = {n: c for n, c in cells.items()
            if n in inside or analyze.family(c[0]) in ("buf", "clkbuf", "tiel", "tieh")}
    return {"cells": len(inside), "longest_path_cells": depth(cone, aliases, operands, sums),
            "by_cell": dict(sorted(Counter(analyze.family(m) for m, _ in inside.values()).items()))}


def main():
    results = Path(HERE) / "results"
    pdk_root = Path(os.environ.get("PDK_ROOT") or "~/.ciel").expanduser()
    runs = {}
    for v in VARIANTS:
        synth = Path(f"build/timing/synth-adder-{v}")
        build = Path(f"build/timing/adder-{v}")
        mapped = synth / ".klt/synthesize/soc-top/soc_top_synth.v"
        runs[v] = (synth, build, mapped)

    # Validate both variants before publishing any new measurements or deltas.
    try:
        rtl_compare.check_inputs(results, pdk_root)
        rtl_compare.check_sources(Path("synth/soc_top.request.json"), results / "baseline/synth.response.json")
        for v, (synth, build, mapped) in runs.items():
            rtl_compare.check_run(v, results, synth, build, mapped, pdk_root)
            rtl_compare.check_sources(synth / "soc_top.request.json", synth / "response.json")
    except (OSError, KeyError, ValueError) as error:
        sys.exit(f"rtl_analyze: comparison with #261 withheld: {error}")
    before = json.loads((results / "summary.json").read_text())
    summary = {}
    for v, (synth, build, mapped) in runs.items():
        entry = analyze.collect(v, build, synth, results / v)
        entry["mapped_adder"] = module_depth(mapped)
        entry["post_cts_adder"] = module_depth(mapped, f"{build}/flat.v")
        summary[v] = entry
    # The same measure on the #261 cell-level adder, as a check on it: 9 cells.
    summary["cell_level_module"] = module_depth("build/adder/prefix/adder.v")
    with (results / "rtl_summary.json").open("w") as fh:
        json.dump(summary, fh, indent=1)
        fh.write("\n")
    tables(before, summary)


def tables(before, summary):
    s = {"baseline": before["baseline"], "cell-level": before["prefix"],
         "rtl": summary["rtl"], "rtl-keep": summary["rtl-keep"]}
    names = list(s)
    print("| Corner | " + " | ".join(f"`{v}` slack (ns) / path depth" for v in names) + " |")
    print("|---|" + "---:|" * len(names))
    for c in analyze.CORNERS:
        base = s["baseline"]["corners"][c]["worst_setup_slack_ns"]
        row = [f"`{c}`"]
        for v in names:
            d = s[v]["corners"][c]
            slack = d["worst_setup_slack_ns"]
            delta = "" if v == "baseline" else f" ({slack - base:+.2f})"
            row.append(f"{slack:.2f}{delta} / {d['logic_depth']}")
        print("| " + " | ".join(row) + " |")
    print()
    print("| Netlist | Mapped area (µm²) | Δ | Post-CTS area (µm²) | Δ | ALU post-CTS (µm²) |")
    print("|---|---:|---:|---:|---:|---:|")
    base = s["baseline"]
    for v in names:
        e = s[v]
        print(f"| `{v}` | {e['synth_area_um2']:.0f} | {e['synth_area_um2'] - base['synth_area_um2']:+.0f} | "
              f"{e['post_cts_stdcell_um2']:.0f} | "
              f"{e['post_cts_stdcell_um2'] - base['post_cts_stdcell_um2']:+.0f} | {e['post_cts_alu_um2']:.0f} |")
    print()
    for v in VARIANTS:
        e = summary[v]
        c = e["limiting_corner"]
        d = e["corners"][c]
        print(v, e["mapped_adder"], e["post_cts_adder"])
        print(v, c, d["startpoint"], "->", d["endpoint"], json.dumps(d["blocks"]), e["klt_in_flow"])
    print("cell-level module", summary["cell_level_module"])


if __name__ == "__main__":
    main()
