# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests of lemma_p_check.py: the counting step of Lemma P / Corollary
P12-E, checked by machine on random circuits (standard library only)."""
import random
import unittest

import indep_check2 as ic
import lemma_p_check as lp

XOR, AND, OR = [0, 1, 1, 0], [0, 0, 0, 1], [0, 1, 1, 1]
SUM6_17 = [
    [0, 1, XOR], [6, 2, XOR], [0, 1, AND], [6, 2, AND], [8, 9, OR],
    [7, 3, XOR], [11, 4, XOR], [7, 3, AND], [11, 4, AND], [13, 14, OR],
    [12, 5, XOR], [12, 5, AND],
    [10, 15, XOR], [18, 17, XOR], [10, 15, AND], [18, 17, AND], [20, 21, OR]]
SUM6_17_OUTS = [[16, 0], [19, 0], [22, 0]]


class TestReducer(unittest.TestCase):
    def test_sum6_to_t(self):
        self.assertTrue(lp.sum6_to_t_ok())

    def test_reduce_keeps_function(self):
        for x in range(6):
            for y in range(6):
                if x == y:
                    continue
                ng, no = lp.identify_reduce(SUM6_17, SUM6_17_OUTS, 6, x, y)
                self.assertTrue(lp.same_with_identification(SUM6_17, SUM6_17_OUTS, ng, no, 6, x, y))
                self.assertLessEqual(len(ng), len(SUM6_17))

    def test_reduce_half_adder(self):
        # identifying x0, x1 in the textbook adder: x0^x1 -> 0, x0&x1 -> x0,
        # gates 7 (0^x2 -> x2) and 9 (0&x2 -> 0) collapse, 10 = OR(x0, 0)
        # -> x0: five gates go
        ng, no = lp.identify_reduce(SUM6_17, SUM6_17_OUTS, 6, 0, 1)
        self.assertEqual(len(ng), len(SUM6_17) - 5)

    def test_merge_duplicates(self):
        # g = x0^x1, a = x0^x2, b = x1^x2, outputs read a, b, g's reader
        gates = [[0, 1, XOR], [3, 2, OR], [0, 2, XOR], [1, 2, XOR], [5, 6, AND]]
        outs = [[4, 0], [7, 0]]
        ng, no = lp.identify_reduce(gates, outs, 3, 0, 1)
        self.assertTrue(lp.same_with_identification(gates, outs, ng, no, 3, 0, 1))
        # g -> 0, OR(0, x2) -> x2, a and b merge, AND(a, a) -> a: 4 of 5 go
        self.assertEqual(len(ng), 1)

    def test_p5_rewrite(self):
        gates = [[0, 1, XOR], [0, 3, AND], [4, 2, OR]]
        outs = [[5, 0]]
        ng, no = lp.p5_rewrite(gates, outs, 3, 3, 4)
        self.assertEqual(len(ng), 2)
        for row in range(8):
            self.assertEqual(lp.eval_outs(ng, no, 3, row),
                             lp.eval_outs(gates, [tuple(o) for o in outs], 3, row))


class TestLemmaMechanics(unittest.TestCase):
    """Every violation of P1-P5 at a class-E gate makes the circuit
    shrink as the hand proof says, on random circuits."""

    def test_random(self):
        rng = random.Random(20261230)
        strict = {"P1": 0, "P2": 0, "P3": 0, "P4": 0, "P5": 0}
        strict_non_xor = {"P1": 0, "P2": 0, "P3": 0, "P4": 0, "P5": 0}
        checked = 0
        for trial in range(6000):
            n = rng.choice([3, 4, 5, 6])
            k = rng.randrange(3, 15)
            gates, outs = lp.random_circuit(rng, n, k, p_in=rng.choice([0.3, 0.6, 0.9]))
            self.assertFalse(lp.has_dead(gates, outs, n))
            for viol in ic.p_violations(gates, outs, n, cls="E"):
                ok, detail = lp.claim_ok(gates, outs, n, viol)
                self.assertTrue(ok, "trial=%d viol=%r detail=%s gates=%r outs=%r"
                                % (trial, viol, detail, gates, outs))
                checked += 1
                if "size" in detail:
                    strict[viol[0]] += 1
                    f = gates[viol[1] - n][2]
                    if not ic.is_xor_type(f):
                        strict_non_xor[viol[0]] += 1
        print("LEMMA_MECHANICS checked=%d strict=%r strict_non_xor=%r"
              % (checked, strict, strict_non_xor), flush=True)
        for rule in strict:
            self.assertGreater(strict[rule], 5, rule)
            self.assertGreater(strict_non_xor[rule], 0, rule)

    def test_control_fails_outside_class(self):
        """Control: for gates with f(0,0) != f(1,1) (AND/OR-type with both
        operands of one sign) two readers do NOT force three removals, so
        the check can fail and the class restriction matters."""
        rng = random.Random(7)
        fails = 0
        for trial in range(3000):
            n = rng.choice([3, 4, 5])
            gates, outs = lp.random_circuit(rng, n, rng.randrange(3, 12), p_in=0.8)
            for i, (x, y, f) in enumerate(gates):
                g = n + i
                if not (x < n and y < n) or f[0] == f[3]:
                    continue
                nread = sum(1 for (a, b, _) in gates if g in (a, b))
                if nread < 2:
                    continue
                ng, no = lp.identify_reduce(gates, outs, n, x, y)
                self.assertTrue(lp.same_with_identification(gates, outs, ng, no, n, x, y))
                if not lp.degenerate_output(no, n) and len(ng) > len(gates) - 3:
                    fails += 1
        print("CONTROL_OUTSIDE_CLASS fails=%d" % fails, flush=True)
        self.assertGreater(fails, 0)


if __name__ == "__main__":
    unittest.main()
