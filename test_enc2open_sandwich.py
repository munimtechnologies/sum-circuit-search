"""Tests for enc2open_sandwich.py (stdlib only). Apache-2.0.
MV2 of Munim, Inc.; made with AI agents working in MV2's name."""
import json
import os
import unittest
from itertools import product

import enc2open_sandwich as e

# The 12 "timeout" lines of results/sum-enc-search-v2/stdout.txt for consumer
# blocks with binary outputs, verbatim (lines 502, 506, 981, 984, 987, 1462,
# 1465, 1467, 1943, 1946, 2449, 2452).
STDOUT_LINES = [
    "[shape] L3a consumer L3a@0+L3a@0 -> P@0+P@1+P@2  to=9  t=8  m=None  timeout",
    "[shape] L3a consumer L3a@0+P@0+D@0 -> P@0+P@1+P@2  to=10  t=8  m=None  timeout",
    "[shape] L3b consumer L3b@0+L3b@0 -> P@0+P@1+P@2  to=9  t=8  m=None  timeout",
    "[shape] L3b consumer L3b@0+P@0+D@0 -> P@0+P@1+P@2  to=10  t=8  m=None  timeout",
    "[shape] L3b consumer L3b@0+P@0+P@0+P@0 -> P@0+P@1+P@2  to=11  t=8  m=None  timeout",
    "[shape] L3c consumer L3c@0+L3c@0 -> P@0+P@1+P@2  to=9  t=8  m=None  timeout",
    "[shape] L3c consumer L3c@0+P@0+D@0 -> P@0+P@1+P@2  to=10  t=8  m=None  timeout",
    "[shape] L3c consumer L3c@0+P@0+P@0+P@0 -> P@0+P@1+P@2  to=11  t=8  m=None  timeout",
    "[shape] L3d consumer L3d@0+L3d@0 -> P@0+P@1+P@2  to=9  t=8  m=None  timeout",
    "[shape] L3d consumer L3d@0+P@0+D@0 -> P@0+P@1+P@2  to=10  t=8  m=None  timeout",
    "[shape] L3e consumer L3e@0+P@0+D@0 -> P@0+P@1+P@2  to=9  t=8  m=None  timeout",
    "[shape] L3e consumer L3e@0+P@0+P@0+P@0 -> P@0+P@1+P@2  to=10  t=8  m=None  timeout",
]
# The two consumer blocks with binary outputs that results.json lists with
# "no_circuit_up_to": -1 (never tried), with their s_max.
UNTRIED = [("L3a@0+P@0+P@0+P@0", 11), ("L3d@0+P@0+P@0+P@0", 11)]

# Hand-derived before the code ran:
# id: (s_max, lb, status, window, sum6_size_if_profitable)
EXPECTED = {
    1: (9, 11, "closed", None, 13),
    2: (10, 11, "closed", None, 13),
    3: (11, 12, "closed", None, 13),
    4: (9, 9, "closed_if_SUM6_ge_14", [9, 9], 13),
    5: (10, 10, "closed_if_SUM6_ge_14", [10, 10], 13),
    6: (11, 11, "closed_if_SUM6_ge_14", [11, 11], 13),
    7: (9, 9, "closed_if_SUM6_ge_14", [9, 9], 13),
    8: (10, 10, "closed_if_SUM6_ge_14", [10, 10], 13),
    9: (11, 11, "closed_if_SUM6_ge_14", [11, 11], 13),
    10: (9, 9, "closed_if_SUM6_ge_14", [9, 9], 13),
    11: (10, 10, "closed_if_SUM6_ge_14", [10, 10], 13),
    12: (11, 11, "closed_if_SUM6_ge_14", [11, 11], 13),
    13: (9, 9, "closed_if_SUM6_ge_14", [9, 9], 13),
    14: (10, 10, "closed_if_SUM6_ge_14", [10, 10], 13),
}
EXPECTED_COUNTS = {"closed": 3, "closed_if_SUM6_ge_14": 11}

# id: [(m, gain, cost, bound), ...] for the all-encoder route, then the fix route.
EXPECTED_ROUTES = {
    1: [(6, 0, 4, 9), (4, 2, 0, 11)],
    2: [(6, 0, 3, 10), (4, 2, 0, 11)],
    3: [(6, 0, 2, 11), (5, 1, 0, 12)],
    4: [(6, 0, 4, 9)],
    5: [(6, 0, 3, 10)],
    6: [(6, 0, 2, 11)],
    13: [(6, 0, 4, 9)],
    14: [(6, 0, 3, 10)],
}


class ShapeListTests(unittest.TestCase):
    def test_blocks_match_search2_output(self):
        listed = {}
        for line in STDOUT_LINES:
            parts = line.split()
            self.assertEqual(parts[0], "[shape]")
            self.assertEqual(parts[2], "consumer")
            self.assertEqual(parts[4], "->")
            self.assertEqual(parts[5], "P@0+P@1+P@2")
            self.assertEqual(parts[9], "timeout")
            listed[parts[3]] = (int(parts[6][3:]), int(parts[7][2:]))
        for ins, s_max in UNTRIED:
            listed[ins] = (s_max, -1)
        self.assertEqual(len(listed), 14)
        mine = dict((b[1], (b[2], b[3])) for b in e.BLOCKS)
        self.assertEqual(mine, listed)
        self.assertEqual([b[0] for b in e.BLOCKS], list(range(1, 15)))

    def test_s_max_from_the_potentials(self):
        for b in e.BLOCKS:
            s = e.s_max_of(e.parse(b[1]), e.parse(e.OUTPUTS))
            self.assertEqual(s, b[2], b[1])


class CodeTests(unittest.TestCase):
    def test_codes_are_bijections(self):
        for kind in e.CODES:
            self.assertEqual(len(e.DECODE[kind]), 2 ** e.n_bits(kind), kind)

    def test_code_definitions(self):
        # L3e = (p^q, p^r, p^q^r): p = w0^w1^w2
        for p, q, r in product((0, 1), repeat=3):
            self.assertEqual(e.wires_of("L3e", (p, q, r)), (p ^ q, p ^ r, p ^ q ^ r))
            self.assertEqual(e.wires_of("L3d", (p, q, r)), (p, p ^ q, q ^ r))
            self.assertEqual(e.wires_of("L3b", (p, q, r)), (p, q, p ^ q ^ r))

    def test_encoders(self):
        for kind in e.ENC:
            self.assertTrue(e.check_encoder(kind), kind)
        self.assertEqual(dict((k, len(v[0])) for k, v in e.ENC.items()),
                         {"D": 1, "L3a": 2, "L3b": 2, "L3c": 2, "L3d": 2, "L3e": 3})

    def test_fixes(self):
        for kind in e.FIX:
            self.assertTrue(e.check_fix(kind), kind)

    def test_broken_fix_is_caught(self):
        # fixing p in L3b leaves (q, q^r): a pair code, not two plain bits
        saved = e.FIX.get("L3b")
        e.FIX["L3b"] = ([0], [1, 2])
        try:
            self.assertFalse(e.check_fix("L3b"))
        finally:
            if saved is None:
                del e.FIX["L3b"]
            else:
                e.FIX["L3b"] = saved

    def test_broken_encoder_is_caught(self):
        saved = e.ENC["L3e"]
        e.ENC["L3e"] = ([("x0", "b0", "b1"), ("x1", "b0", "b2"), ("x2", "x0", "b1")],
                        ["x0", "x1", "x2"])
        try:
            self.assertFalse(e.check_encoder("L3e"))
        finally:
            e.ENC["L3e"] = saved


class TableTests(unittest.TestCase):
    def test_every_route_is_checked(self):
        for row, b in zip(e.table(), e.BLOCKS):
            groups = e.parse(b[1])
            for r in row["routes"]:
                self.assertTrue(e.check_route(groups, r["route"]), (b[0], r["route"]))

    def test_table_matches_hand_derivation(self):
        rows = dict((r["id"], r) for r in e.table())
        self.assertEqual(sorted(rows), list(range(1, 15)))
        for sid, exp in EXPECTED.items():
            s_max, lb, status, window, s6 = exp
            r = rows[sid]
            self.assertEqual(r["s_max"], s_max, sid)
            self.assertEqual(r["lb"], lb, sid)
            self.assertEqual(r["status"], status, sid)
            self.assertEqual(r["window"], window, sid)
            self.assertEqual(r["sum6_size_if_profitable"], s6, sid)
        for sid, exp in EXPECTED_ROUTES.items():
            got = [(r["m"], r["gain"], r["cost"], r["bound"]) for r in rows[sid]["routes"]]
            self.assertEqual(got, exp, sid)

    def test_counts(self):
        self.assertEqual(e.counts_of(e.table()), EXPECTED_COUNTS)
        closed = [r["id"] for r in e.table() if r["status"] == "closed"]
        self.assertEqual(closed, [1, 2, 3])

    def test_all_close_if_sum6_is_14(self):
        self.assertEqual(e.counts_of(e.table(14)), {"closed": 14})

    def test_published_json_matches(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results", "enc2open-sandwich", "enc2open.json")
        if not os.path.exists(path):
            self.skipTest("results file not present next to this test")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        rows = dict((r["id"], r) for r in e.table())
        self.assertEqual(len(data["blocks"]), 14)
        for r in data["blocks"]:
            for key in ("inputs", "outputs", "s_max", "sat_no_circuit_up_to", "lb",
                        "status", "window", "sum6_size_if_profitable"):
                self.assertEqual(r[key], rows[r["id"]][key], (r["id"], key))
        self.assertEqual(data["counts"], EXPECTED_COUNTS)


if __name__ == "__main__":
    unittest.main()
