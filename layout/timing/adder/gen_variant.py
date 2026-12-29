#!/usr/bin/env python3
"""Write one experiment copy of the converted core with another ALU adder (#261).

    gen_variant.py {prefix|fulladder|rtl|rtl-keep} SRC DST ADDER_DST

SRC is build/synth/cve2_top_nogate.v. DST is SRC with the ALU's inferred
`+` (cve2_alu.sv line 106) replaced by an instance `u_adder` of the variant;
ADDER_DST is the variant module alone. Built from gf180 library cells:

  prefix     Kogge-Stone carry tree, alternating AOI21/OAI21 and NAND2/NOR2
  fulladder  33 addf_1 cells, carry out to carry in

Plain RTL, from prefix_rtl.v (#268):

  rtl        the file as it is
  rtl-keep   the same with (* keep *) on the prefix tree's g and p wires

Nothing stamped or committed is written.
"""
import os
import re
import sys

WIDTH = 33
LIB = "gf180mcu_fd_sc_mcu7t5v0__"
MODULE = "soc_exp_adder"
OUTPUT_PINS = ("Z", "ZN", "S", "CO")


def fulladder():
    cells = []
    carry = "1'b0"
    for i in range(WIDTH):
        out = f"y[{WIDTH}]" if i == WIDTH - 1 else f"c{i + 1}"
        cells.append(("addf_1", f"fa{i}",
                      {"A": f"a[{i}]", "B": f"b[{i}]", "CI": carry, "S": f"y[{i}]", "CO": out}))
        carry = out
    return cells


def prefix():
    cells = []

    def cell(kind, name, out, **pins):
        cells.append((kind, name, dict(pins, **{"Z" if kind == "xor2_1" else "ZN": out})))
        return out

    # Level 0: inverted generate and propagate.
    g = [cell("nand2_1", f"g0_{i}", f"g0_{i}", A1=f"a[{i}]", A2=f"b[{i}]") for i in range(WIDTH)]
    p = [cell("nor2_1", f"p0_{i}", f"p0_{i}", A1=f"a[{i}]", A2=f"b[{i}]") for i in range(WIDTH)]
    half = [cell("xor2_1", f"x{i}", f"x{i}", A1=f"a[{i}]", A2=f"b[{i}]") for i in range(WIDTH)]
    inverted = True
    level, span = 1, 1
    while span < WIDTH:
        ng, np = [], []
        for i in range(WIDTH):
            gn, pn = f"g{level}_{i}", f"p{level}_{i}"
            if i >= span:
                lo = i - span
                if inverted:  # OAI21 / NOR2 give true polarity
                    ng.append(cell("oai21_1", gn, gn, A1=p[i], A2=g[lo], B=g[i]))
                    np.append(cell("nor2_1", pn, pn, A1=p[i], A2=p[lo]))
                else:  # AOI21 / NAND2 give inverted polarity
                    ng.append(cell("aoi21_1", gn, gn, A1=p[i], A2=g[lo], B=g[i]))
                    np.append(cell("nand2_1", pn, pn, A1=p[i], A2=p[lo]))
            else:  # already a full prefix; follow the level's polarity
                ng.append(cell("inv_1", gn, gn, I=g[i]))
                np.append(cell("inv_1", pn, pn, I=p[i]))
        g, p = ng, np
        inverted = not inverted
        level, span = level + 1, span * 2

    # g[i] is the carry out of bit i, inverted if `inverted`.
    cell("xor2_1", "s0", "y[0]", A1=half[0], A2="1'b0")
    for i in range(1, WIDTH):
        if inverted:
            carry = cell("inv_1", f"c{i}", f"c{i}", I=g[i - 1])
        else:
            carry = g[i - 1]
        cell("xor2_1", f"s{i}", f"y[{i}]", A1=half[i], A2=carry)
    if inverted:
        cell("inv_1", "cout", f"y[{WIDTH}]", I=g[WIDTH - 1])
    else:
        cell("and2_1", "cout", f"y[{WIDTH}]", A1=g[WIDTH - 1], A2=g[WIDTH - 1])

    # Drop the nodes nothing reads.
    needed = {f"y[{i}]" for i in range(WIDTH + 1)}
    kept = []
    for kind, name, pins in reversed(cells):
        if any(net in needed for pin, net in pins.items() if pin in OUTPUT_PINS):
            kept.append((kind, name, pins))
            needed.update(net for pin, net in pins.items() if pin not in OUTPUT_PINS)
    return kept[::-1]


def rtl(keep):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "prefix_rtl.v")) as fh:
        text = fh.read()
    if keep:
        for name in ("g", "p"):
            decl = f"\twire [WIDTH-1:0] {name} [0:LEVELS];"
            if text.count(decl) != 1:
                sys.exit(f"gen_variant: expected exactly one {decl.strip()!r} in prefix_rtl.v")
            text = text.replace(decl, f"\t(* keep *) {decl.lstrip()}")
    return text


def render(cells):
    nets = sorted({net for _, _, pins in cells for pin, net in pins.items()
                   if pin in OUTPUT_PINS and not net.startswith("y[")})
    lines = [f"module {MODULE} (a, b, y);",
             f"\tinput wire [{WIDTH - 1}:0] a;",
             f"\tinput wire [{WIDTH - 1}:0] b;",
             f"\toutput wire [{WIDTH}:0] y;"]
    lines += [f"\twire {net};" for net in nets]
    for kind, name, pins in cells:
        conns = ", ".join(f".{pin}({net})" for pin, net in pins.items())
        lines.append(f"\t{LIB}{kind} u_{name} ({conns});")
    lines.append("endmodule")
    return "\n".join(lines) + "\n"


def main():
    variant, src, dst, adder_dst = sys.argv[1:5]
    builders = {"prefix": lambda: render(prefix()), "fulladder": lambda: render(fulladder()),
                "rtl": lambda: rtl(False), "rtl-keep": lambda: rtl(True)}
    adder = builders[variant]()
    text = open(src).read()
    pattern = re.compile(
        r"^(\s*)assign adder_result_ext_o = \$unsigned\(adder_in_a\) \+ \$unsigned\(adder_in_b\);$",
        re.M)
    text, n = pattern.subn(
        rf"\1{MODULE} u_adder(.a(adder_in_a), .b(adder_in_b), .y(adder_result_ext_o));", text)
    if n != 1:
        sys.exit(f"gen_variant: expected exactly one ALU adder in {src}, found {n}")
    with open(dst, "w") as out:
        out.write(text + "\n" + adder)
    with open(adder_dst, "w") as out:
        out.write(adder)


if __name__ == "__main__":
    main()
