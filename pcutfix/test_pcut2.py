# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests of pcut2.py (rules P1-P5 for the class-E gates). Needs the fetched
encoders (fetch_pcut.py) and pcut.py of job pcut-v1 (copied unchanged).

pcut2test-v2: same tests as pcut2test-v1, plus the two Case B circuits on
which v1 failed (TestBypassGate), and a count of violations at Case B's
bypass gate (table 1011) in the random equivalence runs."""
import random
import unittest

import casebcore as cb
import casebcube as cx
import extcore as ec
import indep_check2 as ic
import pcut
import pcut2
import u2star2 as u2

TABLES = [[0, 1, 1, 0], [0, 0, 0, 1], [0, 0, 1, 0], [0, 1, 0, 0], [0, 1, 1, 1]]
BYPASS1 = [1, 0, 1, 1]   # casebcore.lift's bypass gate for c0 = 1


def rand_dec(rng, n, k, m, case_b):
    """Same generator as test_pcut.py of job pcut-v1, but class-E tables
    (0110, 0010, 0100) are drawn more often."""
    S = n + k
    nsrc = rng.choice([0, 1, 1]) if case_b else rng.choice([0, 1, 1, 2, 2])
    srcs = set(rng.sample(range(S - 1), nsrc))
    pe = rng.choice([0.03, 0.5, 0.9])
    pin = rng.choice([0.2, 0.6, 0.9])
    pflip = rng.choice([0.0, 0.5, 1.0])
    h = rng.randrange(k) if case_b else None
    slot = rng.randrange(2) if case_b else None
    gates = []
    for i in range(k):
        prs = ec.pairs_for(n, i)
        inp = [p for p in prs if p[1] < n]
        pr = rng.choice(inp) if rng.random() < pin else rng.choice(prs)
        if rng.random() < pe:
            f = list(rng.choice([TABLES[0], TABLES[2], TABLES[3]]))
        else:
            f = list(rng.choice(TABLES))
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


class TestClassE(unittest.TestCase):
    def test_tables(self):
        e_tables = [f for f in ([a, b, c, d] for a in (0, 1) for b in (0, 1)
                                for c in (0, 1) for d in (0, 1)) if ic.is_e_type(f)]
        self.assertEqual(sorted("".join(map(str, f)) for f in e_tables),
                         ["0010", "0100", "0110", "1001", "1011", "1101"])
        # normal form (f00 = 0): exactly 0110, 0100, 0010
        self.assertEqual([f for f in TABLES if ic.is_e_type(f)],
                         [[0, 1, 1, 0], [0, 0, 1, 0], [0, 1, 0, 0]])
        # the Case B bypass gate: class E for c0 = 1 only, never XOR-type
        self.assertTrue(ic.is_e_type(BYPASS1))
        self.assertFalse(ic.is_e_type([0, 0, 0, 1]))
        self.assertFalse(ic.is_xor_type(BYPASS1))

    def test_xor_mode_equals_v1(self):
        for n, k in ((4, 6), (5, 12)):
            e = ec.Ext(n, k, 3, 0, 1)
            self.assertEqual(pcut2.PCut2(e, "ext", cls="XOR").clauses, pcut.PCut(e, "ext").clauses)
            e = cb.CaseB(n, k, 3, 1, 0)
            self.assertEqual(pcut2.PCut2(e, "cb", cls="XOR").clauses, pcut.PCut(e, "cb").clauses)
        e = u2.U2Star2(5, 12, 3, 0, 1, mc_min=u2.mc_bound(5), readers_max=u2.reader_cap(5, 12))
        self.assertEqual(pcut2.PCut2(e, "ext", cls="XOR").clauses, pcut.PCut(e, "ext").clauses)
        e2 = cx.CaseBX(5, 12, 3, 1, 0, leaf_xor=True, leaf_fanout=2, h_literal=True,
                       c_fanout=2, input_bypass_zero=True)
        self.assertEqual(pcut2.PCut2(e2, "cb", cls="XOR").clauses, pcut.PCut(e2, "cb").clauses)

    def test_xor_checker_mode_equals_v1_rules(self):
        # cls="XOR" of indep_check2 reads exactly pcut-v1's rules
        g = [[0, 1, [0, 0, 1, 0]], [3, 2, [0, 0, 0, 1]], [3, 2, [0, 1, 1, 1]]]
        self.assertEqual(ic.p_violations(g, [[4, 0], [5, 0]], 3, cls="XOR"), [])
        kinds = set(v[0] for v in ic.p_violations(g, [[4, 0], [5, 0]], 3, cls="E"))
        self.assertIn("P1", kinds)   # x0 AND NOT x1 read twice
        self.assertIn("P2", kinds)   # AND(g, x2) is 0 when g = 0


# The two circuits on which pcut2test-v1 failed (copied from its stderr):
# the checker found P2 broken at the bypass gate (table 1011), the clauses
# of pcut2 v1 did not.
REG_SMALL = {'n': 4, 'gates': [
    {'pair': [1, 2], 'f': [0, 1, 1, 1], 'flip': [0, 0]},
    {'pair': [1, 3], 'f': [0, 0, 0, 1], 'flip': [0, 0]},
    {'pair': [4, 5], 'f': [0, 1, 1, 0], 'flip': [0, 0]},
    {'pair': [1, 2], 'f': [0, 0, 0, 1], 'flip': [0, 0]},
    {'pair': [0, 1], 'f': [0, 0, 0, 1], 'flip': [0, 0]},
    {'pair': [1, 3], 'f': [0, 0, 0, 1], 'flip': [0, 0]}],
    'outs': [{'node': 6, 'neg': 0, 'flip': 0}, {'node': 7, 'neg': 0, 'flip': 0},
             {'node': 1, 'neg': 0, 'flip': 0}], 'h': 0, 'slot': 0, 'c0': 1}
REG_MAIN = {'n': 5, 'gates': [
    {'pair': [3, 4], 'f': [0, 0, 1, 0], 'flip': [0, 0]},
    {'pair': [1, 5], 'f': [0, 0, 1, 0], 'flip': [0, 0]},
    {'pair': [3, 6], 'f': [0, 0, 1, 0], 'flip': [0, 0]},
    {'pair': [3, 5], 'f': [0, 0, 1, 0], 'flip': [0, 0]},
    {'pair': [1, 4], 'f': [0, 1, 1, 0], 'flip': [0, 0]},
    {'pair': [0, 9], 'f': [0, 1, 1, 0], 'flip': [0, 0]},
    {'pair': [1, 2], 'f': [0, 1, 0, 0], 'flip': [0, 0]},
    {'pair': [8, 10], 'f': [0, 1, 1, 0], 'flip': [0, 0]},
    {'pair': [0, 6], 'f': [0, 0, 1, 0], 'flip': [0, 0]},
    {'pair': [2, 4], 'f': [0, 1, 0, 0], 'flip': [0, 0]},
    {'pair': [0, 1], 'f': [0, 1, 1, 0], 'flip': [0, 0]},
    {'pair': [2, 3], 'f': [0, 1, 0, 0], 'flip': [0, 0]}],
    'outs': [{'node': 12, 'neg': 0, 'flip': 0}, {'node': 7, 'neg': 1, 'flip': 0},
             {'node': 6, 'neg': 1, 'flip': 0}], 'h': 0, 'slot': 1, 'c0': 1}


class TestBypassGate(unittest.TestCase):
    def check(self, dec, k):
        n = dec["n"]
        e = cb.CaseB(n, k, 3, 1, 0)
        pc = pcut2.PCut2(e, "cb", cls="E")
        self.assertGreater(pc.n_type_g, 0)
        val = e.assignment(dec)
        val.update(pc.assignment(dec))
        up = cb.lift(dec)
        viol = ic.p_violations(up["gates"], up["outs"], up["n"], cls="E")
        self.assertTrue(any(up["gates"][v[1] - up["n"]][2] == BYPASS1 for v in viol), viol)
        self.assertEqual(len(pc.unsatisfied(val)) == 0, len(viol) == 0, viol)
        # XOR mode (pcut-v1's rules) does not speak about the bypass gate
        self.assertEqual(pcut2.PCut2(e, "cb", cls="XOR").n_type_g, 0)

    def test_regression_small(self):
        self.check(REG_SMALL, 6)

    def test_regression_main(self):
        self.check(REG_MAIN, 12)

    def test_ext_has_no_type_g(self):
        e = ec.Ext(4, 6, 3, 0, 1)
        self.assertEqual(pcut2.PCut2(e, "ext", cls="E").n_type_g, 0)


class TestPCut2Equivalence(unittest.TestCase):
    """PCut2 clauses hold for a member exactly when its lift obeys P1-P5
    for every class-E gate on two inputs."""

    seen = {"ext": set(), "cb": set()}
    seen_non_xor = {"ext": set(), "cb": set()}
    seen_bypass = {}

    def run_family(self, fam, n, k, trials, seed):
        m = 3
        if fam == "ext":
            e = ec.Ext(n, k, m, 0, 1)
            lift = ec.lift
        else:
            e = cb.CaseB(n, k, m, 1, 0)
            lift = cb.lift
        before = len(e.clauses)
        pc = pcut2.PCut2(e, fam, cls="E")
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
            viol = ic.p_violations(up["gates"], up["outs"], up["n"], cls="E")
            self.assertEqual(len(unsat) == 0, len(viol) == 0,
                             "dec=%r unsat=%r viol=%r" % (dec, unsat[:3], viol))
            if viol:
                n_bad += 1
                self.seen[fam].update(x[0] for x in viol)
                for x in viol:
                    f = up["gates"][x[1] - up["n"]][2]
                    if not ic.is_xor_type(f):
                        self.seen_non_xor[fam].add(x[0])
                    if f == BYPASS1:
                        self.seen_bypass[x[0]] = self.seen_bypass.get(x[0], 0) + 1
            else:
                n_ok += 1
        self.assertGreater(n_ok, 0)
        self.assertGreater(n_bad, 0)

    def test_ext_small(self):
        self.run_family("ext", 4, 6, 1500, 11)

    def test_ext_main(self):
        self.run_family("ext", 5, 12, 300, 12)

    def test_cb_small(self):
        self.run_family("cb", 4, 6, 1500, 13)

    def test_cb_main(self):
        self.run_family("cb", 5, 12, 300, 14)

    def test_cb_wide(self):
        # extra seeds for Case B, where v1 failed
        self.run_family("cb", 4, 6, 3000, 15)
        self.run_family("cb", 5, 9, 1000, 16)

    def test_zz_coverage(self):
        # runs last (alphabetical): every rule was seen broken in each family,
        # and the new (non-XOR) class-E gates broke at least P1, P2 and P3
        if not (self.seen["ext"] and self.seen["cb"]):
            self.skipTest("equivalence tests did not run first")
        print("COVERAGE seen=%r non_xor=%r bypass=%r"
              % (dict((a, sorted(b)) for a, b in self.seen.items()),
                 dict((a, sorted(b)) for a, b in self.seen_non_xor.items()),
                 dict(sorted(self.seen_bypass.items()))), flush=True)
        for fam in ("ext", "cb"):
            self.assertEqual(self.seen[fam], {"P1", "P2", "P3", "P4", "P5"}, fam)
            self.assertTrue({"P1", "P2", "P3"} <= self.seen_non_xor[fam], fam)
        self.assertGreater(self.seen_bypass.get("P2", 0), 0)


class TestOnRealEncoders(unittest.TestCase):
    def test_sizes(self):
        e = u2.U2Star2(5, 12, 3, 0, 1, mc_min=u2.mc_bound(5), readers_max=u2.reader_cap(5, 12))
        n0 = len(e.clauses)
        p1 = pcut.PCut(e, "ext")
        p2 = pcut2.PCut2(e, "ext", cls="E")
        self.assertEqual(len(e.clauses), n0)
        self.assertEqual(p2.nv, p1.nv)
        self.assertGreater(len(p2.clauses), len(p1.clauses))
        e2 = cx.CaseBX(5, 12, 3, 1, 0, leaf_xor=True, leaf_fanout=2, h_literal=True,
                       c_fanout=2, input_bypass_zero=True)
        q1 = pcut.PCut(e2, "cb")
        q2 = pcut2.PCut2(e2, "cb", cls="E")
        self.assertEqual(pcut2.PCut2(e2, "cb", cls="E").clauses, q2.clauses)
        print("SIZES U2Star2 v1=%d v2=%d CaseBX v1=%d v2=%d type_g=%d aux=%d/%d"
              % (len(p1.clauses), len(p2.clauses), len(q1.clauses), len(q2.clauses),
                 q2.n_type_g, p2.nv - p2.base_nv, q2.nv - q2.base_nv), flush=True)


if __name__ == "__main__":
    unittest.main()
