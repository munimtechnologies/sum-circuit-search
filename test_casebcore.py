# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for casebcore.py (the Case B encoder of
THEORY-SUM6-CASEB-2026-12-10.md).

Every expected value below was worked out by hand. The solver tests need
PySAT (pip install python-sat) and are skipped without it.
"""
import unittest

import casebcore as cb

try:
    import pysat.solvers  # noqa: F401
    HAVE_PYSAT = True
except Exception:  # pragma: no cover
    HAVE_PYSAT = False

# The full adder is Case-B shaped. On (x0, x1) plus the new input x:
# p = x0^x1, t = x0&x1, g = x&p, g' = x^p (sum), carry h = g | t.
# D (x = 1): node 2 = p, node 3 = t, node 4 = h = OR(p, t), outputs
# NOT p and h, which is 1 + x0 + x1. Phase 1 (x = 0): h's first operand is
# the constant 0, so h = t, and the output that came from g' is
# complemented: p and t, which is x0 + x1.
FA_DEC = {"n": 2, "gates": [
    {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [0, 1], "f": cb.AND, "flip": [0, 0]},
    {"pair": [2, 3], "f": cb.OR, "flip": [0, 0]},
], "outs": [{"node": 2, "neg": 1, "flip": 1}, {"node": 4, "neg": 0, "flip": 0}],
    "h": 2, "slot": 0, "c0": 0}

# The 12-gate SUM_5 circuit "full adder, full adder, half adder" is Case-B
# shaped in its last input x. D on (w0, w1, w2, w3), nodes 4..13:
#  4 = w0^w1, 5 = w0&w1, 6 = w2^4 (s1), 7 = w2&4, 8 = w3^6 (p2), 9 = w3&6,
#  10 = 5|7 (c1), 11 = h = 8|9 (first operand bypassed, c0 = 0),
#  12 = 10^11, 13 = 10&11. Outputs: NOT 8 (flagged), 12, 13.
# Phase 0: 1 + w0+w1+w2+w3. Phase 1: h = 9, output 0 = node 8: w0+w1+w2+w3.
W410 = {"n": 4, "gates": [
    {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [0, 1], "f": cb.AND, "flip": [0, 0]},
    {"pair": [2, 4], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [2, 4], "f": cb.AND, "flip": [0, 0]},
    {"pair": [3, 6], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [3, 6], "f": cb.AND, "flip": [0, 0]},
    {"pair": [5, 7], "f": cb.OR, "flip": [0, 0]},
    {"pair": [8, 9], "f": cb.OR, "flip": [0, 0]},
    {"pair": [10, 11], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [10, 11], "f": cb.AND, "flip": [0, 0]},
], "outs": [{"node": 8, "neg": 1, "flip": 1}, {"node": 12, "neg": 0, "flip": 0},
            {"node": 13, "neg": 0, "flip": 0}],
    "h": 7, "slot": 0, "c0": 0}


def variant(dec, **changes):
    out = {"n": dec["n"], "gates": [dict(g) for g in dec["gates"]],
           "outs": [dict(o) for o in dec["outs"]],
           "h": dec["h"], "slot": dec["slot"], "c0": dec["c0"]}
    out.update(changes)
    return out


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
        self.assertEqual(cb.pairs_for(2, 0), [(0, 1)])
        self.assertEqual(cb.pairs_for(2, 1), [(0, 1), (0, 2), (1, 2)])
        self.assertEqual(len(cb.pairs_for(4, 8)), 66)
        for i in range(10):
            a, b = cb.pairs_for(4, i), cb.pairs_for(4, i + 1)
            self.assertEqual(b[:len(a)], a)
            self.assertTrue(all(4 + i in p for p in b[len(a):]))

    def test_targets(self):
        self.assertEqual(cb.target_bits(2, 1, 2, 3), [1, 1])
        self.assertEqual(cb.target_bits(4, 1, 3, 0), [1, 0, 0])
        self.assertRaises(ValueError, cb.target_bits, 2, 2, 2, 3)

    def test_phase1_entry(self):
        # OR with the first operand replaced by 0 is the second operand.
        self.assertEqual([cb.phase1_entry(cb.OR, [0, 0], a, b, 0, 0)
                          for a in (0, 1) for b in (0, 1)], [0, 1, 0, 1])
        # OR with the second operand replaced by 1 is constant 1.
        self.assertEqual([cb.phase1_entry(cb.OR, [0, 0], a, b, 1, 1)
                          for a in (0, 1) for b in (0, 1)], [1, 1, 1, 1])
        # AND with the first operand complemented: NOT a AND b.
        self.assertEqual([cb.phase1_entry(cb.AND, [1, 0], a, b, None, 0)
                          for a in (0, 1) for b in (0, 1)], [0, 1, 0, 0])

    def test_full_adder_phases(self):
        self.assertTrue(cb.phases_ok(FA_DEC, 1, 0))
        self.assertFalse(cb.phases_ok(FA_DEC, 0, 1))
        self.assertFalse(cb.phases_ok(FA_DEC, 1, 1))
        self.assertEqual(cb.flip_sources(FA_DEC), [2])
        # row x0 = 1, x1 = 1: phase 0 is 3 = [1, 1], phase 1 is 2 = [0, 1]
        self.assertEqual(cb.eval_phase(FA_DEC, [1, 1], 0), [1, 1])
        self.assertEqual(cb.eval_phase(FA_DEC, [1, 1], 1), [0, 1])
        # row x0 = 1, x1 = 0: phase 0 is 2 = [0, 1], phase 1 is 1 = [1, 0]
        self.assertEqual(cb.eval_phase(FA_DEC, [1, 0], 0), [0, 1])
        self.assertEqual(cb.eval_phase(FA_DEC, [1, 0], 1), [1, 0])

    def test_full_adder_lift(self):
        up = cb.lift(FA_DEC)
        self.assertEqual(up["n"], 3)
        # x = node 2; 3 = x0^x1, 4 = 3 XNOR x, 5 = x0&x1, 6 = 3 & x (g),
        # 7 = 6 | 5 (h); outputs NOT 4 and 7.
        self.assertEqual(up["gates"], [[0, 1, cb.XOR], [3, 2, cb.XNOR],
                                       [0, 1, cb.AND], [3, 2, [0, 0, 0, 1]],
                                       [6, 5, cb.OR]])
        self.assertEqual(up["outs"], [[4, 1], [7, 0]])
        self.assertEqual(up["sources"], [2])
        self.assertTrue(cb.computes_offset(up, 3, 0))
        self.assertFalse(cb.computes_offset(up, 3, 1))

    def test_bypass_constant_one_lifts_to_or_not(self):
        # c0 = 1 makes g = a OR NOT x: table [1, 0, 1, 1] on (a, x).
        up = cb.lift(variant(FA_DEC, c0=1))
        self.assertEqual(up["gates"][3], [3, 2, [1, 0, 1, 1]])
        self.assertFalse(cb.computes_offset(up, 3, 0))

    def test_w410(self):
        self.assertTrue(cb.phases_ok(W410, 1, 0))
        self.assertFalse(cb.phases_ok(W410, 0, 1))
        self.assertEqual(cb.flip_sources(W410), [8])
        up = cb.lift(W410)
        self.assertEqual(up["n"], 5)
        self.assertEqual(len(up["gates"]), 12)
        self.assertEqual(up["outs"], [[10, 1], [15, 0], [16, 0]])
        # the gate g in front of h: node 13 = AND(node 9, x = node 4)
        self.assertEqual(up["gates"][8], [9, 4, [0, 0, 0, 1]])
        self.assertTrue(cb.computes_offset(up, 5, 0))

    def test_leaf_report(self):
        self.assertEqual(cb.leaf_report(W410),
                         {"max_leaf_fanout": 2, "leaf_all_xor": False})
        self.assertEqual(cb.leaf_report(variant(FA_DEC, h=1)),
                         {"max_leaf_fanout": 1, "leaf_all_xor": True})


class Encoding(unittest.TestCase):
    def test_full_adder_is_a_model(self):
        e = cb.CaseB(2, 3, 2)
        val = e.assignment(FA_DEC)
        self.assertEqual(len(val), e.nv)
        self.assertEqual(e.unsatisfied(val), [])

    def test_w410_is_a_model(self):
        e = cb.CaseB(4, 10, 3)
        val = e.assignment(W410)
        self.assertEqual(len(val), e.nv)
        self.assertEqual(e.unsatisfied(val), [])

    def test_wrong_targets_are_not_a_model(self):
        e = cb.CaseB(2, 3, 2, c1=0, c2=1)
        self.assertNotEqual(e.unsatisfied(e.assignment(FA_DEC)), [])

    def test_wrong_constant_is_not_a_model(self):
        e = cb.CaseB(2, 3, 2)
        self.assertNotEqual(e.unsatisfied(e.assignment(variant(FA_DEC, c0=1))), [])

    def test_wrong_slot_is_not_a_model(self):
        e = cb.CaseB(2, 3, 2)
        self.assertNotEqual(e.unsatisfied(e.assignment(variant(FA_DEC, slot=1))), [])

    def test_wrong_h_is_not_a_model(self):
        e = cb.CaseB(2, 3, 2)
        self.assertNotEqual(e.unsatisfied(e.assignment(variant(FA_DEC, h=1))), [])

    def test_flag_on_bypassed_operand_rejected(self):
        # The flag changes nothing in phase 1 (the operand is a constant
        # there) and node 2 is a flip source already, so exactly the one
        # clause "the bypassed operand carries no flag" fails.
        dec = variant(FA_DEC)
        dec["gates"][2] = {"pair": [2, 3], "f": cb.OR, "flip": [1, 0]}
        e = cb.CaseB(2, 3, 2)
        self.assertEqual(len(e.unsatisfied(e.assignment(dec))), 1)

    def test_second_source_rejected(self):
        dec = variant(FA_DEC)
        dec["outs"][1] = {"node": 4, "neg": 0, "flip": 1}
        a = cb.CaseB(2, 3, 2, max_sources=1)
        b = cb.CaseB(2, 3, 2, max_sources=2)
        self.assertEqual(a.nv, b.nv)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 1)

    def test_leaf_xor_clauses(self):
        # Gates 1, 3 and 5 of W410 are ANDs that read an input and are not
        # h: three clauses each (f1, f2, NOT f3).
        e = cb.CaseB(4, 10, 3, leaf_xor=True, leaf_fanout=2)
        val = e.assignment(W410)
        self.assertEqual(len(val), e.nv)
        self.assertEqual(len(e.unsatisfied(val)), 9)

    def test_leaf_xor_exempts_h(self):
        # In FA_DEC with h = gate 1 (the AND on the inputs) the only gate
        # that reads inputs and is not h is the XOR, so leaf_xor adds no
        # failing clause.
        dec = variant(FA_DEC, h=1)
        a = cb.CaseB(2, 3, 2, leaf_xor=True)
        b = cb.CaseB(2, 3, 2, leaf_xor=False)
        self.assertEqual(a.nv, b.nv)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))))

    def test_leaf_fanout_clauses(self):
        # Gates 0, 1, 2 read inputs 0 and 1 and are not h (gate 3): with a
        # limit of 2 one triple per input fails; with a limit of 3 none.
        dec = {"n": 2, "gates": [
            {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
            {"pair": [0, 1], "f": cb.AND, "flip": [0, 0]},
            {"pair": [0, 1], "f": cb.OR, "flip": [0, 0]},
            {"pair": [2, 3], "f": cb.XOR, "flip": [0, 0]},
        ], "outs": [{"node": 4, "neg": 0, "flip": 0}, {"node": 5, "neg": 0, "flip": 0}],
            "h": 3, "slot": 0, "c0": 0}
        a = cb.CaseB(2, 4, 2, leaf_fanout=2)
        b = cb.CaseB(2, 4, 2, leaf_fanout=3)
        self.assertEqual(a.nv, b.nv)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 2)

    def test_colex_clause(self):
        dec = {"n": 2, "gates": [
            {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
            {"pair": [0, 2], "f": cb.AND, "flip": [0, 0]},
            {"pair": [0, 1], "f": cb.OR, "flip": [0, 0]},
        ], "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 4, "neg": 0, "flip": 0}],
            "h": 1, "slot": 0, "c0": 0}
        a = cb.CaseB(2, 3, 2, colex=True)
        b = cb.CaseB(2, 3, 2, colex=False)
        self.assertEqual(a.nv, b.nv)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 1)

    def test_all_used_clause(self):
        dec = {"n": 2, "gates": [
            {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
            {"pair": [0, 1], "f": cb.AND, "flip": [0, 0]},
        ], "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 3, "neg": 0, "flip": 0}],
            "h": 1, "slot": 0, "c0": 0}
        a = cb.CaseB(2, 2, 2, all_used=True)
        b = cb.CaseB(2, 2, 2, all_used=False)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 1)

    def test_sizes(self):
        e = cb.CaseB(5, 1, 3)
        self.assertEqual(e.R, 32)
        self.assertRaises(ValueError, cb.CaseB, 3, 2, 2)
        self.assertRaises(ValueError, cb.CaseB, 2, 0, 2)

    def test_dimacs_header(self):
        e = cb.CaseB(2, 2, 2)
        text = e.dimacs()
        self.assertTrue(text.startswith("p cnf %d %d\n" % (e.nv, len(e.clauses))))
        self.assertEqual(text.count(" 0\n"), len(e.clauses))


@unittest.skipUnless(HAVE_PYSAT, "PySAT is not installed")
class Solving(unittest.TestCase):
    def test_sum3_from_three_gates(self):
        e = cb.CaseB(2, 3, 2)
        model = solve(e.clauses)
        self.assertIsNotNone(model)
        dec = e.decode(model)
        self.assertTrue(cb.phases_ok(dec, 1, 0))
        self.assertEqual(e.unsatisfied(e.assignment(dec)), [])
        up = cb.lift(dec)
        self.assertTrue(cb.computes_offset(up, 3, 0))
        self.assertLessEqual(len(up["gates"]), 5)

    def test_no_sum3_from_two_gates(self):
        # A model would lift to a SUM_3 circuit of at most 4 gates; SUM_3 needs 5.
        self.assertIsNone(solve(cb.CaseB(2, 2, 2).clauses))

    def test_no_sum3_without_a_flip_source(self):
        # At most 3 + 1 = 4 gates after lifting: impossible for SUM_3.
        self.assertIsNone(solve(cb.CaseB(2, 3, 2, max_sources=0).clauses))


if __name__ == "__main__":
    unittest.main()
