# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for casebcube.py and job_casebcube.py.

Every expected value was worked out by hand (PLAN-CASEBCUBE-2026-12-11.md).
The solver tests need PySAT (pip install python-sat) and are skipped
without it.
"""
import hashlib
import os
import tempfile
import unittest

import casebcore as cb
import casebcube as cx
import job_casebcube as jq

try:
    import pysat.solvers  # noqa: F401
    HAVE_PYSAT = True
except Exception:  # pragma: no cover
    HAVE_PYSAT = False

HERE = os.path.dirname(os.path.abspath(__file__))

# The files job caseb-v1 ran (its CODE line, 2026-12-11); this job reuses them.
FROZEN = {
    "casebcore.py": "c29504448c22c47ffac9b635d58103b064eb80e508865d9664522f859e537e4f",
    "job_caseb.py": "00f995d6bc3c65f944810f2b23263c0c067ee853d1eda33bf32d7048f38cf08f",
}

# Full adder, as in test_casebcore.py: node 2 = p = x0^x1, node 3 = t = x0&x1,
# h = node 4 = OR(p, t) with its first operand bypassed (c0 = 0).
FA_DEC = {"n": 2, "gates": [
    {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [0, 1], "f": cb.AND, "flip": [0, 0]},
    {"pair": [2, 3], "f": cb.OR, "flip": [0, 0]},
], "outs": [{"node": 2, "neg": 1, "flip": 1}, {"node": 4, "neg": 0, "flip": 0}],
    "h": 2, "slot": 0, "c0": 0}

# The same adder with the first two gates swapped: node 2 = t, node 3 = p,
# h = OR(t, p) with its SECOND operand bypassed.
FA_SWAP = {"n": 2, "gates": [
    {"pair": [0, 1], "f": cb.AND, "flip": [0, 0]},
    {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [2, 3], "f": cb.OR, "flip": [0, 0]},
], "outs": [{"node": 3, "neg": 1, "flip": 1}, {"node": 4, "neg": 0, "flip": 0}],
    "h": 2, "slot": 1, "c0": 0}

# "Full adder, full adder, half adder" (W410 of test_casebcore.py).
W410 = {"n": 4, "gates": [
    {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [0, 1], "f": cb.AND, "flip": [0, 0]},
    {"pair": [2, 4], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [2, 4], "f": cb.AND, "flip": [0, 0]},
    {"pair": [3, 6], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [3, 6], "f": cb.AND, "flip": [0, 0]},
    {"pair": [5, 7], "f": cb.OR, "flip": [0, 0]},
    {"pair": [8, 9], "f": cb.OR, "flip": [0, 0]},
    {"pair": [10, 11], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [10, 11], "f": cb.AND, "flip": [0, 0]},
], "outs": [{"node": 8, "neg": 1, "flip": 1}, {"node": 12, "neg": 0, "flip": 0},
            {"node": 13, "neg": 0, "flip": 0}],
    "h": 7, "slot": 0, "c0": 0}

# Three gates read both inputs; gate 3 is h.
FAN4 = {"n": 2, "gates": [
    {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [0, 1], "f": cb.AND, "flip": [0, 0]},
    {"pair": [0, 1], "f": cb.OR, "flip": [0, 0]},
    {"pair": [2, 3], "f": cb.XOR, "flip": [0, 0]},
], "outs": [{"node": 4, "neg": 0, "flip": 0}, {"node": 5, "neg": 0, "flip": 0}],
    "h": 3, "slot": 0, "c0": 0}


def variant(dec, **changes):
    out = {"n": dec["n"], "gates": [dict(g) for g in dec["gates"]],
           "outs": [dict(o) for o in dec["outs"]],
           "h": dec["h"], "slot": dec["slot"], "c0": dec["c0"]}
    out.update(changes)
    return out


def bad(e, dec):
    return len(e.unsatisfied(e.assignment(dec)))


def solve(clauses):
    from pysat.solvers import Solver
    last = None
    for name in ("cadical195", "cadical153", "glucose4", "minisat22"):
        try:
            s = Solver(name=name, bootstrap_with=clauses)
        except Exception as exc:
            last = exc
            continue
        with s:
            if s.solve():
                return s.get_model()
            return None
    raise RuntimeError("no PySAT solver: %r" % (last,))


class Extras(unittest.TestCase):
    def test_full_adder_is_a_model(self):
        e = cx.CaseBX(2, 3, 2)
        val = e.assignment(FA_DEC)
        self.assertEqual(len(val), e.nv)
        self.assertEqual(e.unsatisfied(val), [])

    def test_swapped_full_adder_is_a_model(self):
        e = cx.CaseBX(2, 3, 2)
        self.assertTrue(cb.phases_ok(FA_SWAP, 1, 0))
        self.assertEqual(e.unsatisfied(e.assignment(FA_SWAP)), [])

    def test_w410_is_a_model(self):
        e = cx.CaseBX(4, 10, 3)
        val = e.assignment(W410)
        self.assertEqual(len(val), e.nv)
        self.assertEqual(e.unsatisfied(val), [])

    def test_h_literal_first_operand(self):
        # c0 = 1 makes h = OR(1, t) constant in phase 1: one more clause fails.
        dec = variant(FA_DEC, c0=1)
        a = cx.CaseBX(2, 3, 2, h_literal=True)
        b = cx.CaseBX(2, 3, 2, h_literal=False)
        self.assertEqual(a.nv, b.nv)
        self.assertEqual(bad(a, dec), bad(b, dec) + 1)

    def test_h_literal_second_operand(self):
        dec = variant(FA_SWAP, c0=1)
        a = cx.CaseBX(2, 3, 2, h_literal=True)
        b = cx.CaseBX(2, 3, 2, h_literal=False)
        self.assertEqual(bad(a, dec), bad(b, dec) + 1)

    def test_input_bypass_zero(self):
        # h = gate 1 reads the two inputs; bypassing an input with c0 = 1
        # fails exactly one more clause, in either slot; c0 = 0 fails none.
        a = cx.CaseBX(2, 3, 2, input_bypass_zero=True)
        b = cx.CaseBX(2, 3, 2, input_bypass_zero=False)
        self.assertEqual(a.nv, b.nv)
        for slot in (0, 1):
            one = variant(FA_DEC, h=1, slot=slot, c0=1)
            zero = variant(FA_DEC, h=1, slot=slot, c0=0)
            self.assertEqual(bad(a, one), bad(b, one) + 1)
            self.assertEqual(bad(a, zero), bad(b, zero))

    def test_c_fanout(self):
        # Inputs 0 and 1 are each read by gates 0, 1, 2: one triple each.
        a = cx.CaseBX(2, 4, 2, c_fanout=2)
        b = cx.CaseBX(2, 4, 2, c_fanout=3)
        self.assertEqual(a.nv, b.nv)
        self.assertEqual(bad(a, FAN4), bad(b, FAN4) + 2)

    def test_c_fanout_counts_the_flip_source(self):
        # Gate 2 now reads input 0 through a complemented edge: it reads g'
        # in the lifted circuit, but g' reads input 0, so the count stays 3.
        dec = variant(FAN4)
        dec["gates"][2] = {"pair": [0, 1], "f": cb.OR, "flip": [1, 0]}
        a = cx.CaseBX(2, 4, 2, c_fanout=2)
        b = cx.CaseBX(2, 4, 2, c_fanout=3)
        val = a.assignment(dec)
        self.assertFalse(val[a.w[2][0]])
        self.assertTrue(val[a.M[0]])
        self.assertEqual(bad(a, dec), bad(b, dec) + 2)

    def test_extra_sizes(self):
        # n = 2, k = 3: 12 h_literal clauses, 12 input_bypass_zero clauses,
        # 12 definitions of w and 2 * C(4, 3) = 8 at-most-two clauses.
        base = cb.CaseB(2, 3, 2)
        e = cx.CaseBX(2, 3, 2)
        self.assertEqual(e.base_nv, base.nv)
        self.assertEqual(e.nv, base.nv + 6)
        self.assertEqual(e.base_clauses, len(base.clauses))
        self.assertEqual(len(e.clauses), len(base.clauses) + 44)
        self.assertEqual(e.clauses[:e.base_clauses], base.clauses)

    def test_extras_off_is_the_base_encoder(self):
        base = cb.CaseB(2, 3, 2)
        e = cx.CaseBX(2, 3, 2, h_literal=False, c_fanout=None, input_bypass_zero=False)
        self.assertEqual(e.nv, base.nv)
        self.assertEqual(e.clauses, base.clauses)

    def test_cube(self):
        e = cx.CaseBX(2, 3, 2)
        self.assertEqual(e.cube(2, 0), [[e.hs[2]], [-e.slot]])
        self.assertEqual(e.cube(1, 1), [[e.hs[1]], [e.slot]])
        self.assertRaises(ValueError, e.cube, 3, 0)
        self.assertRaises(ValueError, e.cube, 0, 2)
        val = e.assignment(FA_DEC)
        self.assertTrue(val[e.hs[2]])
        self.assertFalse(val[e.slot])


class Plan(unittest.TestCase):
    def test_frozen_base_files(self):
        for name, want in FROZEN.items():
            with open(os.path.join(HERE, name), "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), want, name)

    def test_cube_specs(self):
        specs = jq.cube_specs("M", 5, 12, 3, True, True)
        self.assertEqual(len(specs), 24)
        self.assertEqual(len(set(s["label"] for s in specs)), 24)
        self.assertEqual(specs[0]["label"], "M-h00-s0")
        self.assertEqual(specs[-1]["label"], "M-h11-s1")
        self.assertEqual(set((s["h"], s["slot"]) for s in specs),
                         set((h, s) for h in range(12) for s in (0, 1)))
        self.assertTrue(all(s["leaf"] and s["extra"] for s in specs))
        self.assertEqual(jq.MAIN, (5, 12, 3))

    def test_build_adds_the_cube(self):
        e, clauses = jq.build(jq.make_spec("K1-h02-s0", 2, 3, 2, False, True, 2, 0))
        self.assertEqual(len(clauses), len(e.clauses) + 2)
        self.assertEqual(clauses[-2:], e.cube(2, 0))
        self.assertEqual(len(e.clauses), len(cb.CaseB(2, 3, 2).clauses) + 44)

    def test_build_without_extras(self):
        base = cb.CaseB(3, 6, 3)
        e, clauses = jq.build(jq.make_spec("K2-h00-s1", 3, 6, 3, False, False, 0, 1))
        self.assertEqual(e.nv, base.nv)
        self.assertEqual(clauses[:-2], base.clauses)
        self.assertEqual(clauses[-2:], [[e.hs[0]], [e.slot]])

    def test_main_restrictions(self):
        e, _ = jq.build(jq.make_spec("x", 5, 3, 3, True, True, 0, 0))
        self.assertTrue(e.leaf_xor and e.h_literal and e.input_bypass_zero)
        self.assertEqual((e.leaf_fanout, e.c_fanout), (2, 2))
        self.assertIsNotNone(e.u)
        self.assertIsNotNone(e.w)

    def test_status_of(self):
        ok = {"sat": True, "phases_ok": True, "lifted_ok": True, "independent_ok": True}
        self.assertEqual(jq.status_of(dict(ok, cube_ok=True)), "sat_verified")
        self.assertEqual(jq.status_of(dict(ok, cube_ok=False)), "sat_BAD")
        self.assertEqual(jq.status_of(dict(ok, lifted_ok=False, cube_ok=True)), "sat_BAD")
        self.assertEqual(jq.status_of({"sat": False}), "unsat_in_family")


def mk(status, gates=None):
    r = {"status": status}
    if gates is not None:
        r["lifted_gates"] = gates
    return r


def base_runs():
    runs = {}
    for h in range(3):
        for s in (0, 1):
            runs[jq.cube_label("K1", h, s)] = [mk("sat_verified", 5) if h == 2
                                               else mk("unsat_in_family")]
    for h in range(6):
        for s in (0, 1):
            runs[jq.cube_label("K2", h, s)] = [mk("unsat_in_family")]
    runs[jq.cube_label("K3", 7, 0)] = [mk("sat_verified", 12)]
    return runs


def main_labels():
    return [jq.cube_label("M", h, s) for h in range(12) for s in (0, 1)]


class Verdicts(unittest.TestCase):
    def test_controls_ok(self):
        self.assertEqual(jq.control_states(base_runs()),
                         {"K1": "OK", "K2": "OK", "K3": "OK"})

    def test_final_status(self):
        self.assertEqual(jq.final_status([]), "missing")
        self.assertEqual(jq.final_status([mk("error")]), "error")
        self.assertEqual(jq.final_status([mk("timeout"), mk("unsat_in_family")]),
                         "unsat_in_family")
        self.assertEqual(jq.final_status([mk("timeout"), mk("timeout")]), "timeout")
        self.assertEqual(jq.final_status([mk("sat_verified", 14), mk("unsat_in_family")]),
                         "conflict")

    def test_open(self):
        runs = base_runs()
        for i, lb in enumerate(main_labels()):
            runs[lb] = [mk("unsat_in_family")] if i < 5 else [mk("timeout"), mk("timeout")]
        v = jq.verdicts(runs)
        self.assertEqual(v["caseb"], "CASEB_OPEN")
        self.assertEqual(v["control"], "CONTROL_OK")
        self.assertEqual(v["closed_cubes"], 5)
        self.assertEqual(len(v["open_cubes"]), 19)
        self.assertNotIn("bug", v)

    def test_nothing_ran(self):
        v = jq.verdicts({})
        self.assertEqual(v["caseb"], "CASEB_OPEN")
        self.assertEqual(v["control"], "CONTROL_INCONCLUSIVE_K1_K2_K3")
        self.assertEqual(len(v["open_cubes"]), 24)

    def test_empty(self):
        runs = base_runs()
        for lb in main_labels():
            runs[lb] = [mk("timeout"), mk("unsat_in_family")]
        v = jq.verdicts(runs)
        self.assertEqual(v["caseb"], "CASEB_EMPTY_BY_CUBES")
        self.assertEqual(v["closed_cubes"], 24)
        self.assertEqual(v["open_cubes"], [])

    def test_empty_but_controls_not_ok(self):
        runs = base_runs()
        runs[jq.cube_label("K3", 7, 0)] = [mk("timeout")]
        for lb in main_labels():
            runs[lb] = [mk("unsat_in_family")]
        v = jq.verdicts(runs)
        self.assertEqual(v["control"], "CONTROL_INCONCLUSIVE_K3")
        self.assertEqual(v["caseb"], "CASEB_EMPTY_BUT_CONTROLS_NOT_OK")

    def test_found(self):
        for gates, want in ((14, "SUM6_LE_14"), (13, "CONFLICT_SUM6_LE_13")):
            runs = base_runs()
            for lb in main_labels():
                runs[lb] = [mk("unsat_in_family")]
            runs[jq.cube_label("M", 4, 1)] = [mk("timeout"), mk("sat_verified", gates)]
            v = jq.verdicts(runs)
            self.assertEqual(v["caseb"], want)
            self.assertEqual(v["closed_cubes"], 23)

    def test_conflict_and_bug(self):
        runs = base_runs()
        for lb in main_labels():
            runs[lb] = [mk("unsat_in_family")]
        runs[jq.cube_label("M", 0, 0)] = [mk("sat_verified", 14), mk("unsat_in_family")]
        self.assertEqual(jq.verdicts(runs)["caseb"], "CONFLICT_SAME_CUBE")
        runs = base_runs()
        runs[jq.cube_label("K2", 0, 0)] = [mk("sat_BAD")]
        v = jq.verdicts(runs)
        self.assertEqual(v["bug"], "BUG_UNVERIFIED_CIRCUIT")
        self.assertEqual(v["control"], "CONTROL_FAILED_K2")

    def test_k1_failed(self):
        runs = base_runs()
        runs[jq.cube_label("K1", 2, 0)] = [mk("unsat_in_family")]
        self.assertEqual(jq.control_states(runs)["K1"], "FAILED")


@unittest.skipUnless(HAVE_PYSAT, "PySAT is not installed")
class Solving(unittest.TestCase):
    def test_full_adder_cubes(self):
        e = cx.CaseBX(2, 3, 2)
        for slot in (0, 1):
            model = solve(e.clauses + e.cube(2, slot))
            self.assertIsNotNone(model)
            dec = e.decode(model)
            self.assertEqual((dec["h"], dec["slot"]), (2, slot))
            self.assertTrue(cb.phases_ok(dec, 1, 0))
            self.assertTrue(cb.computes_offset(cb.lift(dec), 3, 0))

    def test_every_cube_of_an_empty_family_is_empty(self):
        e = cx.CaseBX(2, 2, 2, h_literal=False, c_fanout=None, input_bypass_zero=False)
        for h in range(2):
            for slot in (0, 1):
                self.assertIsNone(solve(e.clauses + e.cube(h, slot)))

    def test_solve_one(self):
        res = jq.solve_one(jq.make_spec("K1-h02-s0", 2, 3, 2, False, True, 2, 0))
        self.assertTrue(res["sat"])
        self.assertEqual(jq.status_of(res), "sat_verified")
        self.assertLessEqual(res["lifted_gates"], 5)

    def test_pool(self):
        specs = [jq.make_spec("K1-h02-s0", 2, 3, 2, False, True, 2, 0),
                 jq.make_spec("Z-h00-s0", 2, 2, 2, False, False, 0, 0),
                 jq.make_spec("K1-h02-s1", 2, 3, 2, False, True, 2, 1)]
        got = []
        with tempfile.TemporaryDirectory(prefix="mv2-casebcube-test-") as tmp:
            jq.run_pool(specs, 120, 2, tmp, got.append, poll=0.1)
        by = dict((r["step"], r["status"]) for r in got)
        self.assertEqual(by, {"K1-h02-s0": "sat_verified", "Z-h00-s0": "unsat_in_family",
                              "K1-h02-s1": "sat_verified"})


if __name__ == "__main__":
    unittest.main()
