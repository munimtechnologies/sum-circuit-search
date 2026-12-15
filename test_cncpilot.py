# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for the cube-and-conquer pilot. The first class needs only the
standard library; the second needs python-sat and the released v0.2.20
files that fetch_code.py downloads (it is skipped without them)."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cncpilot as cp  # noqa: E402
import job_cncpilot as jp  # noqa: E402


class TestPure(unittest.TestCase):
    def test_dimacs_text(self):
        self.assertEqual(cp.dimacs_text(2, [[1, -3], [2]]), "p cnf 3 2\n1 -3 0\n2 0\n")
        self.assertEqual(cp.dimacs_text(5, [[1]]), "p cnf 5 1\n1 0\n")

    def test_parse_cubes(self):
        text = "c comment\na 1 -2 0\na 0\n\na -5 7 9 0\n"
        self.assertEqual(cp.parse_cubes(text), [[1, -2], [], [-5, 7, 9]])
        with self.assertRaises(ValueError):
            cp.parse_cubes("a 1 2\n")
        with self.assertRaises(ValueError):
            cp.parse_cubes("a 1 0 2 0\n")

    def test_cubes_text_roundtrip(self):
        cubes = [[1, -2], [], [3]]
        self.assertEqual(cp.cubes_text(cubes), "a 1 -2 0\na 0\na 3 0\n")
        self.assertEqual(cp.parse_cubes(cp.cubes_text(cubes)), cubes)

    def test_parse_march_stdout(self):
        t = "c foo\ns SATISFIABLE\nv 1 -2 3\nv -4 0\n"
        self.assertEqual(cp.parse_march_stdout(t), {"status": "SAT", "model": [1, -2, 3, -4]})
        self.assertEqual(cp.parse_march_stdout("s UNSATISFIABLE\n")["status"], "UNSAT")
        self.assertEqual(cp.parse_march_stdout("s UNKNOWN\n")["status"], "UNKNOWN")
        self.assertEqual(cp.parse_march_stdout("c x\n"), {"status": None, "model": []})

    def test_simple_cubes(self):
        cl = [[1, 2], [-1, 3], [2, -3], [4]]
        self.assertEqual(cp.simple_cubes(cl, 2), [[-1, -2], [1, -2], [-1, 2], [1, 2]])
        # the cubes partition the assignments of the chosen variables
        cubes = cp.simple_cubes(cl, 3)
        self.assertEqual(len(cubes), 8)
        for bits in range(8):
            a = dict((v, bool((bits >> (v - 1)) & 1)) for v in (1, 2, 3))
            hits = [c for c in cubes if all(a[abs(x)] == (x > 0) for x in c)]
            self.assertEqual(len(hits), 1)

    def test_sample_indices(self):
        a = cp.sample_indices(100, 10, 7)
        self.assertEqual(a, cp.sample_indices(100, 10, 7))
        self.assertEqual(len(set(a)), 10)
        self.assertEqual(a, sorted(a))
        self.assertTrue(all(0 <= i < 100 for i in a))
        self.assertEqual(cp.sample_indices(5, 10, 7), [0, 1, 2, 3, 4])
        self.assertEqual(cp.sample_indices(0, 10, 7), [])

    def test_wilson(self):
        lo, hi = cp.wilson(0, 10)
        self.assertAlmostEqual(lo, 0.0, places=9)
        self.assertAlmostEqual(hi, 0.27754, places=4)
        lo, hi = cp.wilson(10, 10)
        self.assertAlmostEqual(lo, 0.72246, places=4)
        self.assertAlmostEqual(hi, 1.0, places=9)
        self.assertEqual(cp.wilson(0, 0), (0.0, 1.0))

    def test_summarize_verdicts(self):
        u = {"status": "unsat_in_family", "solve_seconds": 10.0}
        t = {"status": "timeout", "seconds": 300.4}
        s = cp.summarize([u] * 4, 100, 300)
        self.assertEqual(s["verdict"], "FEASIBLE")
        self.assertEqual(s["projected_cpu_seconds"], 1000.0)
        self.assertEqual(s["median_solved_seconds"], 10.0)
        self.assertFalse(s["projection_is_lower_bound"])
        self.assertEqual(cp.summarize([u] * 4, 100, 300, feasible=500)["verdict"], "SLOW")
        s = cp.summarize([u, u, t, t], 10, 300)
        self.assertEqual(s["verdict"], "DEEPER")
        self.assertEqual(s["projected_cpu_seconds"], 1550.0)
        self.assertTrue(s["projection_is_lower_bound"])
        self.assertEqual(s["timeouts"], 2)
        self.assertEqual(cp.summarize([u, t, t, t], 10, 300)["verdict"], "HARD")
        f = {"status": "sat_verified_other_cube", "solve_seconds": 3.0}
        self.assertEqual(cp.summarize([u, f], 10, 300)["verdict"], "FOUND")
        b = {"status": "sat_BAD"}
        self.assertEqual(cp.summarize([f, b], 10, 300)["verdict"], "BUG")
        e = {"status": "error"}
        self.assertEqual(cp.summarize([u, e], 10, 300)["verdict"], "ERROR")
        s = cp.summarize([], 10, 300)
        self.assertEqual(s["verdict"], "NO_SAMPLE")
        self.assertIsNone(s["median_solved_seconds"])

    def test_control_state(self):
        U, S, T = ({"status": "unsat_in_family"}, {"status": "sat_verified"},
                   {"status": "timeout"})
        self.assertEqual(cp.control_state([U, S], "sat"), "OK")
        self.assertEqual(cp.control_state([U, U], "sat"), "FAILED")
        self.assertEqual(cp.control_state([U, T], "sat"), "INCONCLUSIVE")
        self.assertEqual(cp.control_state([], "sat"), "INCONCLUSIVE")
        self.assertEqual(cp.control_state([U, U], "unsat"), "OK")
        self.assertEqual(cp.control_state([U, S], "unsat"), "FAILED")
        self.assertEqual(cp.control_state([U, T], "unsat"), "INCONCLUSIVE")
        self.assertEqual(cp.control_state([S, {"status": "sat_BAD"}], "sat"), "FAILED")
        self.assertEqual(cp.control_verdict({"V3": "OK", "V4": "FAILED", "K3": "INCONCLUSIVE"}),
                         "CONTROL_FAILED_V4")
        self.assertEqual(cp.control_verdict({"V3": "INCONCLUSIVE", "K2": "INCONCLUSIVE"}),
                         "CONTROL_INCONCLUSIVE_K2_V3")
        self.assertEqual(cp.control_verdict({"V3": "OK"}), "CONTROL_OK")


def have_stack():
    try:
        import pysat.solvers  # noqa: F401
        import job_u2star2  # noqa: F401
        import job_casebcube  # noqa: F401
        return True
    except Exception:
        return False


@unittest.skipUnless(have_stack(), "needs python-sat and the v0.2.20 files")
class TestStack(unittest.TestCase):
    def test_instances_match_earlier_jobs(self):
        # sizes printed by jobs u2star2a-v1 (V3, V4) and casebcube-v1 (K2, K3)
        sizes = {}
        for spec, _ in jp.control_specs():
            e, cl = jp.build(spec)
            sizes[spec["label"]] = (e.nv, len(cl))
        self.assertEqual(sizes["V3"], (336, 9252))
        self.assertEqual(sizes["V4"], (827, 58215))
        self.assertEqual(sizes["K2-h03-s0"], (284, 8760))
        self.assertEqual(sizes["K3-h07-s0"], (885, 75854))

    def test_child_answers(self):
        v3 = jp.control_specs()[0][0]
        self.assertEqual(jp.solve_child(v3)["status"], "unsat_in_family")
        k1 = jp.cb_spec("K1-h02-s0", 2, 3, 2, False, True, 2, 0)
        r = jp.solve_child(k1)
        self.assertEqual(r["status"], "sat_verified")
        self.assertEqual(r["lifted_gates"], 5)

    def test_split_unsat_control(self):
        v3 = jp.control_specs()[0][0]
        e, cl = jp.build(v3)
        cubes = cp.simple_cubes(cl, 2)
        for s in jp.sub_specs(v3, cubes, range(len(cubes))):
            self.assertEqual(jp.solve_child(s)["status"], "unsat_in_family")

    def test_split_sat_cube(self):
        k1 = jp.cb_spec("K1-h02-s0", 2, 3, 2, False, True, 2, 0)
        e, cl = jp.build(k1)
        cubes = cp.simple_cubes(cl, 3)
        sts = [jp.solve_child(s)["status"] for s in jp.sub_specs(k1, cubes, range(len(cubes)))]
        self.assertIn("sat_verified", sts)
        self.assertTrue(all(x in ("sat_verified", "unsat_in_family") for x in sts))

    def test_make_cubes_v3(self):
        # march_cu if it was built, else the simple splitter; either way every
        # sub-cube of an UNSAT instance must be UNSAT
        v3 = jp.control_specs()[0][0]
        with tempfile.TemporaryDirectory(prefix="cncpilot-test-") as d:
            rec, cubes = jp.make_cubes(v3, d, [3], [120], 3, jp.MARCH)
            self.assertIn(rec["cuber"], ("march_cu", "simple"))
            self.assertTrue(cubes)
            for s in jp.sub_specs(v3, cubes, range(len(cubes))):
                self.assertEqual(jp.solve_child(s)["status"], "unsat_in_family")


if __name__ == "__main__":
    unittest.main()
