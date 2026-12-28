#!/usr/bin/env python3
"""Prove each #261 mapped adder equal to the pinned ALU sum, with Yosys SAT.

    equiv.py LIBERTY NAME=NETLIST ...

For each NETLIST, its module soc_exp_adder (library cells only) is compared
with the adder expression read out of the pinned, hash-verified cve2_alu.sv,
over every pair of 33-bit inputs and all 34 output bits. The cells take their
Boolean functions from LIBERTY. Each proof has a negative control: the same
netlist with one output bit's driver inverted must fail. Run from the repo
root; prints JSON and exits 1 if any proof or control does not behave.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

SOURCE = "build/cve2/upstream/rtl/cve2_alu.sv"
EXPRESSION = "$unsigned(adder_in_a) + $unsigned(adder_in_b)"


def module(text, name):
    found = re.findall(rf"^module {name} ?\(.*?^endmodule[^\n]*\n", text, re.S | re.M)
    if len(found) != 1:
        sys.exit(f"equiv: expected one module {name}, found {len(found)}")
    return found[0]


def prove(liberty, gate, work):
    """True if Yosys proves gate equal to gold, False if SAT finds a difference."""
    gold = ("module gold(input [32:0] a, input [32:0] b, output [33:0] y);\n"
            f"  wire [32:0] adder_in_a = a, adder_in_b = b;\n  assign y = {EXPRESSION};\n"
            "endmodule\n")
    for name, text in (("gold.v", gold), ("gate.v", gate)):
        with open(os.path.join(work, name), "w") as fh:
            fh.write(text)
    script = (
        f"read_liberty -ignore_miss_func {liberty}; "
        "read_verilog gold.v gate.v; "
        "hierarchy -check; proc; flatten; opt_clean; "
        # No library cell may remain as an unflattened blackbox.
        "select -assert-none soc_exp_adder/t:gf180mcu_* ; "
        "miter -equiv -make_assert -flatten gold soc_exp_adder miter; "
        "hierarchy -top miter; sat -verify -prove-asserts miter"
    )
    run = subprocess.run(["yosys", "-q", "-l", "yosys.log", "-p", script], cwd=work,
                         capture_output=True, text=True)
    log = open(os.path.join(work, "yosys.log")).read()
    if run.returncode == 0 and "SUCCESS!" not in log and "no model found" not in log:
        # -q hides the verdict from stdout; the log carries it.
        sys.exit(f"equiv: yosys exited 0 without a SAT verdict\n{log[-2000:]}")
    if run.returncode == 0:
        return True
    if "proof did fail" in log + run.stderr:
        return False
    sys.exit(f"equiv: yosys failed before a verdict\n{run.stderr}\n{log[-2000:]}")


def main():
    liberty = os.path.abspath(sys.argv[1])
    if f"assign adder_result_ext_o = {EXPRESSION};" not in open(SOURCE).read():
        sys.exit(f"equiv: {SOURCE} does not hold the expected adder expression")
    results, ok = {}, True
    for arg in sys.argv[2:]:
        name, _, path = arg.partition("=")
        gate = module(open(path).read(), "soc_exp_adder")
        # Negative control: invert whatever drives y[17].
        broken = gate.replace("endmodule", "  assign y[17] = ~y17_orig;\nendmodule", 1)
        broken, n = re.subn(r"\.(Z|ZN|S|CO)\(y\[17\]\)", r".\1(y17_orig)", broken)
        if n != 1:
            sys.exit(f"equiv: {name}: cannot plant the negative control")
        broken = broken.replace(");\n", ");\n  wire y17_orig;\n", 1)
        with tempfile.TemporaryDirectory() as work:
            proven = prove(liberty, gate, work)
        with tempfile.TemporaryDirectory() as work:
            caught = not prove(liberty, broken, work)
        results[name] = {"equivalent": proven, "negative_control_rejected": caught,
                         "cells": len(re.findall(r"^\s*gf180mcu_\S+ ", gate, re.M))}
        ok = ok and proven and caught
    print(json.dumps(results, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
