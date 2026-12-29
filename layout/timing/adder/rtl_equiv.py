#!/usr/bin/env python3
"""Prove the plain-RTL prefix adder and its mapped forms equal to a + b (#268).

    rtl_equiv.py LIBERTY

Uses equiv.prove, so the reference is the sum expression read out of the
pinned cve2_alu.sv, over every pair of 33-bit inputs and all 34 output bits.
Proved: prefix_rtl.v as written and with the (* keep *) attributes
(gen_variant.py), and the module soc_exp_adder of each synthesized netlist.
Each proof has negative controls that must fail: y[17] inverted and, for the
RTL, one carry shifted a bit too far in the prefix tree. Run from the repo
root after rtl_synth.sh; prints JSON and exits 1 if anything misbehaves.
"""
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import equiv  # noqa: E402
import gen_variant  # noqa: E402

NETLIST = "build/timing/synth-adder-{}/.klt/synthesize/soc-top/soc_top_synth.v"


def replace_once(text, old, new):
    if text.count(old) != 1:
        sys.exit(f"rtl_equiv: cannot plant a negative control: {old!r}")
    return text.replace(old, new)


def rtl_controls(text):
    inverted = replace_once(text, "assign y = {", "wire [WIDTH:0] sum;\n\tassign y = sum ^ (34'd1 << 17);\n"
                            "\tassign sum = {")
    shifted = replace_once(text, "(g[k] << SPAN)", "(g[k] << (SPAN + 1))")
    return {"y17_inverted": inverted, "carry_shifted_one_bit_too_far": shifted}


def mapped_controls(gate):
    broken, n = re.subn(r"\.(Z|ZN)\(y\[17\]\)", r".\1(y17_orig)", gate)
    if n != 1:
        sys.exit("rtl_equiv: cannot plant a negative control on y[17]")
    broken = broken.replace(");\n", ");\n  wire y17_orig;\n", 1)
    return {"y17_inverted": broken.replace("endmodule", "  assign y[17] = ~y17_orig;\nendmodule", 1)}


def check(liberty, gate, controls):
    def run(text):
        with tempfile.TemporaryDirectory() as work:
            return equiv.prove(liberty, text, work)

    return {"equivalent": run(gate),
            "negative_controls_rejected": {name: not run(text) for name, text in controls.items()}}


def main():
    liberty = os.path.abspath(sys.argv[1])
    if f"assign adder_result_ext_o = {equiv.EXPRESSION};" not in open(equiv.SOURCE).read():
        sys.exit(f"rtl_equiv: {equiv.SOURCE} does not hold the expected adder expression")
    results = {}
    for v in ("rtl", "rtl-keep"):
        source = gen_variant.rtl(v == "rtl-keep")
        results[f"{v} source"] = check(liberty, source, rtl_controls(source))
        gate = equiv.module(open(NETLIST.format(v)).read(), "soc_exp_adder")
        results[f"{v} mapped"] = check(liberty, gate, mapped_controls(gate))
    print(json.dumps(results, indent=1))
    ok = all(r["equivalent"] and all(r["negative_controls_rejected"].values()) for r in results.values())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
