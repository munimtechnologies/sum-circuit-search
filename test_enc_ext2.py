# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for enc_ext2.py (second encoder of Lemma E) and job_f51cert.verdict.

Every expected value was worked out by hand. The Solving tests need PySAT and
are skipped without it; the job itself solves with CaDiCaL instead.
"""
import unittest

import enc_ext2 as e2
import extcore as ec
import job_f51cert as jf

# Same C' as test_extcore.py: x0 ^ x1, AND(x1 [flagged], gate 2),
# XOR(x1, gate 3); outputs gate 2 (flagged) and gate 4. Phase 0 gives
# x0 + x1, phase 1 gives 1 + x0 + x1. Flip sources: input 1 and gate 2.
CPRIME = {"n": 2, "gates": [
    {"pair": [0, 1], "f": [0, 1, 1, 0], "flip": [0, 0]},
    {"pair": [1, 2], "f": [0, 0, 0, 1], "flip": [1, 0]},
    {"pair": [1, 3], "f": [0, 1, 1, 0], "flip": [0, 0]},
], "outs": [{"node": 2, "neg": 0, "flip": 1}, {"node": 4, "neg": 0, "flip": 0}]}


def solve(clauses):
    from pysat.solvers import Solver
    for name in ("cadical195", "cadical153", "glucose4", "minisat22"):
        try:
            s = Solver(name=name, bootstrap_with=clauses)
        except Exception:
            continue
        with s:
            return s.get_model() if s.solve() else None
    raise RuntimeError("no PySAT solver")


def have_pysat():
    try:
        import pysat.solvers  # noqa: F401
        return True
    except Exception:
        return False


class Basics(unittest.TestCase):
    def test_types(self):
        self.assertEqual(len(e2.TYPES), 5)
        for f in e2.TYPES:
            self.assertEqual(f[0], 0)
            self.assertNotEqual(f, (0, 0, 1, 1))   # copy of a
            self.assertNotEqual(f, (0, 1, 0, 1))   # copy of b
        self.assertIn(tuple(ec.XOR), e2.TYPES)
        self.assertIn(tuple(ec.AND), e2.TYPES)
        self.assertIn(tuple(ec.OR), e2.TYPES)

    def test_count_value(self):
        self.assertEqual(e2.count_value(4, 2, 15), 6)
        self.assertEqual(e2.count_value(4, 1, 0), 1)
        self.assertEqual(e2.count_value(2, 0, 3), 2)

    def test_cprime_phases(self):
        self.assertTrue(e2.phases_ok(CPRIME, 0, 1))
        self.assertFalse(e2.phases_ok(CPRIME, 0, 0))
        self.assertEqual(e2.sources(CPRIME), [1, 2])
        # agrees with the first encoder's checker
        self.assertTrue(ec.phases_ok(CPRIME, 0, 1))

    def test_operand_ranges(self):
        e = e2.Ext2(4, 9, 3, 1, 2)
        self.assertEqual(sorted(e.L[0]), [0, 1, 2])
        self.assertEqual(sorted(e.Rt[0]), [1, 2, 3])
        self.assertEqual(sorted(e.L[8]), list(range(11)))
        self.assertEqual(sorted(e.Rt[8]), list(range(1, 12)))
        self.assertEqual(len(e.O[0]), 13)


class Encoding(unittest.TestCase):
    def test_cprime_is_a_model(self):
        e = e2.Ext2(2, 3, 2, 0, 1)
        val = e.assignment(CPRIME)
        self.assertEqual(len(val), e.nv)
        self.assertEqual(e.unsatisfied(val), [])

    def test_wrong_targets_are_not_a_model(self):
        e = e2.Ext2(2, 3, 2, 0, 0)
        self.assertNotEqual(e.unsatisfied(e.assignment(CPRIME)), [])

    def test_one_source_is_not_enough(self):
        e = e2.Ext2(2, 3, 2, 0, 1, max_sources=1)
        self.assertEqual(len(e.unsatisfied(e.assignment(CPRIME))), 1)

    def test_degenerate_gate_rejected(self):
        dec = {"n": 2, "gates": [dict(g) for g in CPRIME["gates"]], "outs": CPRIME["outs"]}
        dec["gates"][2] = {"pair": [1, 3], "f": [0, 0, 1, 1], "flip": [0, 0]}
        e = e2.Ext2(2, 3, 2, 0, 1)
        self.assertNotEqual(e.unsatisfied(e.assignment(dec)), [])

    def test_colex_clause(self):
        # gate 3 = (0, 2) reads gate 2; gate 4 = (0, 1) does not read gate 3
        # and (1, 0) < (2, 0): exactly one colex clause is violated.
        dec = {"n": 2, "gates": [
            {"pair": [0, 1], "f": [0, 1, 1, 0], "flip": [0, 0]},
            {"pair": [0, 2], "f": [0, 0, 0, 1], "flip": [0, 0]},
            {"pair": [0, 1], "f": [0, 1, 1, 1], "flip": [0, 0]},
        ], "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 4, "neg": 0, "flip": 0}]}
        a = e2.Ext2(2, 3, 2, 0, 1, colex=True)
        b = e2.Ext2(2, 3, 2, 0, 1, colex=False)
        self.assertEqual(a.nv, b.nv)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 1)

    def test_first_pair_clause(self):
        dec = {"n": 3, "gates": [
            {"pair": [0, 2], "f": [0, 1, 1, 0], "flip": [0, 0]},
        ], "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 3, "neg": 0, "flip": 0},
                    {"node": 3, "neg": 0, "flip": 0}]}
        a = e2.Ext2(3, 1, 3, 0, 1, first_pair=True, colex=False)
        b = e2.Ext2(3, 1, 3, 0, 1, first_pair=False, colex=False)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 1)

    def test_all_used_clause(self):
        dec = {"n": 2, "gates": [
            {"pair": [0, 1], "f": [0, 1, 1, 0], "flip": [0, 0]},
            {"pair": [0, 1], "f": [0, 0, 0, 1], "flip": [0, 0]},
        ], "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 3, "neg": 0, "flip": 0}]}
        a = e2.Ext2(2, 2, 2, 0, 1, all_used=True)
        b = e2.Ext2(2, 2, 2, 0, 1, all_used=False)
        self.assertEqual(len(a.unsatisfied(a.assignment(dec))),
                         len(b.unsatisfied(b.assignment(dec))) + 1)

    def test_dimacs_header(self):
        e = e2.Ext2(2, 2, 2, 0, 1)
        text = e.dimacs()
        self.assertTrue(text.startswith("p cnf %d %d\n" % (e.nv, len(e.clauses))))
        self.assertEqual(text.count(" 0\n"), len(e.clauses))
        self.assertIsNone(e.false_var)


class Verdict(unittest.TestCase):
    def test_verdicts(self):
        self.assertEqual(jf.verdict(False, True, [], True, True), "CONTROL_FAILED")
        self.assertEqual(jf.verdict(True, True, ["m"], True, True), "SAT_FOUND")
        self.assertEqual(jf.verdict(True, True, [], True, True), "CERTIFIED_TWO_ENCODERS")
        self.assertEqual(jf.verdict(True, False, [], True, True), "CERTIFIED_PUBLISHED_ENCODER")
        self.assertEqual(jf.verdict(True, True, [], True, False), "CERTIFIED_PUBLISHED_ENCODER")
        self.assertEqual(jf.verdict(True, True, [], False, True),
                         "CERTIFIED_SECOND_ENCODER_ONLY")
        self.assertEqual(jf.verdict(True, False, [], False, True), "NOT_CERTIFIED")
        self.assertEqual(jf.verdict(True, True, [], False, False), "NOT_CERTIFIED")

    def test_pinned_hash(self):
        self.assertEqual(len(jf.B_SHA), 64)


@unittest.skipUnless(have_pysat(), "PySAT not installed")
class Solving(unittest.TestCase):
    def test_sum3_from_three_gates(self):
        e = e2.Ext2(2, 3, 2, 0, 1)
        model = solve(e.clauses)
        self.assertIsNotNone(model)
        dec = e.decode(model)
        self.assertTrue(e2.phases_ok(dec, 0, 1))
        up = ec.lift(dec)
        self.assertTrue(ec.computes_offset(up, 3, 0))
        self.assertLessEqual(len(up["gates"]), 5)

    def test_no_sum3_from_two_gates(self):
        self.assertIsNone(solve(e2.Ext2(2, 2, 2, 0, 1).clauses))

    def test_no_sum3_with_one_source(self):
        self.assertIsNone(solve(e2.Ext2(2, 3, 2, 0, 1, max_sources=1).clauses))


if __name__ == "__main__":
    unittest.main()
