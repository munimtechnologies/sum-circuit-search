# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for extcore.py (the two-phase encoder of THEORY-F51-EXT.md).

Every expected value below was worked out by hand. The solver tests need
PySAT (pip install python-sat).
"""
import unittest

import extcore as ec

# The 5-gate full adder on (x0, x1, x2): nodes 3 = x0^x2, 4 = x1^x2,
# 5 = 3&4, 6 = 5^x2 (carry = maj), 7 = 3^x1 (sum).
FULL_ADDER = {"n": 3, "gates": [
    [0, 2, ec.XOR], [1, 2, ec.XOR], [3, 4, ec.AND], [5, 2, ec.XOR], [3, 1, ec.XOR],
], "outs": [[7, 0], [6, 0]]}

# Input x1 of FULL_ADDER is read by two XOR gates (4 and 7). Setting x1 = 0
# and deleting them gives this C' on (x0, x2) -> renamed inputs 0, 1:
# gate 2 = x0^x2, gate 3 = AND(x2 [flagged: it read 4 = x1^x2], gate 2),
# gate 4 = XOR(x2, gate 3); output 0 = gate 2 flagged (it read 7 = 2^x1),
# output 1 = gate 4. Phase 0 gives x0 + x2, phase 1 gives 1 + x0 + x2.
CPRIME = {"n": 2, "gates": [
    {"pair": [0, 1], "f": ec.XOR, "flip": [0, 0]},
    {"pair": [1, 2], "f": ec.AND, "flip": [1, 0]},
    {"pair": [1, 3], "f": ec.XOR, "flip": [0, 0]},
], "outs": [{"node": 2, "neg": 0, "flip": 1}, {"node": 4, "neg": 0, "flip": 0}]}


def solve(clauses):
    from pysat.solvers import Solver
    last = None
    for name in ("cadical195", "cadical153", "glucose4", "minisat22"):
        try:
            s = Solver(name=name, bootstrap_with=clauses)
        except Exception as exc:
            last = exc
            continue
        with s:
            if s.solve():
                return s.get_model()
            return None
    raise RuntimeError("no PySAT solver: %r" % (last,))


class Basics(unittest.TestCase):
    def test_pairs(self):
        self.assertEqual(ec.pairs_for(2, 0), [(0, 1)])
        self.assertEqual(ec.pairs_for(2, 1), [(0, 1), (0, 2), (1, 2)])
        self.assertEqual(len(ec.pairs_for(4, 8)), 66)
        for i in range(10):
            a, b = ec.pairs_for(4, i), ec.pairs_for(4, i + 1)
            self.assertEqual(b[:len(a)], a)
            self.assertTrue(all(4 + i in p for p in b[len(a):]))

    def test_targets(self):
        self.assertEqual(ec.target_bits(2, 1, 2, 3), [1, 1])
        self.assertEqual(ec.target_bits(4, 2, 3, 15), [0, 1, 1])
        self.assertEqual(ec.target_bits(4, 1, 3, 0), [1, 0, 0])
        self.assertRaises(ValueError, ec.target_bits, 2, 2, 2, 3)

    def test_full_adder(self):
        self.assertTrue(ec.computes_offset(FULL_ADDER, 3, 0))
        bad = dict(FULL_ADDER, outs=[[7, 1], [6, 0]])
        self.assertFalse(ec.computes_offset(bad, 3, 0))

    def test_cprime_phases_and_lift(self):
        self.assertTrue(ec.phases_ok(CPRIME, 0, 1))
        self.assertFalse(ec.phases_ok(CPRIME, 0, 0))
        self.assertEqual(ec.flip_sources(CPRIME), [1, 2])
        up = ec.lift(CPRIME)
        self.assertEqual(up["n"], 3)
        self.assertEqual(len(up["gates"]), 5)
        # x = node 2; 3 = x1' ^ x, 4 = XOR(0, 1), 5 = 4 ^ x, 6 = AND(3, 4),
        # 7 = XOR(1, 6); outputs 5 and 7.
        self.assertEqual(up["gates"], [[1, 2, ec.XOR], [0, 1, ec.XOR], [4, 2, ec.XOR],
                                       [3, 4, ec.AND], [1, 6, ec.XOR]])
        self.assertEqual(up["outs"], [[5, 0], [7, 0]])
        self.assertTrue(ec.computes_offset(up, 3, 0))


class Encoding(unittest.TestCase):
    def test_cprime_is_a_model(self):
        e = ec.Ext(2, 3, 2, 0, 1)
        val = e.assignment(CPRIME)
        self.assertEqual(len(val), e.nv)
        self.assertEqual(e.unsatisfied(val), [])

    def test_wrong_targets_are_not_a_model(self):
        e = ec.Ext(2, 3, 2, 0, 0, max_sources=2)
        self.assertNotEqual(e.unsatisfied(e.assignment(CPRIME)), [])

    def test_one_source_is_not_enough_for_cprime(self):
        e = ec.Ext(2, 3, 2, 0, 1, max_sources=1)
        self.assertEqual(len(e.unsatisfied(e.assignment(CPRIME))), 1)

    def test_degenerate_gate_rejected(self):
        dec = {"n": 2, "gates": [dict(g) for g in CPRIME["gates"]], "outs": CPRIME["outs"]}
        dec["gates"][2] = {"pair": [1, 3], "f": [0, 0, 1, 1], "flip": [0, 0]}
        e = ec.Ext(2, 3, 2, 0, 1)
        self.assertNotEqual(e.unsatisfied(e.assignment(dec)), [])

    def test_colex_clause(self):
        dec = {"n": 2, "gates": [
            {"pair": [0, 1], "f": ec.XOR, "flip": [0, 0]},
            {"pair": [0, 2], "f": ec.AND, "flip": [0, 0]},
            {"pair": [0, 1], "f": ec.OR, "flip": [0, 0]},
        ], "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 4, "neg": 0, "flip": 0}]}
        a = ec.Ext(2, 3, 2, 0, 1, colex=True)
        b = ec.Ext(2, 3, 2, 0, 1, colex=False)
        self.assertEqual(a.nv, b.nv)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 1)

    def test_first_pair_clause(self):
        dec = {"n": 3, "gates": [
            {"pair": [0, 2], "f": ec.XOR, "flip": [0, 0]},
        ], "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 3, "neg": 0, "flip": 0},
                    {"node": 3, "neg": 0, "flip": 0}]}
        # m = 3 because 3 inputs + offset 1 needs three output bits.
        a = ec.Ext(3, 1, 3, 0, 1, first_pair=True, colex=False)
        b = ec.Ext(3, 1, 3, 0, 1, first_pair=False, colex=False)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 1)

    def test_all_used_clause(self):
        dec = {"n": 2, "gates": [
            {"pair": [0, 1], "f": ec.XOR, "flip": [0, 0]},
            {"pair": [0, 1], "f": ec.AND, "flip": [0, 0]},
        ], "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 3, "neg": 0, "flip": 0}]}
        a = ec.Ext(2, 2, 2, 0, 1, all_used=True)
        b = ec.Ext(2, 2, 2, 0, 1, all_used=False)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 1)

    def test_dimacs_header(self):
        e = ec.Ext(2, 2, 2, 0, 1)
        text = e.dimacs()
        self.assertTrue(text.startswith("p cnf %d %d\n" % (e.nv, len(e.clauses))))
        self.assertEqual(text.count(" 0\n"), len(e.clauses))


class Solving(unittest.TestCase):
    def test_sum3_from_three_gates(self):
        e = ec.Ext(2, 3, 2, 0, 1)
        model = solve(e.clauses)
        self.assertIsNotNone(model)
        dec = e.decode(model)
        self.assertTrue(ec.phases_ok(dec, 0, 1))
        up = ec.lift(dec)
        self.assertTrue(ec.computes_offset(up, 3, 0))
        self.assertLessEqual(len(up["gates"]), 5)

    def test_no_sum3_from_two_gates(self):
        # A model would lift to a SUM_3 circuit of at most 4 gates; SUM_3 needs 5.
        self.assertIsNone(solve(ec.Ext(2, 2, 2, 0, 1).clauses))

    def test_no_sum3_with_one_source(self):
        # At most 3 + 1 = 4 gates after lifting: impossible for SUM_3.
        self.assertIsNone(solve(ec.Ext(2, 3, 2, 0, 1, max_sources=1).clauses))


if __name__ == "__main__":
    unittest.main()
