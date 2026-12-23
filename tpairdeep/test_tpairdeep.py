# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for job tpairdeep-v1. The pure tests need only tdeep.py; the stack
tests skip unless the fetched modules and PySAT are present."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tdeep as td  # noqa: E402


def R(step, status, **kw):
    d = {"step": step, "status": status}
    d.update(kw)
    return d


U = "unsat_in_family"


class Pure(unittest.TestCase):
    def test_child_specs(self):
        spec = {"label": "TB-00", "n": 4, "limit": 1}
        out = td.child_specs(spec, "TB-00", [5, -6], [[1, 2], [-1]], 600)
        self.assertEqual([s["label"] for s in out], ["TB-00-d000", "TB-00-d001"])
        self.assertEqual(out[0]["cnc"], [5, -6, 1, 2])
        self.assertEqual(out[1]["cnc"], [5, -6, -1])
        self.assertEqual(out[1]["limit"], 600)
        self.assertEqual(spec["label"], "TB-00")      # parent spec untouched

    def test_cnc_closed(self):
        l1 = [R("a", U), R("b", "timeout")]
        self.assertFalse(td.cnc_closed(l1, {}))
        self.assertTrue(td.cnc_closed(l1, {"b": [R("b1", U), R("b2", U)]}))
        self.assertFalse(td.cnc_closed(l1, {"b": [R("b1", U), R("b2", "timeout")]}))
        self.assertFalse(td.cnc_closed(l1, {"b": []}))
        self.assertFalse(td.cnc_closed([], {}))
        self.assertFalse(td.cnc_closed([R("a", U), R("c", "error")], {}))
        self.assertFalse(td.cnc_closed([R("a", U), R("c", td.NOT_RUN)], {}))

    def test_cube_state_order(self):
        cs = td.cube_state
        self.assertEqual(cs([R("a", U)], {}, None), "CLOSED")
        self.assertEqual(cs([R("a", "timeout")], {}, R("L", U)), "CLOSED")
        self.assertEqual(cs([R("a", "timeout")], {}, R("L", "timeout")), "OPEN")
        self.assertEqual(cs([R("a", "sat_verified")], {}, R("L", "timeout")), "FOUND")
        self.assertEqual(cs([R("a", "sat_verified")], {}, R("L", U)), "CONFLICT")
        self.assertEqual(cs([R("a", U)], {}, R("L", "sat_verified")), "CONFLICT")
        self.assertEqual(cs([R("a", "sat_BAD")], {}, R("L", U)), "BUG")
        self.assertEqual(cs([R("a", "error")], {}, None), "ERROR")
        self.assertEqual(cs([R("a", U), R("b", td.NOT_RUN)], {}, None), "UNFINISHED")
        self.assertEqual(cs([R("a", "timeout")], {"a": [R("a1", "sat_verified")]}, None), "FOUND")
        self.assertEqual(cs([R("a", "timeout")], {"a": [R("a1", U)]}, None), "CLOSED")

    def test_routes(self):
        self.assertEqual(td.routes([R("a", U)], {}, R("L", U)), {"cnc": True, "long": True})
        self.assertEqual(td.routes([R("a", "timeout")], {}, None), {"cnc": False, "long": False})

    def test_control_state(self):
        self.assertEqual(td.control_state("sat", [R("a", U), R("b", "sat_verified")]), "OK")
        self.assertEqual(td.control_state("sat", [R("a", U)]), "FAILED")
        self.assertEqual(td.control_state("sat", [R("a", "timeout")]), "INCONCLUSIVE")
        self.assertEqual(td.control_state("sat", [R("a", "sat_BAD")]), "FAILED")
        self.assertEqual(td.control_state("unsat", [R("a", U), R("b", U)]), "OK")
        self.assertEqual(td.control_state("unsat", [R("a", U), R("b", "timeout")]), "INCONCLUSIVE")
        self.assertEqual(td.control_state("unsat", [R("a", "sat_verified")]), "FAILED")
        self.assertEqual(td.control_state("unsat", []), "INCONCLUSIVE")

    def test_control_verdict(self):
        self.assertEqual(td.control_verdict({"K4": "OK", "TB-09": "OK"}, True), "CONTROL_OK")
        self.assertEqual(td.control_verdict({"K4": "OK", "TB-09": "OK"}, False),
                         "CONTROL_FAILED_INSTANCE")
        self.assertEqual(td.control_verdict({"K4": "FAILED", "TB-09": "OK"}, True),
                         "CONTROL_FAILED_K4")
        self.assertEqual(td.control_verdict({"K4": "OK", "TB-09": "INCONCLUSIVE"}, True),
                         "CONTROL_INCONCLUSIVE_TB-09")

    def test_t_verdict(self):
        tv = td.t_verdict
        ok = "CONTROL_OK"
        self.assertEqual(tv({"TB-00": "CLOSED", "TB-01": "CLOSED"}, [], ok, True), "T_EQ_12")
        self.assertEqual(tv({"TB-00": "CLOSED", "TB-01": "CLOSED"}, [], "CONTROL_FAILED_K4", True),
                         "T_EQ_12_BUT_CONTROLS_NOT_OK")
        self.assertEqual(tv({"TB-00": "CLOSED", "TB-01": "CLOSED"}, [], ok, False),
                         "T_EQ_12_BUT_CONTROLS_NOT_OK")
        self.assertEqual(tv({"TB-00": "CLOSED", "TB-01": "OPEN"}, [], ok, True), "T_GE_11")
        self.assertEqual(tv({"TB-00": "FOUND", "TB-01": "OPEN"}, [11], ok, True), "T_EQ_11")
        self.assertEqual(tv({"TB-00": "FOUND", "TB-01": "CLOSED"}, [10], ok, True),
                         "CONFLICT_T_LE_10")
        self.assertEqual(tv({"TB-00": "FOUND", "TB-01": "BUG"}, [11], ok, True), "T_UNRELIABLE")
        self.assertEqual(tv({"TB-00": "CONFLICT", "TB-01": "CLOSED"}, [11], ok, True),
                         "T_UNRELIABLE")

    def test_strip(self):
        self.assertEqual(td.strip({"step": "a", "cprime": 1, "lifted": 2, "spec": 3}),
                         {"step": "a"})


def have_stack():
    try:
        import pysat  # noqa: F401
        import extcore  # noqa: F401
        import tpair  # noqa: F401
        import job_tpair  # noqa: F401
        import cncpilot  # noqa: F401
        import job_cncpilot  # noqa: F401
        return True
    except Exception:
        return False


@unittest.skipUnless(have_stack(), "fetched modules or PySAT missing")
class Stack(unittest.TestCase):
    def test_instance_sizes_match_tpair_v1(self):
        import job_tpair as jt
        import tpair as tp
        for s in (0, 1, 9):
            e, cl = jt.build(tp.make_spec("x", 4, 10, 3, 0, 2, 1, 1, cube=s))
            self.assertEqual((e.nv, len(cl)), td.EXPECTED["TB"])
        e, cl = jt.build(tp.make_spec("K4", 4, 10, 3, 0, 2, 2, 1))
        self.assertEqual((e.nv, len(cl)), td.EXPECTED["K4"])

    def _split_and_solve(self, spec):
        import job_tpair as jt
        import job_tpairdeep as jd
        e, cl = jt.build(spec)
        with tempfile.TemporaryDirectory() as d:
            rec, cubes = jd.split(e.nv, cl, [], 2, os.path.join(d, "no-march"), 60, d, "t")
        self.assertEqual(rec["cuber"], "simple")
        self.assertEqual(len(cubes), 4)
        kids = td.child_specs(spec, "t", [], cubes, 60)
        return [jd.solve_child(k) for k in kids]

    def test_sat_control_through_cubes(self):
        import tpair as tp
        rs = self._split_and_solve(tp.make_spec("K1", 2, 4, 2, 0, 1, 1, 60, expect="sat"))
        sts = [r["status"] for r in rs]
        self.assertNotIn("sat_BAD", sts)
        self.assertIn("sat_verified", sts)
        self.assertTrue(all(s in td.ANSWERED for s in sts))
        self.assertEqual(td.control_state("sat", rs), "OK")

    def test_unsat_control_through_cubes(self):
        import tpair as tp
        rs = self._split_and_solve(tp.make_spec("K2", 2, 3, 2, 0, 1, 1, 60, expect="unsat"))
        self.assertEqual([r["status"] for r in rs], ["unsat_in_family"] * 4)
        self.assertEqual(td.control_state("unsat", rs), "OK")

    def test_cnc_literals_are_enforced(self):
        """A child whose cube contradicts the instance's own unit clauses is
        UNSAT: the extra literals really reach the solver."""
        import job_tpair as jt
        import job_tpairdeep as jd
        import tpair as tp
        spec = tp.make_spec("K1", 2, 4, 2, 0, 1, 1, 60, expect="sat")
        e, cl = jt.build(spec)
        units = [c[0] for c in cl if len(c) == 1]
        if not units:
            self.skipTest("instance has no unit clause")
        s = dict(spec)
        s["cnc"] = [-units[0]]
        self.assertEqual(jd.solve_child(s)["status"], "unsat_in_family")


if __name__ == "__main__":
    unittest.main()
