#!/usr/bin/env python3
"""Name the signal behind each cell of a multiplier worst path (#267).

    trace.py LIBERTY SYNTH_NETLIST MAC PATH_JSON

SYNTH_NETLIST is one of the #267 mapped netlists, MAC is build/multcarry/both/mac.v
(the Yosys carry-save tree of the multiply-accumulate, which names the two
addends A and B of its final adder) and PATH_JSON a worst_path_<corner>.json.
The cve2_multdiv_fast module of the netlist and the tree are simulated on the
same random operands; a net on the path is named when it equals, on every
vector, a signal of the RTL expression or its complement; an unnamed net gets
the window of final-adder bits and the carry that determine it, if a narrow one
does. This is equality on random vectors, not a proof. Run from the repo
root; prints JSON. Each multiplier stage also gets a "role" (stage_roles).
"""
import json
import os
import random
import re
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netsim  # noqa: E402

VECTORS = 1 << 14
MULTDIV = "u_core/u_cve2_core/ex_block_i/genblk2.gen_multdiv_fast.multdiv_i/"
STATES = ("ALBL", "AHBL", "ALBH", "AHBH")  # Yosys' one-hot recoding, bit 0 first


class Signals:
    """The label of each simulated value, and whether it is an addend-class one.

    Several signals can hold the same value (where the carry and one addend bit
    are zero, the sum bit is the other addend bit). The first label registered
    is the one shown; membership of the addend class is kept from every
    registration, so it does not depend on that order."""

    def __init__(self, mask):
        self.mask, self.labels, self.addends = mask, {}, set()

    def add(self, value, label, addend=False):
        if value in (0, self.mask):
            return
        self.labels.setdefault(value, label)
        self.labels.setdefault(value ^ self.mask, "~" + label)
        if addend:
            self.addends.update((value, value ^ self.mask))

    def label(self, value):
        return self.labels.get(value)

    def is_addend(self, value):
        return value in self.addends


def stage_roles(entries):
    """Set "role" on every multiplier stage (the entries with a "signal" key),
    in path order:

    operand select       the net is a multiplier operand
    carry-save tree      a tree node or an addend bit of the final adder
    final adder propagate  A[i]^B[i]
    final adder carry    a carry, group generate/propagate, or a net of the
                         carry chain below the result bit; also a net with no
                         name and no narrow window that div_sel_i cannot change
    final adder sum      the sum bit, or a net that needs the adder bit of the
                         result bit itself (the path ends at one bit, so nothing
                         there is a carry any more)
    result selection     a net div_sel_i changes, and all that follows it or
                         follows the sum bit"""
    multiplier = [e for e in entries if "signal" in e]
    result = [int(m.group(1)) for e in multiplier
              if (m := re.fullmatch(r"~?multdiv_result_o\[(\d+)\]", e["signal"] or ""))]
    top = result[-1] if result else None
    selecting = False
    for entry in multiplier:
        label = (entry["signal"] or "").lstrip("~")
        window = entry.get("carry_window")
        if selecting or entry["selects_result"]:
            role, selecting = "result selection", True
        elif label.startswith("mult_op_"):
            role = "operand select"
        elif "^" in label:
            role = "final adder propagate"
        elif label.startswith(("tree node", "A[", "B[", "accum[", "sign_")):
            role = "carry-save tree"
        elif label.startswith(("mac_res[", "multdiv_result_o[")):
            role, selecting = "final adder sum", True
        elif window and window[1] == top:
            role = "final adder sum"
        else:
            role = "final adder carry"
        entry["role"] = role
    return entries


class Trace:
    """The mapped multdiv module of one netlist and the RTL signal of each net."""

    def __init__(self, liberty, synth, mac):
        liberty, synth, mac = [os.path.abspath(p) for p in (liberty, synth, mac)]
        cells = netsim.functions(liberty)
        text = open(synth).read()
        name = re.search(r"^module (\\\S*cve2_multdiv_fast\S*) ?\(.*?^endmodule", text, re.S | re.M)
        body = name.group(0).replace(name.group(1) + " ", "multdiv", 1)
        # Variants that keep the multiply-accumulate in modules of its own.
        body += "".join("\n" + m for m in re.findall(
            r"^module soc_exp_mac(?:_adder)? ?\(.*?^endmodule", text, re.S | re.M))
        with tempfile.TemporaryDirectory() as work:
            source = os.path.join(work, "md.v")
            with open(source, "w") as fh:
                fh.write(body + "\n")
            md = netsim.netlist(source, "multdiv", liberty)
        tree = netsim.netlist(mac, "soc_exp_mac", liberty)

        rng = random.Random(267)
        mask = (1 << VECTORS) - 1
        ports = {n: [rng.getrandbits(VECTORS) for _ in p["bits"]]
                 for n, p in md["ports"].items() if p["direction"] == "input"}
        # A quarter of the vectors in each state of the multiplier FSM.
        state = [sum(1 << k for k in range(VECTORS) if k % 4 == s) for s in range(4)]
        sim = netsim.Sim(md, cells, VECTORS)
        for port, p in md["ports"].items():
            if p["direction"] == "input":
                sim.value.update(zip(p["bits"], ports[port]))
        for net, info in md["netnames"].items():
            if net.endswith("mult_state_q"):
                sim.value.update(zip(info["bits"], state))
        for cell in md["cells"].values():
            if "__dff" in cell["type"]:
                q = cell["connections"]["Q"][0]
                sim.value.setdefault(q, rng.getrandbits(VECTORS))

        # The RTL operands of the expression, per state (cve2_multdiv_fast.sv).
        a_i, b_i, imd = ports["op_a_i"], ports["op_b_i"], ports["imd_val_q_i"]
        mode, operator = ports["signed_mode_i"], ports["operator_i"]
        albl, ahbl, albh, ahbh = state
        mull = mask ^ (operator[0] | operator[1])
        op_a = [(a_i[i] & (albl | albh)) | (a_i[16 + i] & (ahbl | ahbh)) for i in range(16)]
        op_b = [(b_i[i] & (albl | ahbl)) | (b_i[16 + i] & (albh | ahbh)) for i in range(16)]
        sign_a = mode[0] & a_i[31] & (ahbl | ahbh)
        sign_b = mode[1] & b_i[31] & (albh | ahbh)
        signed = mode[0] | mode[1]
        accum = []
        for i in range(34):
            low = imd[50 + i] if i < 16 else 0  # {18'b0, imd_val_q_i[65-:16]}
            full = imd[34 + i]                   # imd_val_q_i[34+:34]
            high = imd[50 + i] if i < 18 else signed & imd[67]
            accum.append((low & (albh | (ahbl & mull))) | (full & ahbl & (mask ^ mull))
                         | (high & ahbh))

        gold = netsim.Sim(tree, cells, VECTORS)
        for port, values in (("sign_a", [sign_a]), ("sign_b", [sign_b]), ("mult_op_a", op_a),
                             ("mult_op_b", op_b), ("accum", accum)):
            gold.value.update(zip(tree["ports"][port]["bits"], values))
        vec = lambda net: [gold.net(b) for b in tree["netnames"][net]["bits"]]
        add_a, add_b, mac_res = vec("_0000_.a"), vec("_0000_.b"), vec("y")

        # The tree is the expression: check it arithmetically on sample vectors.
        def word(bits, k):
            return sum(((v >> k) & 1) << i for i, v in enumerate(bits))

        for k in range(0, VECTORS, 37):
            a = word(op_a, k) - (((sign_a >> k) & 1) << 16)
            b = word(op_b, k) - (((sign_b >> k) & 1) << 16)
            acc = word(accum, k)
            acc -= (acc >> 33) << 34
            assert word(mac_res, k) == (a * b + acc) % (1 << 35), "operand model and tree differ"

        signals = Signals(mask)
        add = signals.add

        for i in range(35):
            carry = mac_res[i] ^ add_a[i] ^ add_b[i]
            add(mac_res[i], f"mac_res[{i}]")
            add(carry, f"carry into bit {i}")
            add(add_a[i], f"A[{i}]", addend=True)
            add(add_b[i], f"B[{i}]", addend=True)
            add(add_a[i] ^ add_b[i], f"A[{i}]^B[{i}]")
        # Group generate and propagate of the final adder over bits lo..hi.
        for lo in range(35):
            g, p = 0, mask
            for hi in range(lo, 35):
                g = (add_a[hi] & add_b[hi]) | ((add_a[hi] ^ add_b[hi]) & g)
                p &= add_a[hi] ^ add_b[hi]
                if hi > lo:
                    add(g, f"group generate of bits {hi}:{lo}")
                    add(p, f"group propagate of bits {hi}:{lo}")
        for i in range(16):
            add(op_a[i], f"mult_op_a[{i}]", addend=True)
            add(op_b[i], f"mult_op_b[{i}]", addend=True)
        for i in range(34):
            add(accum[i], f"accum[{i}]", addend=True)
        add(sign_a, "sign_a", addend=True)
        add(sign_b, "sign_b", addend=True)
        for net, info in tree["netnames"].items():
            if info["hide_name"] or net == "y" or net.startswith("_0000_"):
                continue  # auto names, the sum, and the insides of the tree's own adder
            for i, bit in enumerate(info["bits"]):
                if bit in gold.driver:  # unused bits of the tree have no driver
                    add(gold.net(bit), f"tree node {net}[{i}]", addend=True)
        for port, p in md["ports"].items():
            for i, bit in enumerate(p["bits"]):
                if p["direction"] == "output":
                    add(sim.net(bit), f"{port}[{i}]")

        # The same inputs and state with only the result select flipped: a net
        # that changes belongs to result selection, not to the multiplier's sum.
        flipped = netsim.Sim(md, cells, VECTORS)
        flipped.value.update((b, v) for b, v in sim.value.items() if b not in sim.driver)
        for bit in md["ports"]["div_sel_i"]["bits"]:
            flipped.value[bit] = sim.value[bit] ^ mask

        # Instance names as place-and-route flattens them: a module boundary
        # becomes "/", the generate scope keeps its ".".
        self.cells = {n.replace("u_mac.", "u_mac/").replace("_0000_.", "_0000_/"): c
                      for n, c in md["cells"].items() if c["connections"]}
        self.sim, self.flipped, self.md, self.signals = sim, flipped, md, signals
        self.state, self.carry = state, [mac_res[i] ^ add_a[i] ^ add_b[i] for i in range(35)]
        self.add_a, self.add_b = add_a, add_b
        self.mask = mask

    def output(self, instance):
        cell = self.cells[instance]
        return next(b[0] for p, b in cell["connections"].items()
                    if cell["port_directions"][p] == "output")

    def signal(self, instance):
        """The RTL signal the instance's output equals, or None."""
        return self.signals.label(self.sim.net(self.output(instance)))

    def is_addend(self, instance):
        """Whether the output is an operand, a tree node or an addend bit."""
        if "__dff" in self.cells[instance]["type"]:
            return False
        return self.signals.is_addend(self.sim.net(self.output(instance)))

    def selects_result(self, instance):
        """Whether flipping div_sel_i alone changes the output."""
        bit = self.output(instance)
        return self.sim.net(bit) != self.flipped.net(bit)

    def carry_window(self, instance, widest=7):
        """[k, m] if the output is, on every vector, a function of the carry into
        final-adder bit k and the generate/propagate of bits k..m (the narrowest
        such window with the highest m); None if there is none up to `widest`."""
        def bits(value):
            return format(value, f"0{VECTORS}b")

        value = bits(self.sim.net(self.output(instance)))
        columns = [(bits(a & b), bits(a ^ b)) for a, b in zip(self.add_a, self.add_b)]
        for width in range(1, widest + 1):
            for m in range(34, width - 1, -1):
                k = m - width + 1
                keys = zip(bits(self.carry[k]), *[c for j in range(k, m + 1) for c in columns[j]])
                seen = {}
                if all(seen.setdefault(key, v) == v for key, v in zip(keys, value)):
                    return [k, m]
        return None

    def path(self, stages):
        """A worst_path_<corner>.json with each multiplier stage named."""
        out = []
        for stage in stages:
            entry = {k: stage[k] for k in ("instance", "cell", "delay_ns")}
            inst = stage["instance"]
            if inst.startswith(MULTDIV) and inst[len(MULTDIV):] in self.cells:
                entry["signal"] = self.signal(inst[len(MULTDIV):])
                if entry["signal"] is None:
                    entry["carry_window"] = self.carry_window(inst[len(MULTDIV):])
                entry["selects_result"] = self.selects_result(inst[len(MULTDIV):])
            out.append(entry)
        return stage_roles(out)


def main():
    liberty, synth, mac, path = sys.argv[1:5]
    with open(path) as fh:
        print(json.dumps(Trace(liberty, synth, mac).path(json.load(fh)), indent=1))


if __name__ == "__main__":
    main()
