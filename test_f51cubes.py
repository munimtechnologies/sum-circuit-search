# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Tests for job_f51cubes.py (needs stagecore.py next to it and python-sat)."""
import unittest
from itertools import permutations

import job_f51cubes as J
import stagecore as sc


def or_circuit_0100():
    # gate 2: (not x0) and x1 ; gate 3: x0 or gate2  ==  x0 or x1
    return {"n": 2, "gates": [[0, 1, [0, 1, 0, 0]], [0, 2, [0, 1, 1, 1]]], "outs": [[3, 0]]}


def or_relation():
    return 2, 1, [(r, frozenset([(1 if r else 0,)])) for r in range(4)]


class TestCubes(unittest.TestCase):
    def test_counts_and_distinct(self):
        for n, want in ((3, 120), (4, 200), (5, 300)):
            cs = J.cubes(n)
            self.assertEqual(len(cs), want)
            self.assertEqual(len(set(cs)), want)
            for (j0, k0, f0), (j1, k1, f1) in cs:
                self.assertEqual((j0, k0), (0, 1))
                self.assertIn(list(f0), [list(f) for f in J.FIRST_FS])
                self.assertTrue(0 <= j1 < k1 <= n)

    def test_offset_relation_matches_stagecore(self):
        for k in (3, 4, 5):
            self.assertEqual(J.offset_relation(k, 0, 3), sc.sum_relation(k, 3))

    def test_reference_circuit(self):
        self.assertTrue(J.computes_offset(J.F41_NINE, 4, 1))
        n, m, rows = J.relation("f41")
        self.assertTrue(sc.check_relation(n, m, rows, J.F41_NINE))
        self.assertFalse(J.computes_offset(J.F41_NINE, 4, 0))

    def test_canonical_covers_every_relabelling(self):
        n, m, rows = J.relation("f41")
        allc = set(J.cubes(4))
        for p in permutations(range(4)):
            c = J.canonical(J.relabel_inputs(J.F41_NINE, list(p)))
            self.assertTrue(J.computes_offset(c, 4, 1))
            self.assertTrue(sc.check_relation(n, m, rows, c))
            self.assertEqual(c["gates"][0][:2], [0, 1])
            self.assertIn(J.cube_of(c), allc)

    def test_canonical_turns_0100_into_0010(self):
        circ = or_circuit_0100()
        n, m, rows = or_relation()
        self.assertTrue(sc.check_relation(n, m, rows, circ))
        c = J.canonical(circ)
        self.assertEqual(c["gates"][0], [0, 1, [0, 0, 1, 0]])
        self.assertTrue(sc.check_relation(n, m, rows, c))

    def test_cube_units_match_the_circuit(self):
        n, m, rows = J.relation("f41")
        e = sc.encode_relation(n, m, rows, 9, all_used=True)
        for p in [(0, 1, 2, 3), (3, 2, 1, 0), (2, 0, 3, 1)]:
            c = J.canonical(J.relabel_inputs(J.F41_NINE, list(p)))
            asg = sc.assignment_from_circuit(e, c)
            own = J.cube_of(c)
            units = [[l] for l in J.cube_lits(e, own)]
            self.assertEqual(sc.unsatisfied(e.clauses + units, asg), [])
            for other in J.cubes(4):
                if other == own:
                    continue
                bad = sc.unsatisfied([[l] for l in J.cube_lits(e, other)], asg)
                self.assertTrue(bad, other)

    def test_small_end_to_end(self):
        n = 3
        unsat = [J.solve_cube("sum3", 4, i) for i in range(len(J.cubes(n)))]
        self.assertTrue(all(not r["sat"] for r in unsat))
        sat = [J.solve_cube("sum3", 5, i) for i in range(len(J.cubes(n)))]
        found = [r for r in sat if r["sat"]]
        self.assertTrue(found)
        self.assertTrue(all(r["verified"] for r in found))

    def test_verdict(self):
        def fam(all_unsat=False, sat=False, bad=False):
            t = {"unsat": 1}
            if sat:
                t["sat_verified"] = 1
            if bad:
                t["sat_BAD"] = 1
            return {"tally": t, "all_unsat": all_unsat, "any_sat_verified": sat}
        ok = {"sum3@4": fam(all_unsat=True), "sum3@5": fam(sat=True), "sum4@9": fam(sat=True),
              "f41@9": fam(sat=True), "sum4@8": fam(all_unsat=True)}
        self.assertEqual(J.verdict(dict(ok, **{"f51@11": fam(all_unsat=True)})),
                         "F51_GE_12_SO_SUM6_GE_14")
        self.assertEqual(J.verdict(dict(ok, **{"f51@11": fam(sat=True)})), "F51_EQ_11")
        self.assertEqual(J.verdict(dict(ok, **{"f51@11": fam()})), "PARTIAL")
        self.assertEqual(J.verdict(dict(ok, **{"f51@11": fam(bad=True)})), "BUG_OR_ERROR")
        self.assertEqual(J.verdict(dict(ok, **{"sum4@8": fam(sat=True), "f51@11": fam()})),
                         "CONTROL_CONFLICT")
        self.assertEqual(J.verdict(dict(ok, **{"f41@9": fam(), "f51@11": fam()})),
                         "CONTROL_UNDECIDED")


if __name__ == "__main__":
    unittest.main()
