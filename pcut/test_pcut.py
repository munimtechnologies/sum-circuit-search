# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests of job pcut-v1. Needs the fetched encoders (fetch_pcut.py)."""
import random
import unittest

import casebcore as cb
import casebcube as cx
import extcore as ec
import indep_check as ic
import pcut
import u2star2 as u2

TABLES = [[0, 1, 1, 0], [0, 0, 0, 1], [0, 0, 1, 0], [0, 1, 0, 0], [0, 1, 1, 1]]

# A 17-gate circuit that counts six bits: full adder, full adder, half
# adder, full adder.
XOR, AND, OR = [0, 1, 1, 0], [0, 0, 0, 1], [0, 1, 1, 1]
SUM6_17 = [
    [0, 1, XOR], [6, 2, XOR], [0, 1, AND], [6, 2, AND], [8, 9, OR],
    [7, 3, XOR], [11, 4, XOR], [7, 3, AND], [11, 4, AND], [13, 14, OR],
    [12, 5, XOR], [12, 5, AND],
    [10, 15, XOR], [18, 17, XOR], [10, 15, AND], [18, 17, AND], [20, 21, OR]]
SUM6_17_OUTS = [[16, 0], [19, 0], [22, 0]]


def rand_dec(rng, n, k, m, case_b):
    S = n + k
    nsrc = rng.choice([0, 1, 1]) if case_b else rng.choice([0, 1, 1, 2, 2])
    srcs = set(rng.sample(range(S - 1), nsrc))
    pxor = rng.choice([0.03, 0.5, 0.9])
    pin = rng.choice([0.2, 0.6, 0.9])
    pflip = rng.choice([0.0, 0.5, 1.0])
    h = rng.randrange(k) if case_b else None
    slot = rng.randrange(2) if case_b else None
    gates = []
    for i in range(k):
        prs = ec.pairs_for(n, i)
        inp = [p for p in prs if p[1] < n]
        pr = rng.choice(inp) if rng.random() < pin else rng.choice(prs)
        f = list(TABLES[0]) if rng.random() < pxor else list(rng.choice(TABLES[1:]))
        flip = [0, 0]
        for pos in (0, 1):
            if pr[pos] in srcs and rng.random() < pflip:
                flip[pos] = 1
        if case_b and i == h:
            flip[slot] = 0
        gates.append({"pair": [pr[0], pr[1]], "f": f, "flip": flip})
    outs = []
    for t in range(m):
        node = rng.randrange(S)
        fl = 1 if (node in srcs and rng.random() < 0.5) else 0
        outs.append({"node": node, "neg": rng.randrange(2), "flip": fl})
    dec = {"n": n, "gates": gates, "outs": outs}
    if case_b:
        dec.update({"h": h, "slot": slot, "c0": rng.randrange(2)})
    return dec


class TestIndependentChecker(unittest.TestCase):
    def test_counts(self):
        self.assertTrue(ic.check_sum(SUM6_17, SUM6_17_OUTS, 6))

    def test_mutants_fail(self):
        for gi in range(len(SUM6_17)):
            for f in TABLES:
                if f == SUM6_17[gi][2]:
                    continue
                g = [list(x) for x in SUM6_17]
                g[gi][2] = f
                # gates 10 and 13 are outputs bits 0 and 1 and see all four
                # operand pairs, so a changed table must break the count
                # (gate 16 never sees (1, 1), so XOR would still work there)
                if gi in (10, 13):
                    self.assertFalse(ic.check_sum(g, SUM6_17_OUTS, 6))
        self.assertFalse(ic.check_sum(SUM6_17, [[16, 1], [19, 0], [22, 0]], 6))
        self.assertFalse(ic.check_sum(SUM6_17, [[19, 0], [16, 0], [22, 0]], 6))

    def test_bad_structure(self):
        g = [list(x) for x in SUM6_17]
        g[3] = [9, 2, AND]          # reads itself
        self.assertFalse(ic.check_sum(g, SUM6_17_OUTS, 6))
        g = [list(x) for x in SUM6_17]
        g[0] = [1, 1, XOR]          # reads one signal twice
        self.assertFalse(ic.check_sum(g, SUM6_17_OUTS, 6))

    def test_textbook_adder_breaks_p(self):
        kinds = set(v[0] for v in ic.p_violations(SUM6_17, SUM6_17_OUTS, 6))
        self.assertIn("P1", kinds)  # x0 XOR x1 is read twice
        self.assertIn("P3", kinds)  # x0 AND x1 also reads both

    def test_each_rule(self):
        # P2: x0^x1 read only by AND(g, x2), which is 0 when g = 0
        v = ic.p_violations([[0, 1, XOR], [2, 3, AND]], [[4, 0]], 3)
        self.assertEqual(set(x[0] for x in v), {"P2"})
        # reader OR(g, x2) is x2 when g = 0: fine
        self.assertEqual(ic.p_violations([[0, 1, XOR], [3, 2, OR]], [[4, 0]], 3), [])
        # P5: the reader also reads x0
        v = ic.p_violations([[0, 1, XOR], [0, 3, XOR]], [[4, 0]], 3)
        self.assertEqual(set(x[0] for x in v), {"P5"})
        # P4: x0^x2 and x1^x2 next to x0^x1
        v = ic.p_violations([[0, 1, XOR], [3, 2, XOR], [0, 2, XOR], [1, 2, XOR],
                             [5, 6, AND]], [[4, 0], [7, 0]], 3)
        self.assertIn("P4", set(x[0] for x in v))
        # P1: an output
        v = ic.p_violations([[0, 1, XOR], [2, 3, XOR]], [[3, 0], [4, 0]], 3)
        self.assertIn("P1", set(x[0] for x in v))


class TestPCutEquivalence(unittest.TestCase):
    """PCut clauses hold for a member exactly when its lift obeys P1-P5."""

    seen = {"ext": set(), "cb": set()}

    def run_family(self, fam, n, k, trials, seed):
        m = 3
        if fam == "ext":
            e = ec.Ext(n, k, m, 0, 1)
            lift = ec.lift
        else:
            e = cb.CaseB(n, k, m, 1, 0)
            lift = cb.lift
        before = len(e.clauses)
        pc = pcut.PCut(e, fam)
        self.assertEqual(len(e.clauses), before)
        self.assertEqual(pc.base_nv, e.nv)
        for cl in pc.clauses:
            for x in cl:
                self.assertTrue(1 <= abs(x) <= pc.nv)
        rng = random.Random(seed)
        n_ok = n_bad = 0
        for _ in range(trials):
            dec = rand_dec(rng, n, k, m, fam == "cb")
            val = e.assignment(dec)
            val.update(pc.assignment(dec))
            unsat = pc.unsatisfied(val)
            up = lift(dec)
            viol = ic.p_violations(up["gates"], up["outs"], up["n"])
            self.assertEqual(len(unsat) == 0, len(viol) == 0,
                             "dec=%r unsat=%r viol=%r" % (dec, unsat[:3], viol))
            if viol:
                n_bad += 1
                self.seen[fam].update(x[0] for x in viol)
            else:
                n_ok += 1
        self.assertGreater(n_ok, 0)
        self.assertGreater(n_bad, 0)

    def test_ext_small(self):
        self.run_family("ext", 4, 6, 1500, 1)

    def test_ext_main(self):
        self.run_family("ext", 5, 12, 300, 2)

    def test_cb_small(self):
        self.run_family("cb", 4, 6, 1500, 3)

    def test_cb_main(self):
        self.run_family("cb", 5, 12, 300, 4)

    def test_zz_coverage(self):
        # runs last (alphabetical): every rule was seen broken in each family
        if not (self.seen["ext"] and self.seen["cb"]):
            self.skipTest("equivalence tests did not run first")
        for fam in ("ext", "cb"):
            self.assertEqual(self.seen[fam], {"P1", "P2", "P3", "P4", "P5"}, fam)


class TestOnRealEncoders(unittest.TestCase):
    def test_u2star2_and_casebx(self):
        e = u2.U2Star2(5, 12, 3, 0, 1, mc_min=u2.mc_bound(5), readers_max=u2.reader_cap(5, 12))
        n0 = len(e.clauses)
        pc = pcut.PCut(e, "ext")
        self.assertEqual(len(e.clauses), n0)
        self.assertGreater(len(pc.clauses), 0)
        e2 = cx.CaseBX(5, 12, 3, 1, 0, leaf_xor=True, leaf_fanout=2, h_literal=True,
                       c_fanout=2, input_bypass_zero=True)
        pc2 = pcut.PCut(e2, "cb")
        self.assertGreater(len(pc2.clauses), 0)
        # deterministic numbering: the child process rebuilds the same clauses
        self.assertEqual(pcut.PCut(e2, "cb").clauses, pc2.clauses)


if __name__ == "__main__":
    unittest.main()
