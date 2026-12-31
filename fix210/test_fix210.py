# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests of fix210.py (standard library only)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fix210 as fx  # noqa: E402

U = fx.UNSAT
T = fx.TIMEOUT


class TestCovers(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(fx.BASE_DONE), 15)
        self.assertEqual(len(fx.BASE_OPEN), 1)
        self.assertEqual(len(fx.P12_DONE), 13)
        self.assertEqual(len(fx.P12_OPEN), 3)
        self.assertEqual(len(fx.PCUT_CUBES), 4)
        self.assertEqual(len(fx.PARENT_CNC), 10)

    def test_open_cubes_lie_in_the_hard_branch(self):
        for c in list(fx.BASE_OPEN) + list(fx.P12_OPEN) + list(fx.PCUT_CUBES):
            self.assertTrue(fx.in_region(c, fx.HARD), c)
        self.assertEqual(len(fx.outside(fx.BASE_DONE, fx.HARD)), 12)
        self.assertEqual(len(fx.outside(fx.P12_DONE, fx.HARD)), 12)

    def test_every_route_is_a_partition(self):
        c = fx.check_covers()
        self.assertEqual(sorted(c), ["base_own", "base_pcut_route", "p12_own", "p12_pcut_route"])
        for name, rec in c.items():
            print("COVER %s %s" % (name, rec))
            self.assertTrue(rec["complete"], name)
            self.assertTrue(rec["disjoint"], name)

    def test_cover_sees_gaps_and_overlaps(self):
        r = fx.cover([(1, 2), (1, -2)])
        self.assertFalse(r["complete"])
        self.assertTrue(r["disjoint"])
        r = fx.cover([(1,), (-1,), (1, 2)])
        self.assertTrue(r["complete"])
        self.assertFalse(r["disjoint"])
        r = fx.cover(list(fx.P12_DONE))  # without its open cubes: a gap
        self.assertFalse(r["complete"])


class TestSettle(unittest.TestCase):
    def s(self, b1, p1, b2, p2):
        return fx.settle({"base": b1, "p12": p1}, {"base": b2, "p12": p2})

    def test_p_effect(self):
        r = self.s([U, U, U, T], [U] * 4, [T], [T, T, T])
        self.assertEqual(r["verdict"], "P_EFFECT")
        self.assertTrue(r["p12_closes_210"])
        self.assertFalse(r["base_closes_210"])

    def test_split_effect(self):
        r = self.s([U] * 4, [U] * 4, [U], [U, U, U])
        self.assertEqual(r["verdict"], "SPLIT_EFFECT")
        self.assertTrue(r["p12_closes_210"] and r["base_closes_210"])

    def test_neither_at_300_but_long_closes(self):
        r = self.s([T] * 4, [U, U, U, T], [U], [U, U, U])
        self.assertEqual(r["verdict"], "NEITHER_300")
        self.assertTrue(r["base_closes_210"])
        self.assertTrue(r["p12_closes_210"])
        self.assertTrue(r["p12_own_split_long"])
        self.assertFalse(r["p12_pcut_split_300"])

    def test_p12_weaker(self):
        r = self.s([U] * 4, [U, T, U, U], [T], [U, T, U])
        self.assertEqual(r["verdict"], "P12_WEAKER")
        self.assertFalse(r["p12_closes_210"])
        self.assertTrue(r["base_closes_210"])

    def test_order_bug_found_error(self):
        self.assertEqual(self.s([U] * 4, [U, "sat_BAD", U, U], [U], [U] * 3)["verdict"], "BUG")
        self.assertEqual(self.s([U] * 4, [U] * 4, ["sat_verified"], [U] * 3)["verdict"], "FOUND")
        self.assertEqual(self.s([U] * 4, [U] * 4, [U], [U, "error", U])["verdict"], "ERROR")
        self.assertEqual(self.s([U] * 4, [U] * 4, ["not_run"], [U] * 3)["verdict"], "ERROR")
        self.assertEqual(self.s(["conflict"] * 4, [U] * 4, ["sat_verified"], [U] * 3)["verdict"],
                         "BUG")

    def test_short_lists_never_close(self):
        r = self.s([U] * 3, [U] * 3, [], [U, U])
        self.assertFalse(r["base_closes_210"])
        self.assertFalse(r["p12_closes_210"])
        self.assertEqual(r["verdict"], "NEITHER_300")


if __name__ == "__main__":
    unittest.main()
