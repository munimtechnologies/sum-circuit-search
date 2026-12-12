# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for u2star.py and job_u2star.py. Only the solver tests need PySAT;
they are skipped without it."""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extcore as ec  # noqa: E402
import job_sum6ub as js  # noqa: E402
import job_u2star as ju  # noqa: E402
import u2star as us  # noqa: E402

try:
    import pysat.solvers  # noqa: F401
    HAVE_PYSAT = True
except ImportError:
    HAVE_PYSAT = False

XOR = [0, 1, 1, 0]
AND = [0, 0, 0, 1]
ANDN = [0, 0, 1, 0]     # a AND NOT b
OR = [0, 1, 1, 1]


def G(pair, f, flip=(0, 0)):
    return {"pair": list(pair), "f": list(f), "flip": list(flip)}


def O(node, flip=0, neg=0):
    return {"node": node, "neg": neg, "flip": flip}


# A 5-gate full adder in which every input is read by at most two gates, all
# XOR: g1 = x ^ z, g2 = y ^ z, sum = g1 ^ y, t = g1 & ~g2, carry = t ^ x.
# Lifted input z; flip sources x (node 0) and y (node 1).
FA_STAR = {"n": 2, "gates": [G((0, 1), XOR, (1, 0)),    # node 2: sum
                             G((0, 1), ANDN, (1, 1)),   # node 3: t
                             G((0, 3), XOR)],           # node 4: carry
           "outs": [O(2), O(4)]}

# The textbook full adder carry = ((x ^ y) & (x ^ z)) ^ x, lifted input z:
# x is read by three gates of the lifted circuit, so (ii) must reject it.
FA_TEXT = {"n": 2, "gates": [G((0, 1), XOR),             # node 2: x ^ y
                             G((0, 2), AND, (1, 0)),    # node 3
                             G((0, 3), XOR)],           # node 4: carry
           "outs": [O(2, flip=1), O(4)]}

# A 17-gate SUM_6 circuit (three FA_STAR blocks and a half adder), as a member
# of Ext(5,15,3; 0->1): lifted input z = second XOR partner of inputs 0 and 1.
M17 = {"n": 5, "gates": [
    G((0, 1), XOR, (1, 0)),     # G0  node 5:  S1 = (x0^z) ^ x1
    G((0, 1), ANDN, (1, 1)),    # G1  node 6:  T1 = (x0^z) & ~(x1^z)
    G((2, 4), XOR),             # G2  node 7:  P  = x2 ^ x4
    G((3, 4), XOR),             # G3  node 8:  Q  = x3 ^ x4
    G((0, 6), XOR),             # G4  node 9:  C1 = x0 ^ T1
    G((3, 7), XOR),             # G5  node 10: S2 = x3 ^ P
    G((7, 8), ANDN),            # G6  node 11: T2 = P & ~Q
    G((5, 10), XOR),            # G7  node 12: bit 0 = S1 ^ S2
    G((5, 10), AND),            # G8  node 13: H  = S1 & S2
    G((2, 11), XOR),            # G9  node 14: C2 = x2 ^ T2
    G((9, 13), XOR),            # G10 node 15: R  = C1 ^ H
    G((13, 14), XOR),           # G11 node 16: U  = H ^ C2
    G((14, 15), XOR),           # G12 node 17: bit 1 = C2 ^ R
    G((15, 16), ANDN),          # G13 node 18: T3 = R & ~U
    G((9, 18), XOR),            # G14 node 19: bit 2 = C1 ^ T3
], "outs": [O(12), O(17), O(19)]}


def satisfied(val, cl):
    return any(val[x] if x > 0 else not val[-x] for x in cl)


def bad_extra(e, dec):
    val = e.assignment(dec)
    return [cl for cl in e.extra_clauses() if not satisfied(val, cl)]


class Members(unittest.TestCase):
    def check_member(self, dec, n, k, m, gates):
        self.assertTrue(ec.phases_ok(dec, 0, 1))
        up = ec.lift(dec)
        self.assertEqual(len(up["gates"]), gates)
        self.assertTrue(ec.computes_offset(up, n + 1, 0))
        self.assertTrue(js.check_circuit({"gates": up["gates"], "outs": up["outs"]},
                                         n + 1, 0, m))
        base = ec.Ext(n, k, m, 0, 1)
        self.assertEqual(base.unsatisfied(base.assignment(dec)), [])

    def test_fa_star_is_a_member(self):
        self.check_member(FA_STAR, 2, 3, 2, 5)
        e = us.U2Star(2, 3, 2, 0, 1)
        self.assertEqual(e.unsatisfied(e.assignment(FA_STAR)), [])
        self.assertEqual(us.cube_of(FA_STAR), (1, 0, 1, 1, 0))

    def test_fa_text_breaks_only_fanout(self):
        self.check_member(FA_TEXT, 2, 3, 2, 5)
        e = us.U2Star(2, 3, 2, 0, 1)
        bad = e.unsatisfied(e.assignment(FA_TEXT))
        self.assertEqual(bad, [[-e.w[0][0], -e.w[2][0], -e.M[0]]])
        e2 = us.U2Star(2, 3, 2, 0, 1, fanout=None)
        self.assertEqual(e2.unsatisfied(e2.assignment(FA_TEXT)), [])

    def test_m17_is_a_member(self):
        self.check_member(M17, 5, 15, 3, 17)
        e = us.U2Star(5, 15, 3, 0, 1)
        self.assertEqual(e.unsatisfied(e.assignment(M17)), [])
        self.assertEqual(us.cube_of(M17), (1, 0, 1, 1, 0))

    def test_xor_clause(self):
        dec = copy.deepcopy(FA_STAR)
        dec["gates"][0]["f"] = list(OR)
        e = us.U2Star(2, 3, 2, 0, 1, fanout=None, lone_xor=False)
        self.assertEqual(bad_extra(e, dec), [[-e.sel[0][0], e.fl[0][1], -e.fn[0][3]]])

    def test_lone_clause(self):
        dec = {"n": 2, "gates": [G((0, 1), AND, (0, 1)), G((0, 2), XOR), G((0, 3), XOR)],
               "outs": [O(2), O(4)]}
        e = us.U2Star(2, 3, 2, 0, 1, xor_readers=False, fanout=None, lone_xor=True)
        bad = bad_extra(e, dec)
        self.assertEqual(len(bad), 3)
        for cl in bad:
            self.assertIn(-e.sel[0][0], cl)
            self.assertIn(e.u[1][1], cl)
            self.assertIn(e.u[2][1], cl)


class Counts(unittest.TestCase):
    def extra(self, e):
        return len(e.clauses) - e.base_clauses, e.nv - e.base_vars

    def test_n2_k3(self):
        base = ec.Ext(2, 3, 2, 0, 1)
        e = us.U2Star(2, 3, 2, 0, 1)
        self.assertEqual(e.base_clauses, len(base.clauses))
        self.assertEqual(e.base_vars, base.nv)
        self.assertEqual(sum(len(e.input_positions(i)) for i in range(3)), 12)
        self.assertEqual(self.extra(e), (98, 12))
        self.assertEqual(self.extra(us.U2Star(2, 3, 2, 0, 1, fanout=None, lone_xor=False)),
                         (36, 0))
        self.assertEqual(self.extra(us.U2Star(2, 3, 2, 0, 1, xor_readers=False,
                                              lone_xor=False)), (20, 6))
        self.assertEqual(self.extra(us.U2Star(2, 3, 2, 0, 1, xor_readers=False,
                                              fanout=None)), (42, 6))
        self.assertEqual(self.extra(us.U2Star(2, 3, 2, 0, 1, xor_readers=False,
                                              fanout=None, lone_xor=False)), (0, 0))

    def test_main_instance(self):
        e = us.U2Star(5, 12, 3, 0, 1)
        self.assertEqual(sum(len(e.input_positions(i)) for i in range(12)), 570)
        self.assertEqual(self.extra(e), (570 * 7 + 60 + 5 * 286, 120))


class Cubes(unittest.TestCase):
    def test_cube_list(self):
        cs = us.cube_list()
        self.assertEqual(len(cs), 14)
        self.assertEqual(len(set(cs)), 14)
        self.assertEqual(len(set(us.cube_name(c) for c in cs)), 14)
        self.assertIn((1, 0, 1, 1, 0), cs)
        self.assertNotIn((1, 0, 0, 1, 0), cs)
        self.assertNotIn((0, 0, 1, 1, 1), cs)

    def test_cube_units(self):
        e = us.U2Star(2, 3, 2, 0, 1)
        self.assertEqual(e.cube((1, 0, 1, 1, 0)),
                         [[e.fl[0][0]], [-e.fl[0][1]], [e.M[0]], [e.M[1]], [-e.M[2]]])

    def test_members_lie_in_exactly_one_cube(self):
        for dec, size in ((FA_STAR, (2, 3, 2)), (M17, (5, 15, 3))):
            e = us.U2Star(size[0], size[1], size[2], 0, 1)
            val = e.assignment(dec)
            hits = [c for c in us.cube_list()
                    if all(satisfied(val, cl) for cl in e.cube(c))]
            self.assertEqual(hits, [us.cube_of(dec)])

    def test_main_specs(self):
        specs = ju.main_specs()
        self.assertEqual(len(specs), 14)
        for s in specs:
            self.assertTrue(s["label"].startswith("M-f"))
            self.assertEqual((s["n"], s["k"], s["m"], s["c1"], s["c2"]), (5, 12, 3, 0, 1))
        e, clauses = ju.build(ju.make_spec("x", 2, 3, 2, (1, 0, 1, 1, 0)))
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
    def test_status_of(self):
        ok = {"sat": True, "phases_ok": True, "lifted_ok": True, "independent_ok": True}
        self.assertEqual(ju.status_of(dict(ok, cube_ok=True)), "sat_verified")
        self.assertEqual(ju.status_of(dict(ok, cube_ok=False)), "sat_verified_other_cube")
        self.assertEqual(ju.status_of(dict(ok, lifted_ok=False)), "sat_BAD")
        self.assertEqual(ju.status_of({"sat": False}), "unsat_in_family")

    def test_final_status(self):
        self.assertEqual(ju.final_status([]), "missing")
        self.assertEqual(ju.final_status([run("timeout"), run("unsat_in_family")]),
                         "unsat_in_family")
        self.assertEqual(ju.final_status([run("sat_verified_other_cube")]), "sat_verified")
        self.assertEqual(ju.final_status([run("sat_verified"), run("unsat_in_family")]),
                         "conflict")
        self.assertEqual(ju.final_status([run("error")]), "error")

    def test_controls(self):
        self.assertEqual(ju.control_states(good_controls()),
                         {"V1": "OK", "V2": "OK", "V3": "OK", "V4": "OK"})
        runs = good_controls()
        runs["V2"] = [run("sat_verified", 4)]
        runs["V4"] = [run("timeout")]
        st = ju.control_states(runs)
        self.assertEqual((st["V2"], st["V4"]), ("FAILED", "INCONCLUSIVE"))
        self.assertEqual(ju.verdicts(runs)["control"], "CONTROL_FAILED_V2")

    def test_open(self):
        v = ju.verdicts(good_controls())
        self.assertEqual(v["control"], "CONTROL_OK")
        self.assertEqual(v["u2star"], "U2STAR_OPEN")
        self.assertEqual(v["closed_cubes"], 0)
        self.assertEqual(len(v["open_cubes"]), 14)

    def test_empty(self):
        runs = good_controls()
        for s in ju.main_specs():
            runs[s["label"]] = [run("timeout"), run("unsat_in_family")]
        self.assertEqual(ju.verdicts(runs)["u2star"], "U2STAR_EMPTY_BY_CUBES")
        runs["V4"] = [run("timeout")]
        v = ju.verdicts(runs)
        self.assertEqual(v["u2star"], "U2STAR_EMPTY_BUT_CONTROLS_NOT_OK")
        self.assertEqual(v["control"], "CONTROL_INCONCLUSIVE_V4")

    def test_found(self):
        runs = good_controls()
        lb = ju.main_specs()[3]["label"]
        runs[lb] = [run("sat_verified_other_cube", 14)]
        v = ju.verdicts(runs)
        self.assertEqual(v["u2star"], "SUM6_LE_14")
        self.assertNotIn("bug", v)
        runs[lb] = [run("sat_verified", 13)]
        self.assertEqual(ju.verdicts(runs)["u2star"], "CONFLICT_SUM6_LE_13")
        runs[lb] = [run("sat_BAD")]
        self.assertEqual(ju.verdicts(runs)["bug"], "BUG_UNVERIFIED_CIRCUIT")


@unittest.skipUnless(HAVE_PYSAT, "PySAT not installed")
class Solving(unittest.TestCase):
    def test_v1_sat(self):
        res = ju.solve_one(ju.make_spec("V1", 2, 3, 2))
        self.assertTrue(res["sat"])
        self.assertEqual(ju.status_of(res), "sat_verified")
        self.assertEqual(res["lifted_gates"], 5)

    def test_v2_unsat(self):
        res = ju.solve_one(ju.make_spec("V2", 2, 2, 2))
        self.assertFalse(res["sat"])

    def test_fa_star_cube(self):
        res = ju.solve_one(ju.make_spec("c", 2, 3, 2, (1, 0, 1, 1, 0)))
        self.assertTrue(res["sat"])
        self.assertIn(ju.status_of(res), ("sat_verified", "sat_verified_other_cube"))


if __name__ == "__main__":
    unittest.main()
