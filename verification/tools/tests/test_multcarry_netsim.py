#!/usr/bin/env python3
"""Regression tests for the netlist simulator and path naming of
layout/timing/multcarry (#267). Needs neither a PDK nor Yosys."""
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "..", "layout", "timing", "multcarry"))
import netsim  # noqa: E402
import trace as mult_trace  # noqa: E402

LIBERTY = """
  cell ("tieh") {
    pin ("Z") { function : "1"; }
  }
  cell ("tiel") {
    pin ("ZN") { function : "0"; }
  }
  cell ("gate") {
    pin ("Z") { function : "((!A)&B)|(C^D)"; }
  }
"""


def functions(text):
    with tempfile.NamedTemporaryFile("w", suffix=".lib") as fh:
        fh.write(text)
        fh.flush()
        return netsim.functions(fh.name)


class Liberty(unittest.TestCase):
    def test_constants_fill_every_lane(self):
        cells = functions(LIBERTY)
        module = {"cells": {
            "hi": {"type": "tieh", "connections": {"Z": [2]}, "port_directions": {"Z": "output"}},
            "lo": {"type": "tiel", "connections": {"ZN": [3]}, "port_directions": {"ZN": "output"}},
        }}
        sim = netsim.Sim(module, cells, 8)
        self.assertEqual(sim.net(2), 0xff)
        self.assertEqual(sim.net(3), 0)

    def test_operators_and_precedence(self):
        values = {"A": 0b1010, "B": 0b1100, "C": 0b0110, "D": 0b0011}
        self.assertEqual(functions(LIBERTY)["gate"]["Z"](values, 0xf), 0b0101)
        # `^` binds tighter than `&`, `&` tighter than `|`.
        self.assertEqual(netsim.boolean("A|B&C^D")(values, 0xf),
                         0b1010 | (0b1100 & (0b0110 ^ 0b0011)))

    def test_unsupported_expressions_are_rejected(self):
        for bad in ("__import__('os')", "A.real", "A+B", "A*B", "A'", "A B", "(A", "A)",
                    "A&", "", "2", "A[0]"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                netsim.boolean(bad)


class Naming(unittest.TestCase):
    def test_addend_membership_does_not_depend_on_the_first_label(self):
        signals = mult_trace.Signals(0xf)
        signals.add(0b0110, "mac_res[3]")
        signals.add(0b0110, "A[3]", addend=True)
        self.assertEqual(signals.label(0b0110), "mac_res[3]")
        self.assertTrue(signals.is_addend(0b0110))
        self.assertTrue(signals.is_addend(0b1001))  # its complement

    def test_stage_roles(self):
        def stage(signal, window=None, selects=False):
            entry = {"signal": signal, "selects_result": selects}
            if signal is None:
                entry["carry_window"] = window
            return entry

        path = [stage("mult_op_a[7]"), stage("~A[8]"), stage("~A[8]^B[8]"),
                stage("carry into bit 9"), stage(None), stage(None, [30, 30]),
                stage(None, [31, 31]), stage(None, selects=True),
                stage("multdiv_result_o[31]", selects=True), {}]
        roles = [e.get("role") for e in mult_trace.stage_roles(path)]
        self.assertEqual(roles, [
            "operand select", "carry-save tree", "final adder propagate",
            "final adder carry", "final adder carry", "final adder carry",
            "final adder sum", "result selection", "result selection", None])

    def test_all_after_the_sum_bit_is_result_selection(self):
        path = [{"signal": s, "selects_result": False} for s in
                ("mac_res[26]", "multdiv_result_o[26]")]
        self.assertEqual([e["role"] for e in mult_trace.stage_roles(path)],
                         ["final adder sum", "result selection"])


if __name__ == "__main__":
    unittest.main()
