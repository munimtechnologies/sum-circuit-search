# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for lift6.py. Every expected value was worked out by hand (see the
comments). Needs enc_ext2.py and brute.py (fetched from repository tag v0.2.22)."""
import unittest

import brute
import enc_ext2 as e2
import lift6 as L

XOR, AND, OR = [0, 1, 1, 0], [0, 0, 0, 1], [0, 1, 1, 1]

# A 5-gate full adder (SUM_3) in enc2 format:
# 3 = x0^x1, 4 = x2^3 (sum), 5 = x0^x2, 6 = 3 AND 5, 7 = x0^6 (= majority).
FA = {"n": 3, "gates": [[0, 1, XOR], [2, 3, XOR], [0, 2, XOR], [3, 5, AND], [0, 6, XOR]],
      "outs": [[4, 0], [7, 0]]}

# Hand-derived Step 4 at x = x2: N(x2) = {4, 5}, a = 3, b = x0. Delete x2, 4, 5.
# Kept inputs x0, x1 -> 0, 1; kept gates 3, 6, 7 -> 2, 3, 4.
# Gate 6 = AND(3, 5) becomes AND(x0 [flagged], gate 2), ordered as pair [0, 2].
# Output bit 0 read gate 4, so it reads gate 2 with a flag.
FA_LIFT_X2 = {"n": 2, "gates": [
    {"pair": [0, 1], "f": XOR, "flip": [0, 0]},
    {"pair": [0, 2], "f": AND, "flip": [1, 0]},
    {"pair": [0, 3], "f": XOR, "flip": [0, 0]},
], "outs": [{"node": 2, "neg": 0, "flip": 1}, {"node": 4, "neg": 0, "flip": 0}]}


class Plain(unittest.TestCase):
    def test_full_adder_computes_sum3(self):
        self.assertTrue(L.computes(FA, 0))
        self.assertFalse(L.computes(FA, 1))

    def test_relation_matches_brute(self):
        n, m, rows = brute.offset_relation(5, 0, 3)
        self.assertEqual((n, m, len(rows)), (5, 3, 32))
        r, allowed = rows[31]
        self.assertEqual(r, 31)
        self.assertEqual(allowed, frozenset([(1, 0, 1)]))   # 5 = 101, bit 0 first

    def test_facts(self):
        f = L.lemma_facts(FA)
        self.assertEqual(f["fanout"], [3, 1, 2])
        self.assertEqual(f["fanout2_inputs"], [2])
        self.assertEqual(f["readers_xor"], {2: True})
        self.assertEqual(f["step3"], {2: True})
        self.assertTrue(f["all_used"])
        self.assertTrue(f["outputs_are_gates"])
        self.assertFalse(f["fanout_in_1_2"])   # x0 has fan-out 3 (fine for SUM_3)


class Lift(unittest.TestCase):
    def test_lift_matches_hand(self):
        self.assertEqual(L.lift(FA, 2), FA_LIFT_X2)

    def test_hand_lift_is_a_model(self):
        self.assertTrue(e2.phases_ok(FA_LIFT_X2, 0, 1))
        e = e2.Ext2(2, 3, 2, 0, 1)
        self.assertEqual(e.unsatisfied(e.assignment(FA_LIFT_X2)), [])
        self.assertEqual(e2.sources(FA_LIFT_X2), [0, 2])

    def test_hand_lift_controls(self):
        self.assertNotEqual(e2.Ext2(2, 3, 2, 0, 0).unsatisfied(
            e2.Ext2(2, 3, 2, 0, 0).assignment(FA_LIFT_X2)), [])
        e1 = e2.Ext2(2, 3, 2, 0, 1, max_sources=1)
        self.assertNotEqual(e1.unsatisfied(e1.assignment(FA_LIFT_X2)), [])

    def test_normalise_keeps_hand_lift(self):
        nd, swaps = L.normalise(FA_LIFT_X2)
        self.assertEqual(swaps, 0)
        self.assertEqual(nd, FA_LIFT_X2)
        self.assertTrue(L.first_pair_ok(nd) and L.colex_ok(nd))

    def test_bad_inputs_raise(self):
        with self.assertRaises(L.LiftError):
            L.lift(FA, 0)                       # fan-out 3
        with self.assertRaises(L.LiftError):
            L.lift(FA, 1)                       # fan-out 1
        bad = {"n": 3, "gates": [list(g) for g in FA["gates"]], "outs": FA["outs"]}
        bad["gates"][1] = [2, 3, AND]           # a reader of x2 of AND type
        with self.assertRaises(L.LiftError):
            L.lift(bad, 2)


class Order(unittest.TestCase):
    # n = 2: g0 = XOR(0,1); g1 = AND(0, 2) reads g0; g2 = OR(0,1) does not read
    # g1 and key(g2) = (1,0) < key(g1) = (2,0), so one swap is needed. After it,
    # OR sits at node 3, AND at node 4, and the outputs swap labels.
    DEC = {"n": 2, "gates": [
        {"pair": [0, 1], "f": XOR, "flip": [0, 0]},
        {"pair": [0, 2], "f": AND, "flip": [0, 0]},
        {"pair": [0, 1], "f": OR, "flip": [0, 0]},
    ], "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 4, "neg": 1, "flip": 0}]}

    def test_one_swap(self):
        self.assertFalse(L.colex_ok(self.DEC))
        nd, swaps = L.colex_order(self.DEC)
        self.assertEqual(swaps, 1)
        self.assertTrue(L.colex_ok(nd))
        self.assertEqual([g["f"] for g in nd["gates"]], [XOR, OR, AND])
        self.assertEqual([o["node"] for o in nd["outs"]], [4, 3])
        for r in range(4):
            bits = [(r >> s) & 1 for s in range(2)]
            for p in (0, 1):
                self.assertEqual(e2.run_phase(self.DEC, bits, p), e2.run_phase(nd, bits, p))

    def test_relabel_reorders_operands(self):
        # g3 reads nodes 2 and 3; swapping g0/g1 at nodes 2/3 must keep g3 correct.
        dec = {"n": 2, "gates": [
            {"pair": [0, 1], "f": OR, "flip": [0, 0]},
            {"pair": [0, 1], "f": XOR, "flip": [0, 0]},
            {"pair": [2, 3], "f": [0, 0, 1, 0], "flip": [1, 0]},
        ], "outs": [{"node": 4, "neg": 0, "flip": 0}]}
        before = [[e2.run_phase(dec, [(r >> s) & 1 for s in range(2)], p) for r in range(4)]
                  for p in (0, 1)]
        L.swap_adjacent(dec, 0)
        self.assertEqual(dec["gates"][2], {"pair": [2, 3], "f": [0, 1, 0, 0], "flip": [0, 1]})
        after = [[e2.run_phase(dec, [(r >> s) & 1 for s in range(2)], p) for r in range(4)]
                 for p in (0, 1)]
        self.assertEqual(before, after)

    def test_rename(self):
        dec = {"n": 3, "gates": [{"pair": [1, 2], "f": XOR, "flip": [0, 0]}],
               "outs": [{"node": 3, "neg": 0, "flip": 0}, {"node": 0, "neg": 0, "flip": 0}]}
        nd = L.rename_first_pair(dec)
        self.assertEqual(nd["gates"][0]["pair"], [0, 1])
        self.assertEqual(nd["outs"][1]["node"], 2)   # old input 0 is now input 2


class Canon(unittest.TestCase):
    def test_renaming_invariant(self):
        sw = {"n": 3, "gates": [[0, 1, XOR], [2, 3, XOR], [1, 2, XOR], [3, 5, AND], [1, 6, XOR]],
              "outs": [[4, 0], [7, 0]]}
        self.assertTrue(L.computes(sw, 0))
        self.assertEqual(L.canon(FA), L.canon(sw))


if __name__ == "__main__":
    unittest.main()
