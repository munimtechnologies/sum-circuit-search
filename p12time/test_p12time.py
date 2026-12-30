# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests of the frozen verdict and control rules of job p12time-v1
(standard library only)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p12gain as pg  # noqa: E402
import p12time as pt  # noqa: E402


def row(cube, sb, cb, sp, cp):
    return {"cube": cube, "base_state": sb, "base_cost": cb, "p12_state": sp, "p12_cost": cp}


class VerdictTests(unittest.TestCase):
    def test_gain(self):
        rows = [row(1, "OPEN", 900, "CLOSED", 100), row(2, "OPEN", 1000, "OPEN", 1000)]
        s = pt.time_summary(rows)
        self.assertEqual(s["geomean_ratio"], 3.0)
        self.assertEqual(s["verdict"], "GAIN")
        self.assertEqual(s["closed_p12_only"], [1])

    def test_strong(self):
        rows = [row(i, "OPEN", 1600, "CLOSED", 100) for i in range(4)] + \
               [row(9, "OPEN", 1000, "OPEN", 1000)]
        self.assertEqual(pt.time_summary(rows)["verdict"], "STRONG")

    def test_closes_all(self):
        rows = [row(i, "OPEN", 1000, "CLOSED", 900) for i in range(3)]
        self.assertEqual(pt.time_summary(rows)["verdict"], "P12_CLOSES_ALL")

    def test_no_gain_and_worse(self):
        self.assertEqual(pt.time_summary([row(1, "OPEN", 1000, "OPEN", 1100)])["verdict"],
                         "NO_GAIN")
        self.assertEqual(pt.time_summary([row(1, "CLOSED", 100, "OPEN", 1000)])["verdict"],
                         "WORSE")

    def test_order(self):
        self.assertEqual(pt.time_summary([row(1, "CLOSED", 1, "FOUND", 1)])["verdict"], "BUG")
        self.assertEqual(pt.time_summary([row(1, "OPEN", 1, "OPEN", 1)], True)["verdict"], "BUG")
        self.assertEqual(pt.time_summary([row(1, "FOUND", 1, "OPEN", 1)])["verdict"], "FOUND")
        self.assertEqual(pt.time_summary([row(1, "OPEN", 1, "UNFINISHED", 1)])["verdict"],
                         "INCOMPLETE")
        self.assertEqual(pt.time_summary([])["verdict"], "NO_PAIRS")

    def test_agreement(self):
        a = pt.agreement([row(46, "OPEN", 1, "CLOSED", 1), row(650, "OPEN", 1, "CLOSED", 1)])
        self.assertEqual(a["base_matches_cncdeep_v1"], [46, 650])
        self.assertEqual(a["p12_matches_pcut_v1"], [46])
        self.assertEqual(a["p12_differs_from_pcut_v1"], [650])

    def test_thirteen(self):
        self.assertEqual(len(pt.B_OPEN) + len(pt.A_OPEN), 13)
        self.assertEqual(sorted(pt.CNCDEEP_V1), sorted(pt.B_OPEN + pt.A_OPEN))


class ControlTests(unittest.TestCase):
    def test_control_parent(self):
        rs = [{"status": "unsat_in_family"},
              {"status": "sat_verified", "p12_violations": [["P1", 0, "readers"]]},
              {"status": "sat_verified", "p12_violations": []}]
        self.assertEqual(pt.control_parent(rs, "FOUND"),
                         {"status": "sat_verified", "p12_violations": []})
        self.assertEqual(pt.control_parent(rs[:2], "FOUND")["p12_violations"],
                         [["P1", 0, "readers"]])
        self.assertEqual(pt.control_parent([], "CLOSED"), {"status": "unsat_in_family"})
        self.assertEqual(pt.control_parent([], "ERROR"), {"status": "error"})

    def test_control_state(self):
        U, F, T = "unsat_in_family", "sat_verified", "timeout"
        self.assertEqual(pg.control_state({"status": U}, {"status": U}, "unsat"), "OK")
        self.assertEqual(pg.control_state({"status": U}, {"status": F}, "unsat"), "FAILED")
        self.assertEqual(pg.control_state({"status": U}, {"status": T}, "unsat"), "INCONCLUSIVE")
        clean = {"status": F, "p12_violations": []}
        dirty = {"status": F, "p12_violations": [["P1", 0, "readers"]]}
        self.assertEqual(pg.control_state(clean, {"status": U}, "sat"), "FAILED")
        self.assertEqual(pg.control_state(dirty, {"status": U}, "sat"), "OK")
        self.assertEqual(pg.control_state(clean, {"status": F}, "sat"), "OK")
        self.assertEqual(pg.control_state(clean, {"status": T}, "sat"), "INCONCLUSIVE")
        self.assertEqual(pg.control_state({"status": U}, {"status": U}, "sat"), "FAILED")
        self.assertEqual(pg.control_state({"status": "sat_BAD"}, {"status": U}, "unsat"),
                         "FAILED")
        self.assertEqual(pg.control_verdict({"a": "OK", "b": "INCONCLUSIVE"}),
                         "CONTROL_INCONCLUSIVE_b")
        self.assertEqual(pg.control_verdict({"a": "FAILED", "b": "OK"}), "CONTROL_FAILED_a")
        self.assertEqual(pg.control_verdict({"a": "OK"}), "CONTROL_OK")


if __name__ == "__main__":
    unittest.main()
