# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests of job pcutfix-v1 on the two real instances (CaseBX cube B-h00-s0
and U2* cube A-f00-m000). Needs the fetched encoders, pcut.py (v0.2.26) and
pcut2.py (main, fetched by job_fix.py after the plan is public).

The key test is test_e_implies_xor: every clause of P (pcut-v1) is a clause
of P-E or is subsumed by one, over the same variable numbering. Then every
model of base + P-E is a model of base + P, so (a) pcut-v1's UNSAT answers
stay UNSAT under P-E and (b) march_cu's cubes made under base + P cover every
model of base + P-E. That is what lets stage E re-solve only the grandchildren
stage X left open."""
import hashlib
import os
import unittest

import fixlogic as fl
import job_cncdeep as jd
import job_cncpilot as jp
import pcut
import pcut2

HERE = os.path.dirname(os.path.abspath(__file__))


def ptext_sha(clauses):
    return hashlib.sha256("\n".join(" ".join(map(str, c)) for c in clauses).encode()).hexdigest()


class TestRealInstances(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.P = jd.load_parents()
        specs = jd.specs_by_label()
        cls.built = {}
        for key in ("B", "A"):
            inst = cls.P[key]["instance"]
            fam = "cb" if specs[inst]["family"] == "cb" else "ext"
            e, cl = jp.build(specs[inst])
            cls.built[key] = (inst, fam, e, len(cl))
            del cl

    def test_base_matches_cncdeep(self):
        for key, (inst, fam, e, ncl) in self.built.items():
            want = self.P["instances"][inst]
            self.assertEqual(e.nv, want["vars"], key)
            self.assertEqual(ncl, want["clauses"], key)
            self.assertEqual(e.nv, fl.BASE_NV[key], key)

    def test_xor_mode_is_pcut_v1(self):
        for key, (inst, fam, e, ncl) in self.built.items():
            x = pcut.PCut(e, fam)
            self.assertEqual(len(x.clauses), fl.P_CLAUSES[key], key)
            self.assertEqual(ptext_sha(x.clauses), fl.P_SHA[key], key)
            self.assertEqual(pcut2.PCut2(e, fam, cls="XOR").clauses, x.clauses, key)

    def test_e_implies_xor(self):
        for key, (inst, fam, e, ncl) in self.built.items():
            x = pcut.PCut(e, fam)
            y = pcut2.PCut2(e, fam, cls="E")
            self.assertEqual(x.nv, y.nv, key)
            ys = set(frozenset(c) for c in y.clauses)
            literal = subsumed = missing = 0
            for c in x.clauses:
                fc = frozenset(c)
                if fc in ys:
                    literal += 1
                elif any((fc - {lit}) in ys for lit in c):
                    subsumed += 1
                else:
                    missing += 1
            print("E_IMPLIES_XOR %s literal=%d subsumed=%d missing=%d e_clauses=%d type_g=%d"
                  % (key, literal, subsumed, missing, len(y.clauses), y.n_type_g), flush=True)
            self.assertEqual(missing, 0, key)
            self.assertGreater(len(y.clauses), len(x.clauses), key)

    def test_cube_literals_are_base_variables(self):
        for c in fl.load_open_cubes(os.path.join(HERE, "open_cubes.json")):
            self.assertTrue(all(1 <= abs(v) <= self.built[c["key"]][2].nv for v in c["cnc"]))


if __name__ == "__main__":
    unittest.main()
