"""Tests for twocol24_sandwich.py (stdlib only). Apache-2.0.
MV2 of Munim, Inc.; made with AI agents working in MV2's name."""
import json
import os
import unittest
from itertools import product

import twocol24_sandwich as w

# The 24 "timeout" lines of results/sum-twocol-search-v1/stdout.txt, verbatim.
STDOUT_LINES = [
    "[shape] P@0+D@0+P@1+P@1+P@1 -> P@0+D@1+P@2 to=8 t=7 m=None timeout",
    "[shape] P@0+P@0+P@0+D@0+P@1 -> P@0+P@1+D@1 to=8 t=7 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@0+P@1 -> P@0+P@0+P@1+P@2 to=8 t=7 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@0+P@1 -> P@0+P@1+P@1+P@1 to=8 t=7 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@0+P@1 -> P@0+P@1+P@1+P@2 to=8 t=7 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@1+P@1 -> P@0+P@0+P@1+P@2 to=8 t=7 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@1+P@1 -> P@0+P@1+P@1+P@2 to=8 t=7 m=None timeout",
    "[shape] P@0+P@0+P@0+P@1+P@1+P@1 -> P@0+P@1+P@1+P@2 to=8 t=7 m=None timeout",
    "[shape] P@0+P@1+P@1+P@1+P@1+P@1 -> P@0+P@1+P@2+P@2 to=8 t=7 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@0+P@1 -> D@0+P@1+P@2 to=9 t=8 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@0+P@1 -> P@0+D@0+P@2 to=9 t=8 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@0+P@1 -> P@0+D@1+P@2 to=9 t=8 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@0+P@1 -> P@0+P@1+D@1 to=9 t=7 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@0+P@1 -> P@0+P@1+D@2 to=9 t=8 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@1+P@1 -> D@0+P@1+P@2 to=9 t=8 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@1+P@1 -> P@0+D@1+P@2 to=9 t=6 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@1+P@1 -> P@0+P@1+D@2 to=9 t=8 m=None timeout",
    "[shape] P@0+P@0+P@0+P@1+P@1+P@1 -> P@0+D@1+P@2 to=9 t=8 m=None timeout",
    "[shape] P@0+P@0+P@0+P@1+P@1+P@1 -> P@0+P@1+D@2 to=9 t=8 m=None timeout",
    "[shape] P@0+P@0+P@1+P@1+P@1+P@1 -> P@0+P@1+D@2 to=9 t=8 m=None timeout",
    "[shape] P@0+D@0+D@0+P@1 -> P@0+P@1+P@2 to=11 t=8 m=None timeout",
    "[shape] P@0+P@1+P@1+P@1+P@1+P@1 -> P@0+P@1+D@2 to=9 t=8 m=None timeout",
    "[shape] P@0+P@0+P@0+D@0+P@1 -> P@0+P@1+P@2 to=12 t=8 m=None timeout",
    "[shape] P@0+P@0+P@0+P@0+P@0+P@1 -> P@0+P@1+P@2 to=13 t=8 m=None timeout",
]

# Hand-derived before the code ran:
# id: (a, b, #D_in, s_max, DEC, lb_sandwich, threshold, status, window)
EXPECTED = {
    1: (3, 3, 1, 8, 3, 6, 13, "closed_if_L3_3_ge_13", [8, 8]),
    2: (5, 1, 1, 8, 4, 7, 14, "closed_if_L5_1_ge_14", [8, 8]),
    3: (5, 1, 0, 8, 5, 7, 14, "closed_if_L5_1_ge_14", [8, 8]),
    4: (5, 1, 0, 8, 5, 7, 14, "closed_if_L5_1_ge_14", [8, 8]),
    5: (5, 1, 0, 8, 3, 9, 12, "closed", None),
    6: (4, 2, 0, 8, 6, 5, 15, "closed_if_L4_2_ge_15", [8, 8]),
    7: (4, 2, 0, 8, 4, 7, 13, "closed_if_L4_2_ge_13", [8, 8]),
    8: (3, 3, 0, 8, 4, 6, 13, "closed_if_L3_3_ge_13", [8, 8]),
    9: (1, 5, 0, 8, 2, 9, 11, "closed", None),
    10: (5, 1, 0, 9, 4, 8, 14, "closed_if_L5_1_ge_14", [9, 9]),
    11: (5, 1, 0, 9, 4, 8, 14, "closed_if_L5_1_ge_14", [9, 9]),
    12: (5, 1, 0, 9, 2, 10, 12, "closed", None),
    13: (5, 1, 0, 9, 4, 8, 14, "closed_if_L5_1_ge_14", [8, 9]),
    14: (5, 1, 0, 9, 0, 12, 10, "closed", None),
    15: (4, 2, 0, 9, 5, 6, 15, "closed_if_L4_2_ge_15", [9, 9]),
    16: (4, 2, 0, 9, 3, 8, 13, "closed_if_L4_2_ge_13", [8, 9]),
    17: (4, 2, 0, 9, 1, 10, 11, "closed", None),
    18: (3, 3, 0, 9, 3, 7, 13, "closed_if_L3_3_ge_13", [9, 9]),
    19: (3, 3, 0, 9, 1, 9, 11, "closed_if_L3_3_ge_11", [9, 9]),
    20: (2, 4, 0, 9, 1, 10, 11, "closed", None),
    21: (5, 1, 2, 11, 0, 10, 14, "closed_if_L5_1_ge_14", [10, 11]),
    22: (1, 5, 0, 9, 1, 10, 11, "closed", None),
    23: (5, 1, 1, 12, 0, 11, 14, "closed_if_L5_1_ge_14", [11, 12]),
    24: (5, 1, 0, 13, 0, 12, 14, "closed_if_L5_1_ge_14", [12, 13]),
}

EXPECTED_COUNTS = {
    "closed": 7,
    "closed_if_L5_1_ge_14": 9,
    "closed_if_L4_2_ge_13": 2,
    "closed_if_L4_2_ge_15": 2,
    "closed_if_L3_3_ge_13": 3,
    "closed_if_L3_3_ge_11": 1,
}


def ba(bits0, bits1):
    """BA(a, b): sum of the weight-0 bits plus twice the sum of the weight-1 bits."""
    return sum(bits0) + 2 * sum(bits1)


class ShapeListTests(unittest.TestCase):
    def test_shapes_are_search3_open_shapes(self):
        self.assertEqual(len(w.SHAPES), 24)
        self.assertEqual([s[0] for s in w.SHAPES], list(range(1, 25)))
        for shape, line in zip(w.SHAPES, STDOUT_LINES):
            parts = line.split()
            self.assertEqual(parts[0], "[shape]")
            self.assertEqual(parts[2], "->")
            self.assertEqual(shape[1], parts[1], shape[0])
            self.assertEqual(shape[2], parts[3], shape[0])
            self.assertEqual(shape[3], int(parts[5][2:]), shape[0])
            s_max = w.s_max_of(w.parse(shape[1]), w.parse(shape[2]))
            self.assertEqual(s_max, int(parts[4][3:]), shape[0])

    def test_shapes_are_distinct(self):
        keys = set((s[1], s[2]) for s in w.SHAPES)
        self.assertEqual(len(keys), 24)


class DecoderTests(unittest.TestCase):
    def test_every_decoder_is_correct(self):
        for shape in w.SHAPES:
            sid, ins, outs = shape[0], shape[1], shape[2]
            gates, ys = shape[4]
            a, b, _n_d = w.composite(w.parse(ins))
            ok, bad = w.check_decoder(a + 2 * b, w.parse(outs), gates, ys)
            self.assertTrue(ok, "shape %d (%s): %r" % (sid, outs, bad))

    def test_broken_decoders_are_caught(self):
        groups = w.parse("P@0+P@1+P@1+P@2")
        gates, ys = w.DEC_P_PP_P
        # the OR trick is only valid up to 7
        self.assertTrue(w.check_decoder(7, groups, gates, ys)[0])
        self.assertFalse(w.check_decoder(8, groups, gates, ys)[0])
        groups = w.parse("P@0+P@1+D@2")
        # the free decoder holds up to 7, not up to 8
        self.assertTrue(w.check_decoder(7, groups, [], ["g0", "g1", "g2x"])[0])
        self.assertFalse(w.check_decoder(8, groups, [], ["g0", "g1", "g2x"])[0])
        # reading the wrong wire of the pair is caught
        self.assertFalse(w.check_decoder(7, groups, [], ["g0", "g1", "g2p"])[0])
        # AND instead of XOR in the carry chain is caught
        bad = [("e", "ANDN", "g1p", "g1x"), ("y2", "AND", "e", "g2"),
               ("y3", "AND", "e", "g2")]
        self.assertFalse(w.check_decoder(9, w.parse("P@0+D@1+P@2"), bad,
                                         ["g0", "g1x", "y2", "y3"])[0])

    def test_value_range_must_be_covered(self):
        # three plain outputs cannot show 8, so a cap of 8 must fail
        self.assertFalse(w.check_decoder(8, w.parse("P@0+P@1+P@2"), [],
                                         ["g0", "g1", "g2"])[0])


class LowerBoundTests(unittest.TestCase):
    def test_lower_bound_values(self):
        self.assertEqual(w.LB_VALUES, {(5, 1): 12, (4, 2): 11, (3, 3): 10,
                                       (2, 4): 11, (1, 5): 11})

    def test_identifying_two_weight0_bits_gives_a_weight1_bit(self):
        # BA(2, 4) with v := u is 2 * (u + count of 4): it counts 5 bits.
        for bits in product((0, 1), repeat=5):
            u, xs = bits[0], bits[1:]
            self.assertEqual(ba([u, u], xs), 2 * (u + sum(xs)))
        # BA(3, 3) with w := 0 and v := u is 2 * (u + count of 3): 4 bits.
        for bits in product((0, 1), repeat=4):
            u, xs = bits[0], bits[1:]
            self.assertEqual(ba([0, u, u], xs), 2 * (u + sum(xs)))

    def test_fixing_weight1_bits_leaves_sum(self):
        for bits in product((0, 1), repeat=5):
            self.assertEqual(ba(bits, [0]), sum(bits))
        for bits in product((0, 1), repeat=4):
            self.assertEqual(ba(bits, [0, 0]), sum(bits))

    def test_upper_bound_14_for_ba_5_1(self):
        # SUM_5's three output bits s0, s1, s2 plus three gates give count + 2b.
        for count in range(6):
            s0, s1, s2 = count & 1, (count >> 1) & 1, (count >> 2) & 1
            for b in (0, 1):
                y = s0 + 2 * (s1 ^ b) + 4 * (s2 | (s1 & b))
                self.assertEqual(y, count + 2 * b, (count, b))


class TableTests(unittest.TestCase):
    def test_table_matches_hand_derivation(self):
        rows = dict((r["id"], r) for r in w.table())
        self.assertEqual(sorted(rows), list(range(1, 25)))
        for sid, exp in EXPECTED.items():
            a, b, n_d, s_max, dec, lb, thr, status, window = exp
            r = rows[sid]
            self.assertEqual((r["a"], r["b"], r["n_d_in"]), (a, b, n_d), sid)
            self.assertEqual(r["s_max"], s_max, sid)
            self.assertEqual(r["dec"], dec, sid)
            self.assertEqual(r["lb_sandwich"], lb, sid)
            self.assertEqual(r["threshold"], thr, sid)
            self.assertEqual(r["status"], status, sid)
            self.assertEqual(r["window"], window, sid)
            self.assertEqual(r["max_value"], a + 2 * b, sid)

    def test_counts(self):
        self.assertEqual(w.counts_of(w.table()), EXPECTED_COUNTS)
        closed = [r["id"] for r in w.table() if r["status"] == "closed"]
        self.assertEqual(closed, [5, 9, 12, 14, 17, 20, 22])

    def test_nine_shapes_hinge_on_ba_5_1_at_14(self):
        hinge = [2, 3, 4, 10, 11, 13, 21, 23, 24]
        lbv = dict(w.LB_VALUES)
        lbv[(5, 1)] = 14
        rows = dict((r["id"], r) for r in w.table(lbv))
        for sid in hinge:
            self.assertEqual(rows[sid]["status"], "closed", sid)
        lbv[(5, 1)] = 13
        rows = dict((r["id"], r) for r in w.table(lbv))
        for sid in hinge:
            self.assertNotEqual(rows[sid]["status"], "closed", sid)
        closed13 = [r["id"] for r in w.table(lbv) if r["status"] == "closed"]
        self.assertEqual(closed13, [5, 9, 12, 14, 17, 20, 22])

    def test_published_json_matches(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results", "twocol24-sandwich", "twocol24.json")
        if not os.path.exists(path):
            self.skipTest("results file not present next to this test")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        rows = dict((r["id"], r) for r in w.table())
        self.assertEqual(len(data["shapes"]), 24)
        for r in data["shapes"]:
            for key in ("inputs", "outputs", "a", "b", "max_value", "n_d_in", "s_max",
                        "sat_no_circuit_up_to", "dec", "lb_composite", "lb_sandwich",
                        "threshold", "status", "window"):
                self.assertEqual(r[key], rows[r["id"]][key], (r["id"], key))
            self.assertTrue(r["decoder_checked"], r["id"])
        self.assertEqual(data["counts"], EXPECTED_COUNTS)


if __name__ == "__main__":
    unittest.main()
