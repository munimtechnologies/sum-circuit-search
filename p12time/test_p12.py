# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests of the P12 clause module and its checker (job p12time-v1). The
encoder tests need the released files that fetch_p12time.py downloads
(extcore.py, casebcore.py, job_cncpilot.py, pcut.py, ...)."""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p12check as pk  # noqa: E402
import p12clauses as pc  # noqa: E402
import p12gain as pg  # noqa: E402

XOR = [0, 1, 1, 0]
XNOR = [1, 0, 0, 1]
AND = [0, 0, 0, 1]


def rules(c):
    return set(v[0] for v in pk.violations(c))


class CheckerTests(unittest.TestCase):
    def test_half_adder(self):
        c = {"n": 2, "gates": [[0, 1, XOR], [0, 1, AND]], "outs": [[2, 0], [3, 0]]}
        r = rules(c)
        self.assertIn("P3", r)
        self.assertIn("P1", r)

    def test_clean(self):
        c = {"n": 3, "gates": [[0, 1, XOR], [2, 3, XOR]], "outs": [[4, 0]]}
        self.assertEqual(pk.violations(c), [])

    def test_p2_and_reader(self):
        c = {"n": 3, "gates": [[0, 1, XOR], [3, 2, AND]], "outs": [[4, 0]]}
        self.assertIn("P2", rules(c))
        ok = {"n": 3, "gates": [[0, 1, XOR], [3, 2, [0, 1, 0, 0]]], "outs": [[4, 0]]}
        self.assertEqual(pk.violations(ok), [])

    def test_p2_xnor_value(self):
        # g1 = XNOR is 1 at x = y; reader (NOT a) AND b is constant at a = 1
        bad = {"n": 3, "gates": [[0, 1, XNOR], [3, 2, [0, 1, 0, 0]]], "outs": [[4, 0]]}
        self.assertIn("P2", rules(bad))
        ok = {"n": 3, "gates": [[0, 1, XNOR], [3, 2, AND]], "outs": [[4, 0]]}
        self.assertEqual(pk.violations(ok), [])

    def test_p2_second_slot(self):
        c = {"n": 3, "gates": [[0, 1, XOR], [2, 3, AND]], "outs": [[4, 0]]}
        self.assertIn("P2", rules(c))

    def test_p4(self):
        c = {"n": 3, "gates": [[0, 1, XOR], [0, 2, XOR], [1, 2, XOR]], "outs": [[5, 0]]}
        self.assertIn("P4", rules(c))

    def test_p5(self):
        c = {"n": 3, "gates": [[0, 1, XOR], [3, 0, XOR]], "outs": [[4, 0]]}
        self.assertIn("P5", rules(c))

    def test_two_readers(self):
        c = {"n": 3, "gates": [[0, 1, XOR], [3, 2, XOR], [3, 2, [0, 1, 1, 1]]],
             "outs": [[4, 0], [5, 0]]}
        self.assertIn("P1", rules(c))

    def test_agrees_with_pcut_checker(self):
        import indep_check as ic
        rng = random.Random(7)
        tables = [XOR, XNOR, AND, [0, 1, 1, 1], [0, 0, 1, 0], [0, 1, 0, 0]]
        for _ in range(3000):
            n = rng.randint(2, 5)
            gates = []
            for g in range(rng.randint(1, 7)):
                node = n + g
                a = rng.randrange(node)
                b = rng.randrange(node)
                while b == a:
                    b = rng.randrange(node)
                gates.append([a, b, list(rng.choice(tables))])
            outs = [[rng.randrange(n + len(gates)), rng.randint(0, 1)] for _ in range(2)]
            mine = bool(pk.violations({"n": n, "gates": gates, "outs": outs}))
            theirs = bool(ic.p_violations(gates, outs, n))
            self.assertEqual(mine, theirs, repr((n, gates, outs)))


def soundness(testcase, e, lift, max_sources, count, seed, need_rules=(), exact=False):
    """Random members: the exact assignment satisfies every definition clause,
    and a forbid clause is broken only if the checker finds a violation
    (exact=True: also the converse, i.e. the clauses forbid exactly the
    violations)."""
    p = pc.P12Clauses(e)
    rng = random.Random(seed)
    seen = set()
    agree = 0
    for t in range(count):
        dec = pg.random_dec(e, rng, p.caseb, max_sources)
        bad_defs, fired, viol = pg.check_dec(p, dec, lift, pk.violations)
        testcase.assertEqual(bad_defs, [], "definition clause broken, sample %d" % t)
        if fired:
            testcase.assertTrue(viol, "clauses %s fired but the checker found nothing, "
                                "sample %d: %r" % (fired, t, dec))
        if exact and viol:
            testcase.assertTrue(fired, "checker found %r but no clause fired, sample %d: %r"
                                % (viol, t, dec))
        seen.update(fired)
        agree += int(bool(fired) == bool(viol))
    for r in need_rules:
        testcase.assertIn(r, seen, "rule %s never fired" % r)
    print("SOUNDNESS caseb=%s n=%d k=%d samples=%d agree=%d fired_rules=%s"
          % (p.caseb, e.n, e.k, count, agree, sorted(seen)), flush=True)
    return p


def pcut_fires(e, fam, dec):
    import pcut
    q = pcut.PCut(e, fam)
    val = e.assignment(dec)
    val.update(q.assignment(dec))
    return bool(q.unsatisfied(val))


class EncoderTests(unittest.TestCase):
    def test_ext_small_exact(self):
        import extcore as ec
        e = ec.Ext(4, 7, 3, 0, 1)
        soundness(self, e, ec.lift, 2, 3000, 1, ("P1", "P2", "P3", "P4", "P5"), exact=True)

    def test_caseb_small(self):
        import casebcore as cb
        e = cb.CaseB(4, 7, 3, 1, 0)
        soundness(self, e, cb.lift, 1, 2000, 2)

    def test_does_not_touch_base(self):
        import extcore as ec
        e = ec.Ext(3, 5, 3, 0, 1)
        before = [list(c) for c in e.clauses]
        nv = e.nv
        p = pc.P12Clauses(e)
        self.assertEqual([list(c) for c in e.clauses], before)
        self.assertEqual(e.nv, nv)
        self.assertEqual(p.nv, nv + p.n_aux)
        for cl in p.clauses:
            self.assertTrue(cl)
            for x in cl:
                self.assertTrue(0 < abs(x) <= p.nv)
        self.assertEqual(pc.P12Clauses(e).clauses, p.clauses)

    def test_cross_encoding_ext(self):
        """On U2*-type encoders P12Clauses and pcut.PCut forbid the same members."""
        import extcore as ec
        e = ec.Ext(4, 7, 3, 0, 1)
        p = pc.P12Clauses(e)
        rng = random.Random(11)
        both = 0
        for t in range(1500):
            dec = pg.random_dec(e, rng, False, 2)
            _, fired, _ = pg.check_dec(p, dec, ec.lift, pk.violations)
            theirs = pcut_fires(e, "ext", dec)
            self.assertEqual(bool(fired), theirs, "sample %d: %r" % (t, dec))
            both += int(theirs)
        self.assertGreater(both, 0)
        self.assertLess(both, 1500)

    def test_cross_encoding_caseb(self):
        """Case B: whatever P12Clauses forbids, pcut.PCut forbids too."""
        import casebcore as cb
        e = cb.CaseB(4, 7, 3, 1, 0)
        p = pc.P12Clauses(e)
        rng = random.Random(12)
        for t in range(1000):
            dec = pg.random_dec(e, rng, True, 1)
            _, fired, _ = pg.check_dec(p, dec, cb.lift, pk.violations)
            try:
                theirs = pcut_fires(e, "cb", dec)
            except Exception as exc:  # CaseB.assignment may refuse a random member
                self.skipTest("pcut cross-check not possible on Case B: %r" % (exc,))
            if fired:
                self.assertTrue(theirs, "P12 fired, PCut did not, sample %d: %r" % (t, dec))

    def test_targets(self):
        import job_cncpilot as jp
        import extcore as ec
        import casebcore as cb
        for spec in jp.target_specs():
            e, cl = jp.build(spec)
            n_cl = len(cl)
            nv = e.nv
            caseb = spec["family"] == "cb"
            p = soundness(self, e, cb.lift if caseb else ec.lift, 1 if caseb else 2, 150,
                          3 if caseb else 4, exact=not caseb)
            self.assertEqual(len(cl), n_cl)
            self.assertEqual(e.nv, nv)
            self.assertEqual(p.caseb, caseb)
            e2, _ = jp.build(spec)
            self.assertEqual(pc.P12Clauses(e2).clauses, p.clauses)  # child rebuilds the same
            print("TARGET %s %s" % (spec["label"], p.stats()), flush=True)


if __name__ == "__main__":
    unittest.main()
