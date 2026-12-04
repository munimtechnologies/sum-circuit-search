# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Tests for job_f51symcubes.py (needs job_f51cubes.py, stagecore.py and python-sat).

Expected cube counts, worked out by hand (orbits of gate n + 1 under the
relabellings that fix gate n = (0, 1, f0)):
  n = 3: f0 asymmetric 6 pairs x 5 = 30; f0 symmetric 4 + 5 + 5 + 5 = 19; 30 + 3 * 19 = 87.
  n = 4 and n = 5: asymmetric 5+5+5+4+5+5+5 = 34; symmetric 4+5+4+5+5 = 23; 34 + 69 = 103.
"""
import random
import unittest
from itertools import permutations

import job_f51cubes as base
import job_f51symcubes as J
import stagecore as sc


def random_circuit(rng, n, size):
    gates = []
    for g in range(n, n + size):
        k = rng.randrange(1, g)
        j = rng.randrange(0, k)
        gates.append([j, k, list(rng.choice(J.ALL_FS))])
    return {"n": n, "gates": gates, "outs": [[n + size - 1, 0]]}


class TestSymCubes(unittest.TestCase):
    def test_counts(self):
        for n, want in ((3, 87), (4, 103), (5, 103)):
            cs = J.sym_cubes(n)
            self.assertEqual(len(cs), want, n)
            self.assertEqual(len(set(cs)), want)
            self.assertTrue(set(cs) <= set(base.cubes(n)))

    def test_every_v1_cube_has_a_rep(self):
        for n in (3, 4, 5):
            reps = set(J.sym_cubes(n))
            seen = set()
            for c in base.cubes(n):
                r = J.rep_of(c, n)
                self.assertIn(r, reps)
                seen.add(r)
            self.assertEqual(seen, reps)

    def test_group_keeps_gate_n(self):
        for n in (3, 4, 5):
            for f0 in J.FIRST_FS:
                G = J.group(n, f0)
                fact = 1
                for i in range(2, n - 1):
                    fact *= i
                self.assertEqual(len(G), (2 if J.is_symmetric(f0) else 1) * fact)
                self.assertEqual(len(set(map(tuple, G))), len(G))
                for p in G:
                    self.assertEqual(sorted(p), list(range(n)))
                    self.assertEqual(J.image_gate((0, 1, tuple(f0)), p, n), (0, 1, tuple(f0)))

    def test_group_sizes(self):
        self.assertEqual(len(J.group(5, base.XOR)), 12)
        self.assertEqual(len(J.group(5, [0, 0, 1, 0])), 6)
        self.assertEqual(len(J.group(4, base.AND)), 4)
        self.assertEqual(len(J.group(3, [0, 0, 1, 0])), 1)

    def test_canonical2_on_reference(self):
        n, m, rows = base.relation("f41")
        reps = set(J.sym_cubes(4))
        for p in permutations(range(4)):
            c = J.canonical2(base.relabel_inputs(base.F41_NINE, list(p)))
            self.assertTrue(base.computes_offset(c, 4, 1))
            self.assertTrue(sc.check_relation(n, m, rows, c))
            self.assertIn(base.cube_of(c), reps)

    def test_canonical2_on_random_circuits(self):
        rng = random.Random(20261204)
        for n in (3, 4, 5):
            reps = set(J.sym_cubes(n))
            for _ in range(60):
                circ = random_circuit(rng, n, rng.randrange(2, 7))
                for p in permutations(range(n)):
                    c = J.canonical2(base.relabel_inputs(circ, list(p)))
                    self.assertIn(base.cube_of(c), reps)
                    self.assertEqual(len(c["gates"]), len(circ["gates"]))
                    # c is an input relabelling of circ: same multiset of outputs over all rows
                    outs = sorted(tuple(base.evaluate(circ, [(r >> i) & 1 for i in range(n)]))
                                  for r in range(1 << n))
                    outs2 = sorted(tuple(base.evaluate(c, [(r >> i) & 1 for i in range(n)]))
                                   for r in range(1 << n))
                    self.assertEqual(outs, outs2)

    def test_relabelling_is_a_relabelling(self):
        # canonical2(C) computes C's function on relabelled inputs; for the
        # symmetric F(4,1) that means the same relation (checked above); here an
        # asymmetric gate first: (not x0) and x1, then OR with x2.
        circ = {"n": 3, "gates": [[0, 1, [0, 1, 0, 0]], [1, 2, [0, 1, 1, 1]], [2, 4, [0, 1, 1, 0]]],
                "outs": [[5, 0]]}
        c = J.canonical2(circ)
        self.assertEqual(c["gates"][0][:2], [0, 1])
        self.assertIn(list(c["gates"][0][2]), [list(f) for f in J.FIRST_FS])
        ones = [sum(base.evaluate(circ, [(r >> i) & 1 for i in range(3)])) for r in range(8)]
        ones2 = [sum(base.evaluate(c, [(r >> i) & 1 for i in range(3)])) for r in range(8)]
        self.assertEqual(sorted(ones), sorted(ones2))

    def test_sub_cubes(self):
        for n, want in ((3, 50), (4, 75), (5, 105)):
            c = J.sym_cubes(n)[0]
            subs = J.sub_cubes(n, c)
            self.assertEqual(len(subs), want)
            self.assertEqual(len(set(subs)), want)
            for s3 in subs:
                self.assertEqual(s3[:2], tuple(c))
                j2, k2, _f = s3[2]
                self.assertTrue(0 <= j2 < k2 <= n + 1)

    def test_work_items_and_shards(self):
        items = J.work_items(5)
        self.assertEqual(len(items), 103)
        self.assertEqual(items[0][0], "0")
        items2 = J.work_items(5, [0, 7])
        self.assertEqual(len(items2), 103 - 2 + 2 * 105)
        self.assertEqual(J.cube_by_id(5, "7.3"), J.sub_cubes(5, J.sym_cubes(5)[7])[3])
        self.assertEqual(J.cube_by_id(5, "12"), tuple(J.sym_cubes(5)[12]))
        for cid, c in items2:
            self.assertEqual(J.cube_by_id(5, cid), tuple(c))
        parts = [J.shard(items2, a, 3) for a in range(3)]
        ids = [cid for p in parts for cid, _c in p]
        self.assertEqual(sorted(ids), sorted(cid for cid, _c in items2))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(J.parse_shard("1/3"), (1, 3))
        for bad in ("3/3", "-1/2", "0/0"):
            with self.assertRaises(ValueError):
                J.parse_shard(bad)

    def test_cube_units_match_the_circuit(self):
        n, m, rows = base.relation("f41")
        e = sc.encode_relation(n, m, rows, 9, all_used=True)
        reps = J.sym_cubes(4)
        for p in [(0, 1, 2, 3), (3, 2, 1, 0), (2, 0, 3, 1)]:
            c = J.canonical2(base.relabel_inputs(base.F41_NINE, list(p)))
            asg = sc.assignment_from_circuit(e, c)
            own = tuple(base.cube_of(c))
            self.assertEqual(sc.unsatisfied(e.clauses + [[l] for l in J.cube_lits(e, own)], asg), [])
            for other in reps:
                if tuple(other) == own:
                    continue
                self.assertTrue(sc.unsatisfied([[l] for l in J.cube_lits(e, other)], asg), other)
            own3 = J.prefix(c, 3)
            subs = J.sub_cubes(4, own)
            self.assertIn(own3, subs)
            for other in subs:
                bad = sc.unsatisfied([[l] for l in J.cube_lits(e, other)], asg)
                self.assertEqual(bad == [], other == own3, other)

    def test_small_end_to_end(self):
        ids = [cid for cid, _c in J.work_items(3)]
        unsat = [J.solve_cube("sum3", 4, cid) for cid in ids]
        self.assertTrue(all(not r["sat"] for r in unsat))
        sat = [J.solve_cube("sum3", 5, cid) for cid in ids]
        found = [r for r in sat if r["sat"]]
        self.assertTrue(found)
        self.assertTrue(all(r["verified"] for r in found))
        # the split of a SAT cube has a SAT sub-cube; the split of cube 0 at 4 gates is all UNSAT
        top = found[0]["cube"]
        subs = [J.solve_cube("sum3", 5, "%s.%d" % (top, j)) for j in range(50)]
        self.assertTrue(any(r["sat"] and r["verified"] for r in subs))
        self.assertTrue(all(not J.solve_cube("sum3", 4, "0.%d" % j)["sat"] for j in range(50)))

    def test_verdict(self):
        def fam(all_unsat=False, sat=False):
            t = {"unsat": 1}
            if sat:
                t["sat_verified"] = 1
            return {"tally": t, "all_unsat": all_unsat, "any_sat_verified": sat}
        ok = {"sum3@4": fam(all_unsat=True), "sum3@5": fam(sat=True), "sum4@9": fam(sat=True),
              "f41@9": fam(sat=True), "sum4@8": fam(all_unsat=True)}
        self.assertEqual(J.verdict(dict(ok, **{"f51@11": fam(all_unsat=True)}), True),
                         "F51_GE_12_SO_SUM6_GE_14")
        self.assertEqual(J.verdict(dict(ok, **{"f51@11": fam(all_unsat=True)}), False),
                         "SHARD_ALL_UNSAT")
        self.assertEqual(J.verdict(dict(ok, **{"f51@11": fam(sat=True)}), False), "F51_EQ_11")
        self.assertEqual(J.verdict(dict(ok, **{"f51@11": fam()}), True), "PARTIAL")


if __name__ == "__main__":
    unittest.main()
