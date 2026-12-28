#!/usr/bin/env python3
"""Write one experiment copy of the converted core for #267.

    gen_variant.py {boundary|both} SRC DST MAC_DST

SRC is build/synth/cve2_top_nogate.v. Both variants start from #261's
cell-level `prefix` ALU adder and move the fast multiplier's
multiply-accumulate (cve2_multdiv_fast.sv, `mac_res_signed`) into an instance
`u_mac` of module soc_exp_mac:

  boundary   the control: the module holds the original expression
  both       the module holds the carry-save reduction Yosys `maccmap` builds
             for that expression, and its final carry-propagate `$alu` is a
             Kogge-Stone tree of gf180 cells (soc_exp_mac_adder)

DST is the core copy; MAC_DST is the added modules alone. Needs yosys on PATH.
Nothing stamped or committed is written.
"""
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

ALU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adder", "gen_variant.py")
SUM_WIDTH = 35
EXPRESSION = "($signed({sign_a, mult_op_a}) * $signed({sign_b, mult_op_b})) + $signed(accum)"
HEADER = """module soc_exp_mac (sign_a, mult_op_a, sign_b, mult_op_b, accum, y);
\tinput wire sign_a;
\tinput wire [15:0] mult_op_a;
\tinput wire sign_b;
\tinput wire [15:0] mult_op_b;
\tinput wire signed [33:0] accum;
\toutput wire [34:0] y;
"""
BOUNDARY = (HEADER + "\twire signed [34:0] r = " + EXPRESSION + ";\n"
            "\tassign y = r;\nendmodule\n")
ALU_MAP = r"""(* techmap_celltype = "$alu" *)
module _soc_exp_mac_alu (A, B, CI, BI, X, Y, CO);
  parameter A_SIGNED = 0;
  parameter B_SIGNED = 0;
  parameter A_WIDTH = 1;
  parameter B_WIDTH = 1;
  parameter Y_WIDTH = 1;
  input [A_WIDTH-1:0] A;
  input [B_WIDTH-1:0] B;
  input CI, BI;
  output [Y_WIDTH-1:0] X, Y, CO;
  parameter _TECHMAP_CONSTMSK_CI_ = 0;
  parameter _TECHMAP_CONSTVAL_CI_ = 0;
  parameter _TECHMAP_CONSTMSK_BI_ = 0;
  parameter _TECHMAP_CONSTVAL_BI_ = 0;
  wire _TECHMAP_FAIL_ = !(Y_WIDTH == 35 && A_WIDTH == 35 && B_WIDTH == 35
    && _TECHMAP_CONSTMSK_CI_ == 1 && _TECHMAP_CONSTVAL_CI_ == 0
    && _TECHMAP_CONSTMSK_BI_ == 1 && _TECHMAP_CONSTVAL_BI_ == 0);
  soc_exp_mac_adder _TECHMAP_REPLACE_ (.a(A), .b(B), .y(Y));
endmodule
"""


def alu_generator():
    spec = importlib.util.spec_from_file_location("alu_gen", ALU)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def mac_adder():
    """The 35-bit prefix adder, without the carry out nothing reads."""
    gen = alu_generator()
    gen.WIDTH, gen.MODULE = SUM_WIDTH, "soc_exp_mac_adder"
    cells = gen.prefix()
    needed = {f"y[{i}]" for i in range(SUM_WIDTH)}
    kept = []
    for kind, name, pins in reversed(cells):
        if any(net in needed for pin, net in pins.items() if pin in gen.OUTPUT_PINS):
            kept.append((kind, name, pins))
            needed.update(net for pin, net in pins.items() if pin not in gen.OUTPUT_PINS)
    text = gen.render(kept[::-1])
    return text.replace(f"output wire [{SUM_WIDTH}:0] y;", f"output wire [{SUM_WIDTH - 1}:0] y;")


def reduction():
    """soc_exp_mac with Yosys' own carry-save tree and the adder as an instance."""
    with tempfile.TemporaryDirectory() as work:
        for name, text in (("mac.v", BOUNDARY), ("map.v", ALU_MAP),
                           ("adder_bb.v", "(* blackbox *) module soc_exp_mac_adder(input [34:0] a, "
                                          "input [34:0] b, output [34:0] y); endmodule\n")):
            with open(os.path.join(work, name), "w") as fh:
                fh.write(text)
        script = ("read_verilog mac.v adder_bb.v; hierarchy -top soc_exp_mac; "
                  "synth -run coarse:fine; maccmap; "
                  "select -assert-count 1 t:$alu; "
                  "techmap -map map.v t:$alu; "
                  "select -assert-count 1 t:soc_exp_mac_adder; "
                  "techmap; opt_clean; clean -purge; rename -enumerate -pattern n%_ w:$*; "
                  "write_verilog -noattr -noexpr -selected soc_exp_mac")
        script = script.replace("-noexpr -selected soc_exp_mac", "out.v")
        subprocess.run(["yosys", "-q", "-p", script], cwd=work, check=True)
        text = open(os.path.join(work, "out.v")).read()
    found = re.findall(r"^module soc_exp_mac\(.*?^endmodule\n", text, re.S | re.M)
    if len(found) != 1:
        sys.exit("gen_variant: yosys did not write one soc_exp_mac")
    return found[0]


def main():
    variant, src, dst, mac_dst = sys.argv[1:5]
    gen = alu_generator()
    text = open(src).read()

    def replace(text, pattern, line):
        text, n = re.subn(pattern, lambda m: m.group(1) + line, text, flags=re.M)
        if n != 1:
            sys.exit(f"gen_variant: expected exactly one match of {pattern!r}, found {n}")
        return text

    text = replace(
        text, r"^(\s*)assign adder_result_ext_o = \$unsigned\(adder_in_a\) \+ \$unsigned\(adder_in_b\);$",
        f"{gen.MODULE} u_adder(.a(adder_in_a), .b(adder_in_b), .y(adder_result_ext_o));")
    text = replace(
        text, r"^(\s*)assign mac_res_signed = " + re.escape(EXPRESSION) + ";$",
        "soc_exp_mac u_mac(.sign_a(sign_a), .mult_op_a(mult_op_a), .sign_b(sign_b), "
        ".mult_op_b(mult_op_b), .accum(accum), .y(mac_res_signed));")
    mac = {"boundary": lambda: BOUNDARY, "both": lambda: reduction() + mac_adder()}[variant]()
    with open(dst, "w") as out:
        out.write("\n".join([text, gen.render(gen.prefix()), mac]))
    with open(mac_dst, "w") as out:
        out.write(mac)


if __name__ == "__main__":
    main()
