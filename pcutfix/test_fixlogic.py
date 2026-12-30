# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests of fixlogic.py and open_cubes.json (job pcutfix-v1). Standard
library only, plus parents.json of cncdeep-v1 (fetched by fetch_fix.py)."""
import json
import os
import unittest

import fixlogic as fl

HERE = os.path.dirname(os.path.abspath(__file__))
FOUND = ("sat_verified",)


class TestOpenCubes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cubes = fl.load_open_cubes(os.path.join(HERE, "open_cubes.json"))
        with open(os.path.join(HERE, "parents.json")) as fh:
            cls.P = json.load(fh)

    def test_counts_match_pcut_v1(self):
        self.assertEqual(sum(1 for c in self.cubes if c["key"] == "B"), 17)
        self.assertEqual(sum(1 for c in self.cubes if c["key"] == "A"), 29)
        for (key, parent), (children, answered) in fl.PCUT_V1_OPEN_PARENTS.items():
            n = sum(1 for c in self.cubes if c["key"] == key and c["parent"] == parent)
            self.assertEqual(n, children - answered, (key, parent))

    def test_labels_unique_and_well_formed(self):
        labels = [c["label"] for c in self.cubes]
        self.assertEqual(len(labels), len(set(labels)))
        for c in self.cubes:
            self.assertIn("-c%05d-P-d" % c["parent"], c["label"])
            self.assertEqual(len(c["cnc"]), 14)
            self.assertEqual(len(set(abs(x) for x in c["cnc"])), 14)
            self.assertTrue(all(1 <= abs(x) <= fl.BASE_NV[c["key"]] for x in c["cnc"]))

    def test_prefix_is_the_parent_cube(self):
        for c in self.cubes:
            parents = dict((p["cube"], p) for p in self.P[c["key"]]["parents"])
            pcnc = [int(x) for x in parents[c["parent"]]["cnc"]]
            self.assertEqual(len(pcnc), 10)
            self.assertEqual(c["cnc"][:10], pcnc, c["label"])

    def test_tails_distinct_within_parent(self):
        seen = {}
        for c in self.cubes:
            t = tuple(c["cnc"][10:])
            self.assertNotIn(t, seen.setdefault((c["key"], c["parent"]), set()))
            seen[(c["key"], c["parent"])].add(t)


class TestRules(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(fl.classify({"status": "unsat_in_family"}, FOUND), "unsat")
        self.assertEqual(fl.classify({"status": "timeout"}, FOUND), "timeout")
        self.assertEqual(fl.classify({"status": "not_run"}, FOUND), "not_run")
        self.assertEqual(fl.classify({"status": "sat_BAD"}, FOUND), "bug")
        self.assertEqual(fl.classify({"status": "weird"}, FOUND), "error")
        ok = {"status": "sat_verified", "lifted_checked": True, "indep_sum_ok": True,
              "pmode": "XOR", "indep_p_violations": []}
        self.assertEqual(fl.classify(ok, FOUND), "found")
        self.assertEqual(fl.classify(dict(ok, indep_sum_ok=False), FOUND), "bug")
        self.assertEqual(fl.classify(dict(ok, indep_p_violations=[["P1", 6, "x"]]), FOUND), "bug")
        # controls (no P) may break P without being a bug
        self.assertEqual(fl.classify(dict(ok, pmode=None, indep_p_violations=[["P1", 6, "x"]]),
                                     FOUND), "found")
        self.assertIsNone(fl.classify(None, FOUND))

    def test_gc_state(self):
        self.assertEqual(fl.gc_state("unsat", None), "CLOSED_X")
        self.assertEqual(fl.gc_state("timeout", "unsat"), "CLOSED_E")
        self.assertEqual(fl.gc_state("timeout", "timeout"), "OPEN")
        self.assertEqual(fl.gc_state("timeout", None), "UNFINISHED")
        self.assertEqual(fl.gc_state("timeout", "not_run"), "UNFINISHED")
        self.assertEqual(fl.gc_state("not_run", None), "UNFINISHED")
        self.assertEqual(fl.gc_state("timeout", "found"), "FOUND")
        self.assertEqual(fl.gc_state("found", None), "FOUND")
        self.assertEqual(fl.gc_state("timeout", "bug"), "BUG")
        self.assertEqual(fl.gc_state("error", None), "ERROR")
        self.assertEqual(fl.gc_state("timeout", "error"), "ERROR")

    def test_combine(self):
        self.assertEqual(fl.combine([]), "EMPTY")
        self.assertEqual(fl.combine(["CLOSED_X"] * 3), "CLOSED_X")
        self.assertEqual(fl.combine(["CLOSED_X", "CLOSED_E"]), "CLOSED_E")
        self.assertEqual(fl.combine(["CLOSED_X", "OPEN"]), "OPEN")
        self.assertEqual(fl.combine(["OPEN", "UNFINISHED"]), "UNFINISHED")
        self.assertEqual(fl.combine(["UNFINISHED", "FOUND", "BUG"]), "BUG")
        self.assertEqual(fl.combine(["CLOSED_X", "EMPTY"]), "ERROR")

    def summary(self, states, stop=False, key="B"):
        cs = dict(("c%d" % i, s) for i, s in enumerate(states))
        return fl.family_summary(key, cs, {650: fl.combine(states)}, list(states), stop)

    def test_verdicts(self):
        self.assertEqual(self.summary(["CLOSED_X"] * 17)["verdict"], "FIX_CLOSES_ALL_X")
        self.assertEqual(self.summary(["CLOSED_X"] * 16 + ["CLOSED_E"])["verdict"],
                         "FIX_CLOSES_ALL_E")
        self.assertEqual(self.summary(["CLOSED_X"] + ["OPEN"] * 16)["verdict"], "FIX_PARTIAL")
        self.assertEqual(self.summary(["OPEN"] * 17)["verdict"], "FIX_NONE")
        self.assertEqual(self.summary(["CLOSED_X"] * 17, stop=True)["verdict"], "INCOMPLETE")
        self.assertEqual(self.summary(["CLOSED_X"] * 16)["verdict"], "INCOMPLETE")
        self.assertEqual(self.summary(["UNFINISHED"] + ["CLOSED_X"] * 16)["verdict"],
                         "INCOMPLETE")
        self.assertEqual(self.summary(["FOUND", "UNFINISHED"] + ["OPEN"] * 15)["verdict"], "FOUND")
        self.assertEqual(self.summary(["BUG", "FOUND"] + ["OPEN"] * 15)["verdict"], "BUG")
        s = self.summary(["CLOSED_X"] * 10 + ["CLOSED_E"] * 2 + ["OPEN"] * 5)
        self.assertEqual((s["closed"], s["closed_x"], s["closed_e"], s["open"]), (12, 10, 2, 5))
        self.assertEqual(s["parents_closed_total"], 13)
        s = self.summary(["CLOSED_X"] * 17)
        self.assertEqual((s["parents_closed"], s["parents_closed_total"]), (1, 14))

    def test_control_verdict(self):
        self.assertEqual(fl.control_verdict({"a": "OK", "b": "OK"}), "CONTROL_OK")
        self.assertEqual(fl.control_verdict({"a": "OK", "b": "FAILED"}), "CONTROL_FAILED")
        self.assertEqual(fl.control_verdict({"a": "OK", "b": "INCONCLUSIVE"}),
                         "CONTROL_INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
