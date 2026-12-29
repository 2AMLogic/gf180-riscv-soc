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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import analyze  # noqa: E402
import equiv  # noqa: E402

VARIANTS = ["rtl", "rtl-keep"]


def depth(cells, aliases):
    """Longest path, in cells, through the adder's own cells.

    A buffer outside the adder's hierarchy counts only between two adder
    cells: one that only drives an operand into the adder is not part of it.
    """
    driver = {net.strip(): name for name, (_, pins) in cells.items()
              for pin, net in pins.items() if pin in analyze.OUTPUTS}
    inside = {n for n in cells if n.startswith(analyze.ADDER)}
    memo = {}

    def at(net):
        net = net.strip()
        while net in aliases:
            net = aliases[net]
        name = driver.get(net)
        if name is None:
            return 0
        if net not in memo:
            master, pins = cells[name]
            buffer = analyze.family(master) in ("buf", "clkbuf")
            memo[net] = 0
            # Anything else outside the adder is where its operands come from.
            if name in inside or buffer:
                longest = max((at(n) for p, n in pins.items() if p not in analyze.OUTPUTS), default=0)
                if analyze.family(master) not in ("tiel", "tieh") and (name in inside or longest):
                    memo[net] = longest + 1
        return memo[net]

    return max(at(n) for name in inside for p, n in cells[name][1].items() if p in analyze.OUTPUTS)


def module_depth(path):
    """Depth of the module soc_exp_adder of a synthesized (or cell-level) netlist."""
    text = equiv.module(open(path).read(), "soc_exp_adder")
    flat = path + ".adder"
    with open(flat, "w") as fh:
        fh.write(text)
    cells, aliases = analyze.parse_netlist(flat)
    os.remove(flat)
    cells = {analyze.ADDER + n: c for n, c in cells.items()}
    return {"cells": len(cells), "longest_path_cells": depth(cells, aliases)}


def main():
    results = os.path.join(HERE, "results")
    before = json.load(open(os.path.join(results, "summary.json")))
    summary = {}
    for v in VARIANTS:
        synth = f"build/timing/synth-adder-{v}"
        build = f"build/timing/adder-{v}"
        entry = analyze.collect(v, build, synth, os.path.join(results, v))
        entry["mapped_adder"] = module_depth(f"{synth}/.klt/synthesize/soc-top/soc_top_synth.v")
        cells, aliases = analyze.parse_netlist(f"{build}/flat.v")
        inside = [m for n, (m, _) in cells.items() if n.startswith(analyze.ADDER)]
        if not inside:
            sys.exit(f"rtl_analyze: {v}: no cells under {analyze.ADDER}")
        entry["post_cts_adder"] = {
            "cells": len(inside), "longest_path_cells": depth(cells, aliases),
            "by_cell": {k: sum(1 for m in inside if analyze.family(m) == k)
                        for k in sorted({analyze.family(m) for m in inside})}}
        summary[v] = entry
    # The same measure on the #261 cell-level adder, as a check on it: 9 cells.
    summary["cell_level_module"] = module_depth("build/adder/prefix/adder.v")
    with open(os.path.join(results, "rtl_summary.json"), "w") as fh:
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
