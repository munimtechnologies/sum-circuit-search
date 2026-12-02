# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Stdlib tests for brute.py, enc2.py and job_cert.py (no SAT library needed:
tiny instances are solved by the small DPLL below)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import brute      # noqa: E402
import enc2       # noqa: E402
import job_cert   # noqa: E402

try:
    import stagecore
    HAVE_SC = True
except Exception:   # stagecore.py is downloaded by the job; skip if absent
    HAVE_SC = False

XOR = [0, 1, 1, 0]
AND = [0, 0, 0, 1]
OR = [0, 1, 1, 1]

# 9-gate circuit for F(4,1) = 1 + x0 + x1 + x2 + x3 (same as job_f51.py).
F41_NINE = {"n": 4, "gates": [
    [0, 1, XOR], [0, 1, OR], [2, 4, XOR], [3, 6, XOR], [3, 4, XOR],
    [6, 8, OR], [4, 9, XOR], [5, 10, XOR], [5, 10, AND],
], "outs": [[7, 1], [11, 0], [12, 0]]}


def dpll(clauses):
    """Tiny DPLL with unit propagation. Returns {var: bool} or None (UNSAT)."""
    def solve(cls, asg):
        while True:
            unit = None
            new = []
            for c in cls:
                sat = False
                rest = []
                for l in c:
                    v = asg.get(abs(l))
                    if v is None:
                        rest.append(l)
                    elif v == (l > 0):
                        sat = True
                        break
                if sat:
                    continue
                if not rest:
                    return None
                if len(rest) == 1 and unit is None:
                    unit = rest[0]
                new.append(rest)
            cls = new
            if unit is None:
                break
            asg = dict(asg)
            asg[abs(unit)] = unit > 0
        if not cls:
            return asg
        v = abs(cls[0][0])
        for val in (True, False):
            a = dict(asg)
            a[v] = val
            r = solve(cls, a)
            if r is not None:
                return r
        return None
    return solve([list(c) for c in clauses], {})


def model_list(asg, nvars):
    return [v if asg.get(v, False) else -v for v in range(1, nvars + 1)]


class DpllTests(unittest.TestCase):
    def test_dpll(self):
        self.assertIsNone(dpll([[1], [-1]]))
        a = dpll([[1], [-1, 2]])
        self.assertTrue(a[1] and a[2])
        nv, cl = job_cert.php_clauses(3, 2)
        self.assertEqual((nv, len(cl)), (6, 9))
        self.assertIsNone(dpll(cl))


class BruteTests(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(brute.input_tables(2), [10, 12])
        self.assertEqual(brute.apply((0, 1, 1, 0), 10, 12, 15), 6)
        self.assertEqual(brute.apply((0, 0, 0, 1), 10, 12, 15), 8)
        self.assertEqual(brute.apply((0, 1, 1, 1), 10, 12, 15), 14)
        self.assertEqual(brute.apply((0, 0, 1, 0), 10, 12, 15), 2)
        self.assertEqual(brute.apply((0, 1, 0, 0), 10, 12, 15), 4)

    def test_relation(self):
        n, m, rows = job_cert.relation("f41")
        self.assertEqual((n, m, len(rows)), (4, 3, 16))
        self.assertEqual(dict(rows)[15], frozenset([(1, 0, 1)]))
        self.assertEqual(job_cert.relation("sum2")[1], 2)
        self.assertEqual(job_cert.relation("sum3")[1], 2)
        self.assertEqual(job_cert.relation("f32")[1], 3)
        self.assertEqual(job_cert.relation("f51")[1], 3)

    def test_sum2(self):
        rel = job_cert.relation("sum2")
        r1 = brute.search(*rel, 1)
        self.assertFalse(r1["found"])
        self.assertTrue(r1["complete"])
        r2 = brute.search(*rel, 2)
        self.assertTrue(r2["found"])
        self.assertEqual(len(r2["circuit"]["gates"]), 2)
        self.assertTrue(brute.check_circuit(*rel, r2["circuit"]))

    def test_nine_gate_f41(self):
        rel = job_cert.relation("f41")
        self.assertTrue(brute.check_circuit(*rel, F41_NINE))
        broken = dict(F41_NINE, outs=[[7, 0], [11, 0], [12, 0]])
        self.assertFalse(brute.check_circuit(*rel, broken))


class Enc2Tests(unittest.TestCase):
    def test_sum2_unsat_at_1(self):
        rel = job_cert.relation("sum2")
        F = enc2.encode(*rel, 1)
        self.assertIsNone(dpll(F.clauses))

    def test_sum2_sat_at_2(self):
        rel = job_cert.relation("sum2")
        F = enc2.encode(*rel, 2)
        asg = dpll(F.clauses)
        self.assertIsNotNone(asg)
        circ = enc2.decode(F, model_list(asg, F.nvars))
        self.assertTrue(brute.check_circuit(*rel, circ))

    def test_unused_gate_allowed(self):
        rel = job_cert.relation("sum2")
        F = enc2.encode(*rel, 3)
        circ = {"n": 2, "gates": [[0, 1, AND], [0, 1, XOR], [0, 1, OR]],
                "outs": [[3, 0], [2, 0]]}
        self.assertEqual(enc2.unsatisfied(F.clauses, enc2.assignment(F, circ)), [])

    def test_accepts_nine_gate_f41(self):
        rel = job_cert.relation("f41")
        F = enc2.encode(*rel, 9)
        self.assertEqual(enc2.unsatisfied(F.clauses, enc2.assignment(F, F41_NINE)), [])
        broken = dict(F41_NINE, outs=[[7, 0], [11, 0], [12, 0]])
        self.assertNotEqual(enc2.unsatisfied(F.clauses, enc2.assignment(F, broken)), [])


@unittest.skipUnless(HAVE_SC, "stagecore.py not present")
class StagecoreTests(unittest.TestCase):
    def test_sum2(self):
        rel = job_cert.relation("sum2")
        e1 = stagecore.encode_relation(*rel, 1, all_used=False)
        self.assertIsNone(dpll(e1.clauses))
        e2 = stagecore.encode_relation(*rel, 2, all_used=False)
        asg = dpll(e2.clauses)
        self.assertIsNotNone(asg)
        circ = stagecore.decode(e2, model_list(asg, e2.nvars))
        self.assertTrue(brute.check_circuit(*rel, circ))

    def test_accepts_nine_gate_f41(self):
        rel = job_cert.relation("f41")
        e = stagecore.encode_relation(*rel, 9, all_used=False)
        asg = stagecore.assignment_from_circuit(e, F41_NINE)
        self.assertEqual(stagecore.unsatisfied(e.clauses, asg), [])


class JobTests(unittest.TestCase):
    def test_dimacs(self):
        self.assertEqual(job_cert.dimacs(3, [[1, -2], [3]], ["x"]),
                         "c x\np cnf 3 2\n1 -2 0\n3 0\n")

    def test_parse(self):
        self.assertEqual(job_cert.parse_solver_output("c hi\ns SATISFIABLE\nv 1 -2\nv 3 0\n"),
                         ("sat", [1, -2, 3]))
        self.assertEqual(job_cert.parse_solver_output("s UNSATISFIABLE\n"), ("unsat", []))
        self.assertEqual(job_cert.parse_solver_output(""), (None, []))

    def _records(self, f41_8=("unsat_certified", "unsat_certified")):
        recs = []
        for kind, s in job_cert.KNOWN_SMALL:
            expect = [it[2] for it in job_cert.ITEMS if (it[0], it[1]) == (kind, s)][0]
            st = "unsat_certified" if expect == "unsat" else "sat_verified"
            for enc in ("stagecore", "enc2"):
                recs.append({"kind": kind, "s": s, "encoder": enc, "status": st})
        for enc, st in zip(("stagecore", "enc2"), f41_8):
            recs.append({"kind": "f41", "s": 8, "encoder": enc, "status": st})
        for enc in ("stagecore", "enc2"):
            recs.append({"kind": "f42", "s": 8, "encoder": enc, "status": "unsat_certified"})
        return recs

    def test_summarize_good(self):
        ctl = {"php_verified": True, "empty_proof_rejected": True}
        out = job_cert.summarize(self._records(), [{"agrees": True}], ctl)
        self.assertTrue(out["controls_ok"])
        self.assertTrue(out["known_small_values_certified"])
        self.assertTrue(out["brute_agrees"])
        self.assertEqual(out["encoder_conflicts"], [])
        self.assertEqual(out["size_f41"], "EQUALS_9_CERTIFIED")
        self.assertEqual(out["size_f42"], "AT_LEAST_9_CERTIFIED")
        self.assertTrue(out["duality_agrees"])
        self.assertTrue(out["k1_consistent"])
        self.assertEqual(out["sum5_10"], "not_run")

    def test_summarize_conflict(self):
        ctl = {"php_verified": True, "empty_proof_rejected": False}
        recs = self._records(f41_8=("sat_verified", "unsat_certified"))
        out = job_cert.summarize(recs, [{"agrees": False}], ctl)
        self.assertFalse(out["controls_ok"])
        self.assertFalse(out["brute_agrees"])
        self.assertIn("f41@8", out["encoder_conflicts"])
        self.assertEqual(out["size_f41"], "AT_MOST_8")
        self.assertFalse(out["duality_agrees"])


if __name__ == "__main__":
    unittest.main()
