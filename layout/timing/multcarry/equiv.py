#!/usr/bin/env python3
"""Prove each #267 mapped multiply-accumulate equal to the pinned expression.

    equiv.py LIBERTY NAME=NETLIST ...

For each NETLIST, its modules soc_exp_mac (and soc_exp_mac_adder) are compared
with the `mac_res_signed` expression of the pinned, hash-verified
cve2_multdiv_fast.sv, over every value of the two signs, the two 16-bit
operands and the 34-bit accumulator, and all 35 bits of the sum (34 are used).
The cells take their Boolean functions from LIBERTY. The proof is ABC's
SAT-sweeping `&cec` on a Yosys miter. The negative control inverts the driver
of sum bit 17: the same check must fail, and Yosys SAT must give operand
values on which the two differ. Run from the repo root; prints JSON and exits
1 if any proof or control does not behave.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

SOURCE = "build/cve2/upstream/rtl/cve2_multdiv_fast.sv"
EXPRESSION = "$signed({sign_a, mult_op_a}) * $signed({sign_b, mult_op_b}) + $signed(accum)"
INPUTS = ("sign_a", "mult_op_a", "sign_b", "mult_op_b", "accum")
CORRUPT_BIT = 17
GOLD = f"""module gold(input sign_a, input [15:0] mult_op_a, input sign_b, input [15:0] mult_op_b,
            input [33:0] accum, output [34:0] y);
  wire signed [34:0] mac_res_signed =
      {EXPRESSION};
  assign y = mac_res_signed;
endmodule
"""


def modules(text):
    found = re.findall(r"^module soc_exp_mac(?:_adder)? ?\(.*?^endmodule[^\n]*\n", text, re.S | re.M)
    if not found:
        sys.exit("equiv: no module soc_exp_mac")
    return "".join(found)


def corrupt(gate):
    """The netlist with sum bit 17 inverted inside soc_exp_mac."""
    head = re.search(r"^module soc_exp_mac ?\(.*?^endmodule", gate, re.S | re.M).group(0)
    broken = head.replace("endmodule", f"  assign y[{CORRUPT_BIT}] = ~y_orig;\n  wire y_orig;\nendmodule")
    if f"y[{CORRUPT_BIT}]" not in head.replace(f"  assign y[{CORRUPT_BIT}] = ~y_orig;", ""):
        # The adder's whole y bus is connected to y: break it at the adder.
        broken, n = re.subn(r"\.y\(y\)", ".y({y_hi, y_mid, y[16:0]})", head)
        if n != 1:
            sys.exit("equiv: cannot plant the negative control")
        broken = broken.replace(
            "endmodule", "  wire [16:0] y_hi;\n  wire y_mid;\n"
            "  assign y[34:18] = y_hi;\n  assign y[17] = ~y_mid;\nendmodule")
    else:
        broken, n = re.subn(rf"\.(Z|ZN|S|CO)\(y\[{CORRUPT_BIT}\]\)", r".\1(y_orig)", broken)
        if n != 1:
            sys.exit("equiv: cannot plant the negative control")
    return gate.replace(head, broken)


def run(command, work):
    done = subprocess.run(command, cwd=work, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"equiv: {command[0]} failed\n{done.stdout[-2000:]}{done.stderr[-2000:]}")
    return done.stdout


def check(liberty, gate, work):
    """(proven equal by &cec, ABC's verdict line); leaves miter.il in work."""
    for name, text in (("gold.v", GOLD), ("gate.v", gate)):
        with open(os.path.join(work, name), "w") as fh:
            fh.write(text)
    run(["yosys", "-q", "-p",
         f"read_liberty -ignore_miss_func {liberty}; read_verilog gold.v gate.v; "
         "hierarchy -check; proc; flatten; synth -run coarse:fine; maccmap; techmap; opt_clean; "
         # No library cell may remain as an unflattened blackbox.
         "select -assert-none soc_exp_mac/t:gf180mcu_*; "
         "miter -equiv -flatten gold soc_exp_mac miter; hierarchy -top miter; "
         "techmap; opt_clean; write_rtlil miter.il; aigmap; opt_clean; "
         "write_aiger miter.aig"], work)
    log = run(["yosys-abc", "-c", "read_aiger miter.aig; &get; &cec -m"], work)
    verdict = [line for line in log.splitlines() if "equivalent" in line.lower()]
    if len(verdict) != 1 or "UNDECIDED" in verdict[0].upper():
        sys.exit(f"equiv: no verdict from &cec\n{log[-2000:]}")
    line = re.sub(r"\s*Time =.*", "", verdict[0]).strip()
    return "NOT EQUIVALENT" not in line.upper(), line


def counterexample(work):
    """Operand values on which the miter in work fires, and both sums."""
    run(["yosys", "-q", "-p",
         "read_rtlil miter.il; sat -set trigger 1 -show-inputs -dump_json cex.json miter"], work)
    with open(os.path.join(work, "cex.json")) as fh:
        signals = json.load(fh)["signal"]
    found = {}
    for s in signals:
        name = s["name"].removeprefix("in_")
        if name in INPUTS:
            wave = s["data"][0] if "data" in s else s["wave"][0]
            found[name] = f"0x{int(wave, 2):x}"
    if sorted(found) != sorted(INPUTS):
        sys.exit(f"equiv: no counterexample: {signals}")

    def signed(value, sign, width):
        return value - (sign << width)

    v = {k: int(x, 16) for k, x in found.items()}
    expected = (signed(v["mult_op_a"], v["sign_a"], 16) * signed(v["mult_op_b"], v["sign_b"], 16)
                + signed(v["accum"], v["accum"] >> 33, 34)) % (1 << 35)
    found["expected_sum"] = f"0x{expected:x}"
    found["corrupted_sum"] = f"0x{expected ^ (1 << CORRUPT_BIT):x}"
    return found


def main():
    liberty = os.path.abspath(sys.argv[1])
    if " ".join(EXPRESSION.split()) not in " ".join(open(SOURCE).read().split()):
        sys.exit(f"equiv: {SOURCE} does not hold the expected expression")
    results, ok = {}, True
    for arg in sys.argv[2:]:
        name, _, path = arg.partition("=")
        gate = modules(open(path).read())
        with tempfile.TemporaryDirectory() as work:
            proven, verdict = check(liberty, gate, work)
        with tempfile.TemporaryDirectory() as work:
            passed, control = check(liberty, corrupt(gate), work)
            example = None if passed else counterexample(work)
        results[name] = {
            "equivalent": proven, "cec": verdict,
            "negative_control": {"corrupted_bit": CORRUPT_BIT, "rejected": not passed,
                                 "cec": control, "counterexample": example},
            "cells": len(re.findall(r"^\s*gf180mcu_\S+ ", gate, re.M)),
        }
        ok = ok and proven and not passed
    print(json.dumps(results, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
