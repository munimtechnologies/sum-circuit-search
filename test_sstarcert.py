# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Stdlib tests for job_sstarcert.py (job sstar-cert-v1). Every expected number
below was worked out by hand (counts in the docstrings)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import enc2               # noqa: E402
import job_sstarcert as J  # noqa: E402
import stagecore as sc    # noqa: E402

XOR = [0, 1, 1, 0]
AND = [0, 0, 0, 1]
OR = [0, 1, 1, 1]

# U0 -> A1 in 5 gates (THEORY-SSTAR.md section 2): inputs x=0, y=1, D=2, E=3
# (U0 table (0,1,2,3): carry = D + 2E). Full adder on (x, y, D); E passes through.
U0_A1 = {"n": 4, "gates": [
    [0, 1, XOR],   # 4: x ^ y
    [2, 4, XOR],   # 5: s
    [0, 1, AND],   # 6: x & y
    [2, 4, AND],   # 7: D & (x ^ y)
    [6, 7, OR],    # 8: maj(x, y, D)
], "outs": [[5, 0], [8, 0], [3, 0]]}


class Classes(unittest.TestCase):
    def test_nine_classes_sixty_tables(self):
        """SEARCH4.md: 60 tables in 9 classes, sorted as in search 4's codes2."""
        cl, total = J.classes()
        self.assertEqual(total, 60)
        self.assertEqual([l for l, _t in cl], J.ORDER)
        self.assertEqual(set(J.ORDER), set(J.PHI))

    def test_canonical_tables(self):
        tab = dict(J.classes()[0])
        self.assertEqual(tab["U0"], (0, 1, 2, 3))
        self.assertEqual(tab["A1"], (0, 1, 1, 2))
        self.assertEqual(tab["J1"], (0, 1, 2, 1))


class Items(unittest.TestCase):
    def test_counts_by_s(self):
        """s = 6 + phi(to) - phi(from); 9 pairs per (phi_from, phi_to):
        s=4: (2,0) -> 9; s=5: (1,0),(2,1) -> 18; s=6: three -> 27; s=7: 18; s=8: 9."""
        its = J.items()
        self.assertEqual(len(its), 81)
        by = {}
        for it in its:
            by[it["s"]] = by.get(it["s"], 0) + 1
        self.assertEqual(by, {4: 9, 5: 18, 6: 27, 7: 18, 8: 9})
        self.assertEqual(its[0]["s"], 4)
        self.assertEqual(its[-1]["s"], 8)

    def test_examples(self):
        s = dict(((it["from"], it["to"]), it["s"]) for it in J.items())
        self.assertEqual(s[("A1", "U0")], 8)
        self.assertEqual(s[("U0", "A1")], 4)
        self.assertEqual(s[("J1", "J1")], 6)
        self.assertEqual(s[("U1", "J1")], 5)

    def test_potential_matches_search4(self):
        """The job only asks what search 4 already answered: every entry's
        lower bound is at least s + 1 (checked by hand on all 81 entries)."""
        for it in J.items():
            self.assertGreaterEqual(J.search4_lower(it["from"], it["to"]), it["s"] + 1,
                                    (it["from"], it["to"]))

    def test_sat_controls_are_search4_minima(self):
        """The 9 hand-built sizes equal search 4's exact minima."""
        ctl = J.sat_controls()
        self.assertEqual(len(ctl), 9)
        for it in ctl:
            self.assertEqual(J.search4_lower(it["from"], it["to"]), it["s"])
        self.assertEqual(sorted(it["s"] for it in ctl), [5, 6, 6, 7, 7, 7, 8, 8, 9])


class Encoders(unittest.TestCase):
    def _item(self, a, b, s):
        tab = dict(J.classes()[0])
        return {"from": a, "to": b, "cin": list(tab[a]), "cout": list(tab[b]), "s": s}

    def test_rows(self):
        """U0 has one unused word: 16 - 4 = 12 rows; A1 uses all 16."""
        self.assertEqual(len(J.relation(self._item("U0", "A1", 5))[2]), 12)
        self.assertEqual(len(J.relation(self._item("A1", "A1", 7))[2]), 16)

    def test_hand_layer_satisfies_both_encodings(self):
        it = self._item("U0", "A1", 5)
        n, m, rows = J.relation(it)
        self.assertTrue(sc.check_relation(n, m, rows, U0_A1))
        e = sc.encode_relation(n, m, rows, 5, all_used=False)
        self.assertEqual(sc.unsatisfied(e.clauses, sc.assignment_from_circuit(e, U0_A1)), [])
        F = enc2.encode(n, m, rows, 5)
        self.assertEqual(enc2.unsatisfied(F.clauses, enc2.assignment(F, U0_A1)), [])

    def test_broken_layer_rejected(self):
        """Output s replaced by x ^ y: wrong on x=y=0, D=1, E=0."""
        bad = {"n": 4, "gates": U0_A1["gates"], "outs": [[4, 0], [8, 0], [3, 0]]}
        it = self._item("U0", "A1", 5)
        n, m, rows = J.relation(it)
        self.assertFalse(sc.check_relation(n, m, rows, bad))
        e = sc.encode_relation(n, m, rows, 5, all_used=False)
        self.assertNotEqual(sc.unsatisfied(e.clauses, sc.assignment_from_circuit(e, bad)), [])
        F = enc2.encode(n, m, rows, 5)
        self.assertNotEqual(enc2.unsatisfied(F.clauses, enc2.assignment(F, bad)), [])

    def test_build_cnf_both(self):
        it = self._item("U0", "A1", 4)
        for enc_name in ("stagecore", "enc2"):
            n, m, rows, nvars, clauses, _dec = J.build_cnf(it, enc_name)
            self.assertEqual((n, m), (4, 3))
            self.assertGreater(nvars, 0)
            self.assertTrue(all(abs(l) <= nvars for c in clauses for l in c))


class Summary(unittest.TestCase):
    CTL = {"php_verified": True, "empty_proof_rejected": True}

    def _recs(self, skip=None):
        out = []
        for it in J.items():
            st = "timeout" if (it["from"], it["to"]) == skip else "unsat_certified"
            out.append({"from": it["from"], "to": it["to"], "s": it["s"],
                        "encoder": "stagecore", "status": st, "proof_bytes": 10})
        return out

    def test_all_certified(self):
        """Every certified bound is s + 1 = 7 + phi(to) - phi(from): every cycle has mean 7."""
        sm = J.summarize(self._recs(), [{"status": "sat_verified"}] * 9, self.CTL)
        self.assertTrue(sm["controls_ok"])
        self.assertEqual(sm["sat_controls_verified"], 9)
        self.assertEqual(sm["certified_either"], 81)
        self.assertEqual(sm["certified_enc2"], 0)
        self.assertTrue(sm["potential_certified"])
        self.assertEqual(sm["mu_star_certified_lower_bound"], "7")
        self.assertEqual(sm["uncertified"], [])

    def test_one_missing(self):
        """A1 -> A1 uncertified counts as 0: the self-loop has mean 0."""
        sm = J.summarize(self._recs(skip=("A1", "A1")), [], self.CTL)
        self.assertFalse(sm["potential_certified"])
        self.assertEqual(sm["certified_either"], 80)
        self.assertEqual(sm["uncertified"], ["A1->A1@6"])
        self.assertEqual(sm["mu_star_certified_lower_bound"], "0")


if __name__ == "__main__":
    unittest.main()
