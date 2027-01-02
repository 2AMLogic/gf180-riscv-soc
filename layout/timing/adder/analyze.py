#!/usr/bin/env python3
"""Collect the #261 results from build/timing/ into layout/timing/adder/results/.

    python3 -I layout/timing/adder/analyze.py

Run from the repo root after synth.sh, pnr.sh and sta_corners.sh. For each
netlist it copies the requests, responses and per-corner STA summaries, and
writes summary.json: slack per corner, standard-cell area, worst-path depth
and blocks, and for the two variants what is left of the adder in the post-CTS
netlist. It also proves that post-CTS adder cone equal to the pinned ALU sum
(equiv.py). Prints the Markdown tables of README.md.
"""
import json
import os
import re
import shutil
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import equiv  # noqa: E402
import parse_sta  # noqa: E402

VARIANTS = ["baseline", "prefix", "fulladder"]
CORNERS = ["ss_n40C_3v00", "ss_125C_3v00", "tt_025C_3v30", "ff_n40C_3v60", "ff_125C_3v60"]
LIB = "gf180mcu_fd_sc_mcu7t5v0__"
ALU = "u_core/u_cve2_core/ex_block_i/alu_i/"
ADDER = ALU + "u_adder/"
PHYSICAL = ("endcap", "filltie", "fill", "antenna")
OUTPUTS = ("Z", "ZN", "S", "CO", "Q")
LIBERTY = os.path.join(os.environ.get("PDK_ROOT") or os.path.expanduser("~/.ciel"),
                       f"gf180mcuD/libs.ref/{LIB[:-2]}/lib/{LIB}ss_125C_3v00.lib")


def kind(master):
    return master.replace(LIB, "")


def family(master):
    return kind(master).rsplit("_", 1)[0]


def parse_netlist(path):
    """{instance: (master, {pin: net})} and the assign aliases of a flat netlist."""
    with open(path) as fh:
        return parse_cells(fh.read())


def parse_cells(text):
    token = r"(?:\\\S+ (?:\[\d+\])?|[A-Za-z_][\w$]*(?:\[\d+\])?|1'b[01])"
    cells = {}
    for mark in re.finditer(rf"^\s*({LIB}\w+)\s+({token})\s*\((.*?)\);", text, re.S | re.M):
        master, name, body = mark.groups()
        pins = {p: n.strip() + (" " if n.startswith("\\") else "")
                for p, n in re.findall(rf"\.(\w+)\(\s*({token})\s*\)", body)}
        cells[name.lstrip("\\").strip()] = (master, pins)
    aliases = {lhs.strip(): rhs.strip() for lhs, rhs in
               re.findall(rf"^\s*assign\s+({token})\s*=\s*({token});", text, re.M)}
    return cells, {k: v for k, v in aliases.items()}


def cone(variant, path):
    """The adder of a variant in the post-CTS netlist: cells, depth, proof."""
    cells, aliases = parse_netlist(path)
    inside = {n: c for n, c in cells.items() if n.startswith(ADDER)}
    driver = {net.strip(): name for name, (_, pins) in cells.items()
              for pin, net in pins.items() if pin in OUTPUTS}

    def root(net):
        """Follow a net back through assigns and buffers outside the adder."""
        net = net.strip()
        while True:
            if net in aliases:
                net = aliases[net]
                continue
            name = driver.get(net)
            if name and name not in inside and family(cells[name][0]) in ("buf", "clkbuf"):
                net = cells[name][1]["I"].strip()
                continue
            return net

    bit = {}  # root of an input net -> a[i] or b[i]
    carry = None
    for i in range(33):
        if variant == "prefix":
            pins = inside[f"{ADDER}u_x{i}"][1]
            operands = [root(pins["A1"]), root(pins["A2"])]
        else:
            pins = inside[f"{ADDER}u_fa{i}"][1]
            operands = [root(pins[p]) for p in ("A", "B", "CI")]
            if i:
                operands.remove(carry)
            else:  # carry in of bit 0 is the tie cell
                operands = [n for n in operands if driver.get(n) not in inside]
            carry = inside[f"{ADDER}u_fa{i}"][1]["CO"].strip()
        if len(operands) != 2:
            sys.exit(f"analyze: {variant}: bit {i} has operands {operands}")
        # A sum does not change when a[i] and b[i] trade places.
        bit[operands[0]], bit[operands[1]] = f"a[{i}]", f"b[{i}]"

    def out_net(i):
        if variant == "prefix":
            name = f"{ADDER}u_s{i}" if i < 33 else f"{ADDER}u_cout"
            pins = inside[name][1]
            return pins.get("Z", pins.get("ZN")).strip()
        return inside[f"{ADDER}u_fa{min(i, 32)}"][1]["S" if i < 33 else "CO"].strip()

    # Internal nets get fresh names; input nets become a[i] / b[i].
    names = {}

    def ref(net):
        net = root(net)
        if net in bit:
            return bit[net]
        return names.setdefault(net, f"n{len(names)}")

    lines = []
    for k, (master, pins) in enumerate(inside.values()):
        conns = ", ".join(f".{p}({ref(n)})" for p, n in pins.items())
        lines.append(f"  {master} i{k} ({conns});")
    lines += [f"  assign y[{i}] = {ref(out_net(i))};" for i in range(34)]
    gate = ("module soc_exp_adder (a, b, y);\n  input wire [32:0] a, b;\n  output wire [33:0] y;\n"
            + "".join(f"  wire {n};\n" for n in names.values()) + "\n".join(lines) + "\nendmodule\n")
    with tempfile.TemporaryDirectory() as work:
        if not equiv.prove(LIBERTY, gate, work):
            sys.exit(f"analyze: {variant}: the post-CTS adder cone is not equivalent")

    memo = {}
    used = set()

    def depth(net):
        """Cells on the longest path from an adder operand to this net."""
        net = net.strip()
        while net in aliases:
            net = aliases[net]
        if net in bit or net not in driver:
            return 0
        if net not in memo:
            name = driver[net]
            master, pins = cells[name]
            if family(master) in ("tiel", "tieh"):
                memo[net] = 0
            elif name in inside or family(master) in ("buf", "clkbuf"):
                used.add(name)
                memo[net] = 1 + max(depth(n) for p, n in pins.items() if p not in OUTPUTS)
            else:
                memo[net] = 0
        return memo[net]

    longest = max(depth(out_net(i)) for i in range(34))
    return {
        "instances_under_u_adder": len(inside),
        "by_cell": dict(sorted(Counter(family(m) for m, _ in inside.values()).items())),
        "addf_cells": {kind(m): n for m, n in Counter(
            m for m, _ in inside.values() if "__addf_" in m).items()},
        "buffers_inside_the_cone": sum(1 for n in used if n not in inside),
        "longest_path_cells": longest,
        "post_cts_cone_equivalent": True,
    }


def block_of(instance):
    for prefix, label in ((ADDER, "ALU adder"), (ALU, "ALU, not under u_adder"),
                          ("u_core/u_cve2_core/ex_block_i/", "multiplier/divider")):
        if instance.startswith(prefix):
            return label
    parts = instance.split("/")
    if instance.startswith("u_core/u_cve2_core/") and len(parts) > 3:
        return parts[2]
    if instance.startswith("u_fabric/") and len(parts) > 2:
        return "/".join(parts[:2])
    return "buffers inserted by place-and-route"


def worst_path(report):
    """Stages of the worst propagated-clock path of a sta_probe.tcl report."""
    lines = next(parse_sta.split_paths(parse_sta.sections(open(report).read())["PROP_PATHS"]))
    start = lines[0].split()[1]
    rows, seen = [], False
    for line in lines:
        row = parse_sta.pin_line(line)
        if not row:
            if seen and "data arrival time" in line:
                break
            continue
        if row["pin"] == f"{start}/CLK":
            seen = True
        elif seen and row["kind"] == "cell":
            instance = row["pin"].rsplit("/", 1)[0]
            if instance != start:
                rows.append({"instance": instance, "cell": kind(row["master"]),
                             "delay_ns": row["delay"], "block": block_of(instance)})
    return rows


def area(path):
    total, adder, alu = 0.0, 0.0, 0.0
    for line in open(path):
        name, master, value = line.rstrip("\n").split("\t")
        if family(master) in PHYSICAL or kind(master) in PHYSICAL:
            continue
        name = name.replace("\\", "")
        total += float(value)
        alu += float(value) if name.startswith(ALU) else 0.0
        adder += float(value) if name.startswith(ADDER) else 0.0
    return {"post_cts_stdcell_um2": round(total, 1), "post_cts_alu_um2": round(alu, 1),
            "post_cts_adder_um2": round(adder, 1) if adder else None}


def collect(v, build, synth, out):
    """Copy one run's records to `out` and summarise it (also used by #267)."""
    os.makedirs(os.path.join(out, "sta"), exist_ok=True)
    for src, dst in ((f"{synth}/soc_top.request.json", "synth.request.json"),
                     (f"{build}/request.json", "pnr.request.json"),
                     (f"{build}/out/soc_top_cts_metrics.json", "soc_top_cts_metrics.json"),
                     (f"{synth}/response.json", "synth.response.json"),
                     (f"{build}/response.json", "pnr.response.json")):
        shutil.copyfile(src, os.path.join(out, dst))
    synthesis = json.load(open(f"{synth}/response.json"))
    pnr = json.load(open(f"{build}/response.json"))
    if pnr["status"] != "ok":
        sys.exit(f"analyze: {v}: place-and-route status {pnr['status']}")
    entry = {
        "netlist_sha256": synthesis["netlist_sha256"],
        "synth_area_um2": synthesis["area_um2"],
        **area(f"{build}/cells.tsv"),
        "klt_in_flow": {k: pnr[k] for k in (
            "worst_slack_ns", "total_negative_slack_ns", "setup_violation_count",
            "nominal_hold_slack_ns")},
        "corners": {},
    }
    stages_by_corner = {}  # each corner's checked stages; the limiting one is published
    for corner in CORNERS:
        sta = json.load(open(f"{build}/sta/{corner}.json"))
        sta["header"]["odb"] = f"{build}/out/soc_top_cts.odb (not committed)"
        sta["header"]["liberty"] = f"$PDK_ROOT/gf180mcuD/libs.ref/{LIB[:-2]}/lib/{LIB}{corner}.lib"
        with open(os.path.join(out, "sta", f"{corner}.json"), "w") as fh:
            json.dump(sta, fh, indent=1)
            fh.write("\n")
        path = sta["paths"][0]
        stages = stages_by_corner[corner] = worst_path(f"{build}/sta/{corner}.txt")
        if len(stages) != path["logic_depth"]:
            sys.exit(f"analyze: {v} {corner}: {len(stages)} stages, depth {path['logic_depth']}")
        blocks = {}
        for stage in stages:
            b = blocks.setdefault(stage["block"], {"cells": 0, "delay_ns": 0.0})
            b["cells"] += 1
            b["delay_ns"] = round(b["delay_ns"] + stage["delay_ns"], 4)
        entry["corners"][corner] = {
            "worst_setup_slack_ns": sta["propagated"]["worst_setup_slack_ns"],
            "ideal_clock_slack_ns": sta["ideal"]["worst_setup_slack_ns"],
            "setup_violating_endpoints": sta["setup_violating_endpoints"],
            "startpoint": path["startpoint"], "endpoint": path["endpoint"],
            "logic_depth": path["logic_depth"], "blocks": blocks,
        }
    worst = min(entry["corners"], key=lambda c: entry["corners"][c]["worst_setup_slack_ns"])
    entry["limiting_corner"] = worst
    with open(os.path.join(out, f"worst_path_{worst}.json"), "w") as fh:
        json.dump(stages_by_corner[worst], fh, indent=1)
        fh.write("\n")
    return entry


def main():
    results = os.path.join(HERE, "results")
    summary = {}
    for v in VARIANTS:
        build, out = f"build/timing/adder-{v}", os.path.join(results, v)
        entry = collect(v, build, f"build/timing/synth-adder-{v}", out)
        if v != "baseline":
            entry["adder_cone"] = cone(v, f"{build}/flat.v")
        summary[v] = entry
    with open(os.path.join(results, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
        fh.write("\n")
    tables(summary)


def tables(s):
    base = s["baseline"]
    print("| Corner | " + " | ".join(f"`{v}` slack (ns) | depth" if v == "baseline" else
                                     f"`{v}` slack (ns) | Δ | depth" for v in VARIANTS) + " |")
    print("|---|" + "---:|" * 8)
    for c in CORNERS:
        row = [f"`{c}`"]
        for v in VARIANTS:
            d = s[v]["corners"][c]
            row.append(f"{d['worst_setup_slack_ns']:.2f}")
            if v != "baseline":
                row.append(f"{d['worst_setup_slack_ns'] - base['corners'][c]['worst_setup_slack_ns']:+.2f}")
            row.append(str(d["logic_depth"]))
        print("| " + " | ".join(row) + " |")
    print()
    print("| Netlist | Synthesis area (µm²) | Δ | Post-CTS std-cell area (µm²) | Δ | ALU post-CTS (µm²) |")
    print("|---|---:|---:|---:|---:|---:|")
    for v in VARIANTS:
        e = s[v]
        print(f"| `{v}` | {e['synth_area_um2']:.0f} | {e['synth_area_um2'] - base['synth_area_um2']:+.0f} | "
              f"{e['post_cts_stdcell_um2']:.0f} | {e['post_cts_stdcell_um2'] - base['post_cts_stdcell_um2']:+.0f} | "
              f"{e['post_cts_alu_um2']:.0f} |")
    print()
    for v in VARIANTS:
        e = s[v]
        c = e["limiting_corner"]
        d = e["corners"][c]
        print(v, c, d["startpoint"], "->", d["endpoint"], json.dumps(d["blocks"]))
        print(v, e.get("adder_cone"), e["klt_in_flow"])


if __name__ == "__main__":
    main()
