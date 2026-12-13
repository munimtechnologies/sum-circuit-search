# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for u2star2.py and job_u2star2.py. Only the solver tests need PySAT;
they are skipped without it."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import job_u2star as ju  # noqa: E402
import job_u2star2 as j2  # noqa: E402
import u2star as us  # noqa: E402
import u2star2 as u2  # noqa: E402

try:
    import pysat.solvers  # noqa: F401
    HAVE_PYSAT = True
except ImportError:
    HAVE_PYSAT = False

XOR = [0, 1, 1, 0]
AND = [0, 0, 0, 1]
ANDN = [0, 0, 1, 0]     # a AND NOT b
NAND_ = [0, 1, 0, 0]    # NOT a AND b
OR = [0, 1, 1, 1]


def G(pair, f, flip=(0, 0)):
    return {"pair": list(pair), "f": list(f), "flip": list(flip)}


def O(node, flip=0, neg=0):
    return {"node": node, "neg": neg, "flip": flip}


# Same members as test_u2star.py.
FA_STAR = {"n": 2, "gates": [G((0, 1), XOR, (1, 0)),
                             G((0, 1), ANDN, (1, 1)),
                             G((0, 3), XOR)],
           "outs": [O(2), O(4)]}

M17 = {"n": 5, "gates": [
    G((0, 1), XOR, (1, 0)), G((0, 1), ANDN, (1, 1)), G((2, 4), XOR), G((3, 4), XOR),
    G((0, 6), XOR), G((3, 7), XOR), G((7, 8), ANDN), G((5, 10), XOR),
    G((5, 10), AND), G((2, 11), XOR), G((9, 13), XOR), G((13, 14), XOR),
    G((14, 15), XOR), G((15, 16), ANDN), G((9, 18), XOR),
], "outs": [O(12), O(17), O(19)]}

# The member job u2star-v1 found for control V4 (U2Star(4,9,3)), copied from
# results/u2star-v1-2026-12-12.json: an 11-gate SUM_5 circuit after lifting.
V4_MEMBER = {"n": 4, "gates": [
    G((0, 1), XOR), G((2, 3), XOR, (0, 1)), G((0, 5), XOR), G((3, 5), OR, (1, 1)),
    G((1, 6), XOR), G((4, 6), NAND_), G((5, 7), XOR), G((7, 9), XOR),
    G((10, 11), ANDN),
], "outs": [O(8), O(11), O(12)]}


def satisfied(val, cl):
    return any(val[x] if x > 0 else not val[-x] for x in cl)


def bad_extra2(e, dec):
    val = e.assignment(dec)
    return [cl for cl in e.extra2_clauses() if not satisfied(val, cl)]


class Bounds(unittest.TestCase):
    def test_mc_bound(self):
        self.assertEqual([u2.mc_bound(n) for n in (1, 2, 3, 4, 5)], [1, 1, 3, 3, 4])

    def test_reader_cap(self):
        self.assertEqual(u2.reader_cap(5, 12), 3)
        self.assertEqual(u2.reader_cap(4, 9), 4)
        self.assertEqual(u2.reader_cap(3, 6), 4)
        self.assertEqual(u2.reader_cap(2, 3), 3)
        self.assertEqual(u2.reader_cap(2, 2), 2)

    def test_member_facts(self):
        self.assertEqual(u2.and_count(M17), 4)
        self.assertEqual([u2.readers(M17, y) for y in range(5)], [3, 2, 2, 2, 2])
        self.assertEqual(u2.and_count(V4_MEMBER), 3)
        self.assertEqual([u2.readers(V4_MEMBER, y) for y in range(4)], [2, 2, 1, 2])
        self.assertEqual(u2.and_count(FA_STAR), 1)


class Members(unittest.TestCase):
    def test_fa_star(self):
        e = u2.U2Star2(2, 3, 2, 0, 1, mc_min=1, readers_max=3)
        self.assertEqual(e.unsatisfied(e.assignment(FA_STAR)), [])

    def test_v4_member(self):
        e = u2.U2Star2(4, 9, 3, 0, 1, mc_min=3, readers_max=4)
        self.assertEqual(e.unsatisfied(e.assignment(V4_MEMBER)), [])

    def test_m17_with_main_extras(self):
        e = u2.U2Star2(5, 15, 3, 0, 1, mc_min=4, readers_max=3)
        self.assertEqual(e.unsatisfied(e.assignment(M17)), [])

    def test_mc_clause(self):
        e = u2.U2Star2(2, 3, 2, 0, 1, mc_min=2, readers_max=None)
        self.assertEqual(bad_extra2(e, FA_STAR), [[e.a[0], e.a[2]]])

    def test_reader_clause(self):
        e = u2.U2Star2(2, 3, 2, 0, 1, mc_min=None, readers_max=2)
        self.assertEqual(bad_extra2(e, FA_STAR), [[-e.r[0][0], -e.r[1][0], -e.r[2][0]]])

    def test_impossible_mc(self):
        e = u2.U2Star2(2, 2, 2, 0, 1, mc_min=3, readers_max=None)
        self.assertIn([-e.T], e.extra2_clauses())


class Counts(unittest.TestCase):
    def extra(self, e):
        return len(e.clauses) - e.base2_clauses, e.nv - e.base2_vars

    def test_base_is_u2star(self):
        base = us.U2Star(2, 3, 2, 0, 1)
        e = u2.U2Star2(2, 3, 2, 0, 1)
        self.assertEqual((e.base2_clauses, e.base2_vars), (len(base.clauses), base.nv))
        self.assertEqual(self.extra(e), (0, 0))

    def test_n2_k3(self):
        e = u2.U2Star2(2, 3, 2, 0, 1, mc_min=1, readers_max=3)
        self.assertEqual(self.extra(e), (3 + 1 + 12, 3 + 6))

    def test_main_instance(self):
        e = u2.U2Star2(5, 12, 3, 0, 1, mc_min=4, readers_max=3)
        self.assertEqual(self.extra(e), (12 + 220 + 570 + 5 * 495, 12 + 60))


class Specs(unittest.TestCase):
    def test_parts(self):
        allc = j2.main_specs()
        p0 = j2.main_specs(0)
        p1 = j2.main_specs(1)
        self.assertEqual(len(allc), 13)
        self.assertEqual((len(p0), len(p1)), (7, 6))
        labels = [s["label"] for s in allc]
        self.assertNotIn("M-f00-m110", labels)
        self.assertEqual(sorted(labels), sorted(s["label"] for s in p0 + p1))
        self.assertEqual([s["label"] for s in p0],
                         ["M-f00-m000", "M-f00-m010", "M-f00-m100", "M-f01-m010",
                          "M-f01-m110", "M-f10-m101", "M-f11-m110"])
        for s in allc:
            self.assertEqual((s["n"], s["k"], s["m"], s["c1"], s["c2"]), (5, 12, 3, 0, 1))
            self.assertEqual((s["mc_min"], s["readers_max"]), (4, 3))

    def test_controls(self):
        got = dict((s["label"], (s["n"], s["k"], s["m"], s["mc_min"], s["readers_max"]))
                   for s in j2.control_specs())
        self.assertEqual(got, {"V1": (2, 3, 2, 1, 3), "V2": (2, 2, 2, 1, 2),
                               "V3": (3, 6, 3, 3, 4), "V4": (4, 9, 3, 3, 4)})

    def test_build(self):
        e, clauses = j2.build(j2.make_spec("x", 2, 3, 2, (1, 0, 1, 1, 0)))
        self.assertIsInstance(e, u2.U2Star2)
        self.assertEqual(clauses[-5:], e.cube((1, 0, 1, 1, 0)))
        self.assertEqual(len(clauses), len(e.clauses) + 5)


def run(status, gates=None):
    r = {"status": status}
    if gates is not None:
        r["lifted_gates"] = gates
    return r


def good_controls():
    return {"V1": [run("sat_verified", 5)], "V2": [run("unsat_in_family")],
            "V3": [run("unsat_in_family")], "V4": [run("sat_verified", 11)]}


class Verdicts(unittest.TestCase):
    def labels(self):
        return [s["label"] for s in j2.main_specs(1)]

    def test_open(self):
        v = j2.verdicts(good_controls(), self.labels())
        self.assertEqual((v["control"], v["u2star"], v["closed_cubes"]),
                         ("CONTROL_OK", "PART_OPEN", 0))
        self.assertEqual(len(v["open_cubes"]), 6)

    def test_empty(self):
        runs = good_controls()
        for lb in self.labels():
            runs[lb] = [run("unsat_in_family")]
        self.assertEqual(j2.verdicts(runs, self.labels())["u2star"], "PART_EMPTY_BY_CUBES")
        runs["V3"] = [run("timeout")]
        self.assertEqual(j2.verdicts(runs, self.labels())["u2star"],
                         "PART_EMPTY_BUT_CONTROLS_NOT_OK")

    def test_found(self):
        runs = good_controls()
        lb = self.labels()[2]
        runs[lb] = [run("sat_verified", 14)]
        self.assertEqual(j2.verdicts(runs, self.labels())["u2star"], "SUM6_LE_14")
        runs[lb] = [run("sat_verified", 13)]
        self.assertEqual(j2.verdicts(runs, self.labels())["u2star"], "CONFLICT_SUM6_LE_13")
        runs[lb] = [run("sat_BAD")]
        self.assertEqual(j2.verdicts(runs, self.labels())["bug"], "BUG_UNVERIFIED_CIRCUIT")

    def test_ju_helpers_unchanged(self):
        self.assertEqual(ju.final_status([run("timeout"), run("unsat_in_family")]),
                         "unsat_in_family")


@unittest.skipUnless(HAVE_PYSAT, "PySAT not installed")
class Solving(unittest.TestCase):
    def test_v1_sat(self):
        res = j2.solve_one(j2.control_specs()[0])
        self.assertTrue(res["sat"])
        self.assertEqual(ju.status_of(res), "sat_verified")
        self.assertEqual(res["lifted_gates"], 5)

    def test_v2_unsat(self):
        res = j2.solve_one(j2.control_specs()[1])
        self.assertFalse(res["sat"])

    def test_fa_star_cube(self):
        spec = j2.make_spec("c", 2, 3, 2, (1, 0, 1, 1, 0))
        res = j2.solve_one(spec)
        self.assertTrue(res["sat"])
        self.assertIn(ju.status_of(res), ("sat_verified", "sat_verified_other_cube"))


if __name__ == "__main__":
    unittest.main()
