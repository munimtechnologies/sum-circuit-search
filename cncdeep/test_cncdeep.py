# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for job cncdeep-v1. TestPure needs only the standard library and
the fetched pilot helpers; TestStack also needs python-sat and the released
encoders (skipped without them)."""
import os
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cncpilot as cp  # noqa: E402
import cncdeep as cd  # noqa: E402
import job_cncdeep as jd  # noqa: E402

B_PILOT = {"n_cubes": 874, "sampled": 40, "timeouts": 17, "answered_seconds": 1274.04}
A_PILOT = {"n_cubes": 440, "sampled": 40, "timeouts": 25, "answered_seconds": 477.23}
U = {"status": "unsat_in_family", "solve_seconds": 10.0}
T = {"status": "timeout", "seconds": 300.2}
S = {"status": "sat_verified", "solve_seconds": 4.0}
N = {"status": cd.NOT_RUN, "seconds": 0.0}


class TestPure(unittest.TestCase):
    def test_parent_state(self):
        self.assertEqual(cd.parent_state([]), "EMPTY")
        self.assertEqual(cd.parent_state([U, U]), "CLOSED")
        self.assertEqual(cd.parent_state([U, T]), "OPEN")
        self.assertEqual(cd.parent_state([U, T, N]), "UNFINISHED")
        self.assertEqual(cd.parent_state([U, S, T]), "FOUND")
        self.assertEqual(cd.parent_state([U, {"status": "sat_verified_other_cube"}]), "FOUND")
        self.assertEqual(cd.parent_state([S, {"status": "sat_BAD"}]), "BUG")
        self.assertEqual(cd.parent_state([U, {"status": "error"}]), "ERROR")
        self.assertEqual(cd.parent_state([N, {"status": "error"}]), "ERROR")

    def test_parent_cost(self):
        self.assertEqual(cd.parent_cost([U, U], 300), 20.0)
        self.assertEqual(cd.parent_cost([U, T], 300), 310.0)
        self.assertEqual(cd.parent_cost([U, T, N], 300), 310.0)
        self.assertEqual(cd.parent_cost([{"status": "unsat_in_family", "solve_seconds": 999}],
                                        300), 300.0)

    def test_control_state(self):
        self.assertEqual(cd.control_state("FOUND", "sat"), "OK")
        self.assertEqual(cd.control_state("CLOSED", "sat"), "FAILED")
        self.assertEqual(cd.control_state("OPEN", "sat"), "INCONCLUSIVE")
        self.assertEqual(cd.control_state("CLOSED", "unsat"), "OK")
        self.assertEqual(cd.control_state("FOUND", "unsat"), "FAILED")
        self.assertEqual(cd.control_state("OPEN", "unsat"), "INCONCLUSIVE")
        self.assertEqual(cd.control_state("BUG", "sat"), "FAILED")
        self.assertEqual(cd.control_state("MISMATCH", "unsat"), "FAILED")

    def test_summary_reproduces_pilot(self):
        # a re-split parent that cost exactly the pilot's 300 s gives back the
        # pilot's own projections (cncpilot-v1 SUMMARY lines)
        s = cd.deep_summary(["OPEN"] * 17, [300.0] * 17, B_PILOT)
        self.assertAlmostEqual(s["projected_cpu_seconds"], 139272.8, places=1)
        s = cd.deep_summary(["OPEN"] * 6, [300.0] * 6, A_PILOT)
        self.assertAlmostEqual(s["projected_cpu_seconds"], 87749.5, places=1)
        self.assertFalse(s["covers_all_timeouts"])

    def test_summary_verdicts(self):
        s = cd.deep_summary(["CLOSED"] * 17, [1000.0] * 17, B_PILOT)
        self.assertEqual(s["verdict"], "FEASIBLE")
        self.assertAlmostEqual(s["projected_cpu_seconds"], 399287.8, places=1)
        self.assertFalse(s["projection_is_lower_bound"])
        self.assertTrue(s["covers_all_timeouts"])
        self.assertEqual(cd.deep_summary(["CLOSED"] * 17, [2000.0] * 17, B_PILOT)["verdict"],
                         "SLOW")
        s = cd.deep_summary(["CLOSED"] * 9 + ["OPEN"] * 8, [500.0] * 17, B_PILOT)
        self.assertEqual(s["verdict"], "DEEPER2")
        self.assertTrue(s["projection_is_lower_bound"])
        self.assertEqual(s["closed"], 9)
        self.assertEqual(cd.deep_summary(["CLOSED"] * 8 + ["OPEN"] * 9, [500.0] * 17,
                                         B_PILOT)["verdict"], "HARD2")
        self.assertEqual(cd.deep_summary(["CLOSED"] * 16 + ["UNFINISHED"], [5.0] * 17,
                                         B_PILOT)["verdict"], "INCOMPLETE")
        self.assertEqual(cd.deep_summary(["UNFINISHED", "FOUND"], [5.0, 5.0],
                                         B_PILOT)["verdict"], "FOUND")
        self.assertEqual(cd.deep_summary(["FOUND", "BUG"], [5.0, 5.0], B_PILOT)["verdict"],
                         "BUG")
        self.assertEqual(cd.deep_summary(["CLOSED", "ERROR"], [5.0, 5.0], B_PILOT)["verdict"],
                         "ERROR")
        self.assertEqual(cd.deep_summary([], [], B_PILOT)["verdict"], "NO_PARENTS")

    def test_parents_file(self):
        P = jd.load_parents()
        for key, n in (("B", 17), ("A", 25)):
            info = P[key]
            self.assertEqual(len(info["parents"]), n)
            self.assertEqual(info["timeouts"], n)
            self.assertEqual(info["answered"] + info["timeouts"], info["sampled"])
            self.assertIn(info["instance"], P["instances"])
            cubes = [p["cube"] for p in info["parents"]]
            self.assertEqual(len(set(cubes)), n)
            self.assertEqual(cubes, sorted(cubes))
            for p in info["parents"]:
                self.assertTrue(0 <= p["cube"] < info["n_cubes"])
                lits = p["cnc"]
                self.assertEqual(len(lits), 10)
                self.assertNotIn(0, lits)
                self.assertEqual(len(set(abs(x) for x in lits)), len(lits))
        self.assertEqual(P["B"]["answered_seconds"], B_PILOT["answered_seconds"])
        self.assertEqual(P["A"]["answered_seconds"], A_PILOT["answered_seconds"])
        wants = sorted((c["instance"], c["want"]) for c in P["controls"])
        self.assertEqual(wants, [("K3-h07-s0", "sat"), ("K3-h07-s0", "unsat"),
                                 ("V4", "sat"), ("V4", "unsat")])

    def test_child_specs(self):
        spec = {"label": "X", "family": "u2", "n": 3}
        kids = jd.child_specs(spec, "X-c00007", [5, -6], [[1], [-1, 2], []])
        self.assertEqual([k["label"] for k in kids], ["X-c00007-d00", "X-c00007-d01",
                                                      "X-c00007-d02"])
        self.assertEqual([k["cnc"] for k in kids], [[5, -6, 1], [5, -6, -1, 2], [5, -6]])
        self.assertEqual(spec, {"label": "X", "family": "u2", "n": 3})
        self.assertEqual(jd.parent_label("B-h00-s0", 46), "B-h00-s0-c00046")

    def test_pool_after_deadline(self):
        seen = []
        specs = [{"label": "a", "cnc": [1]}, {"label": "b", "cnc": [2]}]
        with tempfile.TemporaryDirectory(prefix="cncdeep-test-") as d:
            out = jd.run_pool(specs, 10, 2, d, lambda r, s: seen.append(r["step"]),
                              time.time() - 1.0)
        self.assertEqual([r["status"] for r in out], [cd.NOT_RUN, cd.NOT_RUN])
        self.assertEqual(seen, ["a", "b"])


def have_stack():
    try:
        import pysat.solvers  # noqa: F401
        import job_u2star2  # noqa: F401
        import job_casebcube  # noqa: F401
        return True
    except Exception:
        return False


@unittest.skipUnless(have_stack(), "needs python-sat and the released encoders")
class TestStack(unittest.TestCase):
    def test_instances_match_pilot(self):
        P = jd.load_parents()
        specs = jd.specs_by_label()
        for label in ("V4", "K3-h07-s0"):
            nv, cl, h = jd.built(specs[label])
            want = P["instances"][label]
            self.assertEqual((nv, len(cl), h), (want["vars"], want["clauses"],
                                                want["cnf_sha256"]))

    def _split_and_solve(self, cube, march):
        P = jd.load_parents()
        c = [x for x in P["controls"] if x["instance"] == "V4" and x["cube"] == cube][0]
        spec = jd.specs_by_label()["V4"]
        nv, cl, h = jd.built(spec)
        with tempfile.TemporaryDirectory(prefix="cncdeep-test-") as d:
            rec, cubes = jd.split_parent(cl, nv, c["cnc"], 2, march, 120, d, "V4-t")
            self.assertTrue(cubes)
            self.assertEqual(rec["n_children"], len(cubes))
            kids = jd.child_specs(spec, "V4-t", c["cnc"], cubes)
            return rec, [jd.jp.solve_child(k)["status"] for k in kids]

    def test_simple_split_controls(self):
        rec, sts = self._split_and_solve(28, "/nonexistent/march_cu")
        self.assertEqual(rec["cuber"], "simple")
        self.assertTrue(all(s == "unsat_in_family" for s in sts))
        rec, sts = self._split_and_solve(29, "/nonexistent/march_cu")
        self.assertTrue(any(s in cp.FOUND for s in sts))
        self.assertTrue(all(s in cp.ANSWERED for s in sts))

    def test_march_split_unsat_control(self):
        if not os.path.isfile(jd.jp.MARCH):
            self.skipTest("march_cu not built")
        rec, sts = self._split_and_solve(28, jd.jp.MARCH)
        # march_cu may refute this small UNSAT parent itself; then the simple
        # splitter is used and its children must still all be UNSAT
        self.assertIn(rec["cuber"], ("march_cu", "simple"))
        self.assertTrue(all(s == "unsat_in_family" for s in sts))


if __name__ == "__main__":
    unittest.main()
