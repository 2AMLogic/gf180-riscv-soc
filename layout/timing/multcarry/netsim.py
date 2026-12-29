#!/usr/bin/env python3
"""Bit-parallel simulation of a module of gf180 cells and Yosys gates (#267).

A library used by trace.py. The cells take their Boolean functions from the
Liberty file; a net is a Python integer holding one bit per input vector.
"""
import json
import os
import re
import subprocess
import tempfile

GATES = {
    "$_AND_": lambda v, m: v["A"] & v["B"], "$_OR_": lambda v, m: v["A"] | v["B"],
    "$_XOR_": lambda v, m: v["A"] ^ v["B"], "$_XNOR_": lambda v, m: m ^ v["A"] ^ v["B"],
    "$_NOT_": lambda v, m: m ^ v["A"], "$_NAND_": lambda v, m: m ^ (v["A"] & v["B"]),
    "$_NOR_": lambda v, m: m ^ (v["A"] | v["B"]),
    "$_ANDNOT_": lambda v, m: v["A"] & (m ^ v["B"]), "$_ORNOT_": lambda v, m: v["A"] | (m ^ v["B"]),
    "$_MUX_": lambda v, m: (v["A"] & (m ^ v["S"])) | (v["B"] & v["S"]),
}


TOKEN = re.compile(r"\s*(?:([A-Za-z_]\w*)|([01!&|^()]))")
BINARY = (("|", lambda a, b: a | b), ("&", lambda a, b: a & b), ("^", lambda a, b: a ^ b))


def boolean(expression):
    """A Liberty Boolean function as f(values, mask): pin name -> vector.

    The operators of the pinned library only: `!`, `^`, `&`, `|` (tightest
    first), parentheses and the constants 0 and 1, which fill every lane.
    Anything else raises ValueError."""
    text = expression.strip()
    tokens, at = [], 0
    while at < len(text):
        token = TOKEN.match(text, at)
        if not token:
            raise ValueError(f"unsupported Liberty function {expression!r}")
        tokens.append(token.group(1) or token.group(2))
        at = token.end()
    tokens.reverse()

    def fail():
        raise ValueError(f"unsupported Liberty function {expression!r}")

    def binary(level):
        if level == len(BINARY):
            return unary()
        symbol, apply = BINARY[level]
        left = binary(level + 1)
        while tokens and tokens[-1] == symbol:
            tokens.pop()
            left = (lambda a, b: lambda v, m: apply(a(v, m), b(v, m)))(left, binary(level + 1))
        return left

    def unary():
        token = tokens.pop() if tokens else fail()
        if token == "!":
            operand = unary()
            return lambda v, m: m ^ operand(v, m)
        if token == "(":
            inner = binary(0)
            if not tokens or tokens.pop() != ")":
                fail()
            return inner
        if token == "0":
            return lambda v, m: 0
        if token == "1":
            return lambda v, m: m
        if token[0].isalpha() or token[0] == "_":
            return lambda v, m: v[token]
        fail()

    result = binary(0)
    if tokens:
        fail()
    return result


def functions(liberty):
    """{cell: {output pin: boolean() of its Liberty function}}."""
    with open(liberty) as fh:
        text = fh.read()
    marks = list(re.finditer(r'^\s*cell\s*\(\s*"?(\w+)"?\s*\)', text, re.M))
    cells = {}
    for mark, after in zip(marks, marks[1:] + [None]):
        block = text[mark.end():after.start() if after else len(text)]
        pins = list(re.finditer(r'^\s*pin\s*\(\s*"?(\w+)"?\s*\)', block, re.M))
        out = {}
        for pin, nxt in zip(pins, pins[1:] + [None]):
            body = block[pin.end():nxt.start() if nxt else len(block)]
            function = re.search(r'\bfunction\s*:\s*"([^"]*)"', body)
            if function:
                out[pin.group(1)] = boolean(function.group(1))
        cells[mark.group(1)] = out
    return cells


def netlist(verilog, top, liberty):
    """The Yosys JSON of module `top`, its submodules flattened, cells kept."""
    with tempfile.TemporaryDirectory() as work:
        out = os.path.join(work, "n.json")
        script = (f"read_liberty -lib {liberty}; read_verilog {verilog}; hierarchy -top {top}; "
                  f"proc; flatten; techmap t:$* ; write_json {out}")
        subprocess.run(["yosys", "-q", "-p", script], check=True)
        with open(out) as fh:
            modules = json.load(fh)["modules"]
    return modules[top]


class Sim:
    """Values of every net bit of a module, given values for its free bits."""

    def __init__(self, module, cells, width):
        self.module, self.cells = module, cells
        self.mask = (1 << width) - 1
        self.value = {"0": 0, "1": self.mask, "x": 0}
        self.driver = {}
        for name, cell in module["cells"].items():
            kind = cell["type"]
            if not cell["connections"]:
                continue  # $scopeinfo
            if kind in GATES:
                outs = ["Y"]
            elif "__dff" in kind:
                continue  # a flop output is a free bit
            else:
                outs = list(cells[kind])
            for pin in outs:
                if pin in cell["connections"]:
                    self.driver[cell["connections"][pin][0]] = (name, pin)

    def net(self, bit):
        stack = [bit]
        while stack:
            top = stack[-1]
            if top in self.value:
                stack.pop()
                continue
            name, out = self.driver[top]
            cell = self.module["cells"][name]
            inputs = {p: b[0] for p, b in cell["connections"].items()
                      if cell["port_directions"][p] == "input"}
            missing = [b for b in inputs.values() if b not in self.value]
            if missing:
                stack.extend(missing)
                continue
            values = {p: self.value[b] for p, b in inputs.items()}
            if cell["type"] in GATES:
                result = GATES[cell["type"]](values, self.mask)
            else:
                result = self.cells[cell["type"]][out](values, self.mask)
            self.value[top] = result & self.mask
            stack.pop()
        return self.value[bit]
