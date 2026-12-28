#!/usr/bin/env python3
"""Collect the #267 results from build/timing/ into layout/timing/multcarry/results/.

    python3 -I layout/timing/multcarry/analyze.py

Run from the repo root after synth.sh, pnr.sh and sta_corners.sh. Records each
run as ../adder/analyze.py does, and adds for every netlist the multiplier's
carry depth (mapped and post-CTS), the signal behind each multiplier stage of
the limiting-corner path, and, where the multiply-accumulate has a module of
its own, what is left of it after place-and-route and a proof that its
post-CTS cells still compute the RTL expression. Prints Markdown tables.

Carry depth, one rule for all netlists: the number of standard cells on the
longest path inside cve2_multdiv_fast that starts at a net equal to an
operand, a carry-save tree node or an addend bit of the final adder (or its
complement) and ends at a driver of multdiv_result_o or imd_val_d_o[0].
Buffers count. So it is the final adder's carry and sum logic plus whatever
result muxing follows it.
"""
import importlib.util
import json
import os
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, HERE)
import netsim  # noqa: E402,F401
import trace as mult_trace  # noqa: E402

mac_equiv = load("mac_equiv", os.path.join(HERE, "equiv.py"))
del sys.path[0]  # ../adder has an equiv.py of its own
sys.modules.pop("equiv", None)
alu = load("alu_analyze", os.path.join(HERE, "..", "adder", "analyze.py"))

VARIANTS = ["baseline", "prefix", "boundary", "both"]
MULTDIV = mult_trace.MULTDIV
MAC_SCOPE = "gen_mult_fast.u_mac"
MAC = MULTDIV + MAC_SCOPE + "/"
LIBERTY = alu.LIBERTY
TREE = "build/multcarry/both/mac.v"


def is_buffer(master):
    """Non-inverting single-input cells, the delay cells included."""
    return alu.family(master) in ("buf", "clkbuf", "dlya", "dlyb", "dlyc", "dlyd")


def longest(start, inputs, ends):
    """Cells on the longest path from a start cell's output to an end cell's.

    start(cell) ends the walk at 0; inputs(cell) lists the driving cells."""
    memo = {}
    stack = list(ends)
    while stack:
        cell = stack[-1]
        if cell in memo:
            stack.pop()
            continue
        if start(cell):
            memo[cell] = 0
            continue
        drivers = inputs(cell)
        missing = [d for d in drivers if d not in memo]
        if missing:
            stack.extend(missing)
            continue
        reached = [memo[d] for d in drivers if memo[d] is not None]
        memo[cell] = 1 + max(reached) if reached else None
    return max(memo[c] for c in ends if memo[c] is not None)


def outputs(master, pins):
    """The nets a cell drives. `S` is the sum of an adder cell but the select
    input of a mux, so ../adder/analyze.py's pin list cannot be used as it is."""
    names = ("Z", "ZN", "CO", "Q") + (("S",) if alu.family(master) in ("addf", "addh") else ())
    return {p: n for p, n in pins.items() if p in names}


class Flat:
    """The post-CTS netlist: who drives each net."""

    def __init__(self, path):
        self.cells, self.aliases = alu.parse_netlist(path)
        self.driver = {net.strip(): name for name, (master, pins) in self.cells.items()
                       for net in outputs(master, pins).values()}

    def canon(self, net):
        net = net.strip()
        while net in self.aliases:
            net = self.aliases[net].strip()
        return net

    def drivers(self, name):
        master, pins = self.cells[name]
        out = outputs(master, pins)
        nets = [self.canon(n) for p, n in pins.items() if p not in out]
        return [self.driver[n] for n in nets if n in self.driver]

    def output(self, name):
        return next(iter(outputs(*self.cells[name]).values()))


def depths(traced, flat):
    md = traced.md
    cells = traced.cells
    driver = {}
    for name in cells:
        driver[traced.output(name)] = name

    def mapped_inputs(name):
        cell = cells[name]
        if "__dff" in cell["type"]:
            return []
        return [driver[b[0]] for p, b in cell["connections"].items()
                if cell["port_directions"][p] == "input" and b[0] in driver]

    ends = sorted({driver[b] for port, lo in (("multdiv_result_o", 0), ("imd_val_d_o", 34))
                   for b in md["ports"][port]["bits"][lo:lo + 34] if b in driver})
    mapped = longest(lambda c: traced.is_addend(c), mapped_inputs, ends)

    def inside(name):
        return name.startswith(MULTDIV) and name[len(MULTDIV):] in cells

    def flat_inputs(name):
        master, _ = flat.cells[name]
        if "__dff" in master or not (inside(name) or is_buffer(master)):
            return []
        return flat.drivers(name)

    missing = [e for e in ends if MULTDIV + e not in flat.cells]
    if missing:
        sys.exit(f"analyze: {len(missing)} mapped result drivers are gone after CTS")
    routed = longest(lambda c: inside(c) and traced.is_addend(c[len(MULTDIV):]),
                     flat_inputs, [MULTDIV + e for e in ends])
    return {"mapped": mapped, "post_cts": routed}


def mac_cone(variant, traced, flat, netlist):
    """What is left of u_mac after CTS, and a proof of its post-CTS cells."""
    inside = {n: c for n, c in flat.cells.items() if n.startswith(MAC)}
    mapped = {MULTDIV + n: c for n, c in traced.cells.items() if n.startswith(MAC_SCOPE + "/")}
    kinds = lambda masters: dict(sorted(Counter(alu.family(m) for m in masters).items()))
    entry = {
        "cells_synthesized": len(mapped),
        "cells_post_cts": len(inside),
        "removed_by_cell": kinds(mapped[n]["type"] for n in set(mapped) - set(inside)),
        "changed_cell": dict(sorted(Counter(
            f"{alu.family(c['type'])} -> {alu.family(inside[n][0])}" for n, c in mapped.items()
            if n in inside and alu.family(inside[n][0]) != alu.family(c["type"])).items())),
        "instances_added_by_cell": kinds(inside[n][0] for n in set(inside) - set(mapped)),
    }

    # The port bits, followed from their drivers outside u_mac to the nets of
    # the post-CTS netlist: buffers are looked through.
    def root(net):
        net = flat.canon(net)
        while net in flat.driver and flat.driver[net] not in inside \
                and is_buffer(flat.cells[flat.driver[net]][0]):
            net = flat.canon(flat.cells[flat.driver[net]][1]["I"])
        return net

    md = traced.md
    drivers = {traced.output(n): n for n in traced.cells}
    # Ports of the soc_exp_mac instance, as nets of the flattened mapped module.
    bits = {p: md["netnames"][f"{MAC_SCOPE}.{p}"]["bits"] for p in mac_equiv.INPUTS + ("y",)}
    source = {}
    for port in mac_equiv.INPUTS:
        for i, bit in enumerate(bits[port]):
            if bit in ("0", "1"):
                continue
            if bit not in drivers:
                sys.exit(f"analyze: {variant}: no cell drives u_mac.{port}[{i}]")
            out = flat.output(MULTDIV + drivers[bit])
            source[root(out)] = f"{port}[{i}]"

    names = {}

    def ref(net):
        net = root(net)
        if net in source:
            return source[net]
        return names.setdefault(net, f"n{len(names)}")

    lines = []
    for k, (master, pins) in enumerate(inside.values()):
        conns = ", ".join(f".{p}({ref(n)})" for p, n in pins.items())
        lines.append(f"  {master} i{k} ({conns});")
    for i, bit in enumerate(bits["y"]):
        if bit in ("0", "1"):
            lines.append(f"  assign y[{i}] = 1'b{bit};")
            continue
        out = flat.output(MULTDIV + drivers[bit])
        lines.append(f"  assign y[{i}] = {ref(out)};")
    gate = ("module soc_exp_mac (sign_a, mult_op_a, sign_b, mult_op_b, accum, y);\n"
            "  input wire sign_a, sign_b;\n  input wire [15:0] mult_op_a, mult_op_b;\n"
            "  input wire [33:0] accum;\n  output wire [34:0] y;\n"
            + "".join(f"  wire {n};\n" for n in names.values()) + "\n".join(lines) + "\nendmodule\n")
    with tempfile.TemporaryDirectory() as work:
        proven, verdict = mac_equiv.check(LIBERTY, gate, work)
    if not proven:
        sys.exit(f"analyze: {variant}: the post-CTS multiply-accumulate is not equivalent: {verdict}")
    entry["post_cts_cone_equivalent"] = True

    # The final prefix adder (buffers place-and-route named inside it included), where the netlist has one.
    adder = [n for n in inside if "/" in n[len(MAC):]]
    if adder:
        prefix = adder[0].rsplit("/", 1)[0] + "/"
        cone = {n for n in inside if n.startswith(prefix)}
        def adder_inputs(name):
            """Drivers inside the adder, or buffers that lead back into it."""
            out = []
            for d in flat.drivers(name):
                e = d
                while e not in cone and is_buffer(flat.cells[e][0]) and flat.drivers(e):
                    e = flat.drivers(e)[0]
                if e in cone:
                    out.append(d)
            return out

        memo = {}

        def depth(name):
            """Cells from an adder operand to this cell's output."""
            if name not in memo:
                memo[name] = 1 + max((depth(d) for d in adder_inputs(name)), default=0)
            return memo[name]

        ends = [n for n in cone if n.rsplit("/", 1)[1].startswith("u_s")]
        masters = [inside[n][0] for n in cone]
        entry["final_adder"] = {
            "cells_synthesized": sum(1 for n in mapped if n.startswith(prefix)),
            "cells_post_cts": len(cone), "by_cell": kinds(masters),
            "longest_path_cells": max(depth(n) for n in ends),
        }
    return entry


def main():
    results = os.path.join(HERE, "results")
    os.makedirs(results, exist_ok=True)
    summary = {}
    for v in VARIANTS:
        build, synth = f"build/timing/mult-{v}", f"build/timing/synth-mult-{v}"
        out = os.path.join(results, v)
        entry = alu.collect(v, build, synth, out)
        netlist = f"{synth}/.klt/synthesize/soc-top/soc_top_synth.v"
        flat = Flat(f"{build}/flat.v")
        traced = mult_trace.Trace(LIBERTY, netlist, TREE)
        entry["carry_depth"] = depths(traced, flat)
        multdiv = 0.0
        for line in open(f"{build}/cells.tsv"):
            name, master, value = line.rstrip("\n").split("\t")
            if name.replace("\\", "").startswith(MULTDIV) and alu.kind(master) not in alu.PHYSICAL \
                    and alu.family(master) not in alu.PHYSICAL:
                multdiv += float(value)
        entry["post_cts_multdiv_um2"] = round(multdiv, 1)
        limiting = entry["limiting_corner"]
        path = os.path.join(out, f"worst_path_{limiting}.json")
        with open(path) as fh:
            stages = traced.path(json.load(fh))
        with open(path, "w") as fh:
            json.dump(stages, fh, indent=1)
            fh.write("\n")
        if v != "baseline":
            entry["alu_adder_cone"] = alu.cone("prefix", f"{build}/flat.v")
        if v in ("boundary", "both"):
            entry["mac"] = mac_cone(v, traced, flat, netlist)
        summary[v] = entry
    with open(os.path.join(results, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
        fh.write("\n")
    tables(summary)


def tables(s):
    ref = s["prefix"]["corners"]
    print("| Corner | " + " | ".join(
        f"`{v}` slack (ns) | depth" + (" | Δ vs prefix (ns)" if v in ("boundary", "both") else "")
        for v in VARIANTS) + " |")
    print("|---|" + "---:|" * 10)
    for c in alu.CORNERS:
        row = [f"`{c}`"]
        for v in VARIANTS:
            d = s[v]["corners"][c]
            row += [f"{d['worst_setup_slack_ns']:.2f}", str(d["logic_depth"])]
            if v in ("boundary", "both"):
                row.append(f"{d['worst_setup_slack_ns'] - ref[c]['worst_setup_slack_ns']:+.2f}")
        print("| " + " | ".join(row) + " |")
    print()
    for v in VARIANTS:
        e, p = s[v], s["prefix"]
        c = e["limiting_corner"]
        d = e["corners"][c]
        print(f"| `{v}` | {e['synth_area_um2']:.0f} | {e['synth_area_um2'] - p['synth_area_um2']:+.0f} | "
              f"{e['post_cts_stdcell_um2']:.0f} | {e['post_cts_stdcell_um2'] - p['post_cts_stdcell_um2']:+.0f} | "
              f"{e['post_cts_multdiv_um2']:.0f} | {e['netlist_sha256'][:8]} |")
        print(v, c, d["startpoint"], "->", d["endpoint"], d["logic_depth"], json.dumps(d["blocks"]))
        print(v, e["carry_depth"], e.get("mac"), e.get("alu_adder_cone"), e["klt_in_flow"])


if __name__ == "__main__":
    main()
