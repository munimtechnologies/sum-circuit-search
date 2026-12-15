# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Unit tests for tpair.py (standard library + extcore.py; no solver)."""
import copy
import unittest

import extcore as ec
import tpair as tp


def holds(val, clauses):
    return all(any(val[x] if x > 0 else not val[-x] for x in cl) for cl in clauses)


class Targets(unittest.TestCase):
    def test_lift_target_is_t(self):
        # n = 4, c1 = 0, c2 = 2: 2 * y + x0 + x1 + x2 + x3, y is bit 4.
        self.assertEqual(tp.lift_target(4, 0, 2, 0b00000), 0)
        self.assertEqual(tp.lift_target(4, 0, 2, 0b10000), 2)
        self.assertEqual(tp.lift_target(4, 0, 2, 0b01111), 4)
        self.assertEqual(tp.lift_target(4, 0, 2, 0b11111), 6)
        self.assertEqual(tp.lift_target(4, 0, 2, 0b10101), 4)
        seen = set(tp.lift_target(4, 0, 2, r) for r in range(32))
        self.assertEqual(seen, set(range(7)))

    def test_lift_target_plain_count(self):
        for r in range(8):
            self.assertEqual(tp.lift_target(2, 0, 1, r), bin(r).count("1"))


class Members(unittest.TestCase):
    def test_k1_member(self):
        e = ec.Ext(2, 4, 2, 0, 1, max_sources=1)
        self.assertEqual(e.unsatisfied(e.assignment(tp.K1_MEMBER)), [])
        self.assertTrue(ec.phases_ok(tp.K1_MEMBER, 0, 1))
        self.assertEqual(ec.flip_sources(tp.K1_MEMBER), [0])
        up = ec.lift(tp.K1_MEMBER)
        self.assertEqual(len(up["gates"]), 5)
        self.assertTrue(tp.lift_ok(up, 2, 0, 1))
        self.assertTrue(tp.check_lift(up, 2, 0, 1, 2))
        self.assertTrue(ec.computes_offset(up, 3, 0))

    def test_w_member(self):
        e = ec.Ext(4, 10, 3, 0, 2, max_sources=2)
        self.assertEqual(e.unsatisfied(e.assignment(tp.W_MEMBER)), [])
        self.assertTrue(ec.phases_ok(tp.W_MEMBER, 0, 2))
        self.assertEqual(ec.flip_sources(tp.W_MEMBER), [8, 11])
        up = ec.lift(tp.W_MEMBER)
        self.assertEqual(len(up["gates"]), 12)
        self.assertTrue(tp.lift_ok(up, 4, 0, 2))
        self.assertTrue(tp.check_lift(up, 4, 0, 2, 3))

    def test_w_member_needs_two_sources(self):
        e = ec.Ext(4, 10, 3, 0, 2, max_sources=1)
        self.assertNotEqual(e.unsatisfied(e.assignment(tp.W_MEMBER)), [])

    def test_describe_and_status(self):
        spec = {"n": 4, "m": 3, "c1": 0, "c2": 2, "cube": None}
        d = tp.describe(tp.W_MEMBER, spec)
        self.assertEqual(d["lifted_gates"], 12)
        self.assertEqual(tp.status_of(dict(d, sat=True)), "sat_verified")
        d1 = tp.describe(tp.K1_MEMBER, {"n": 2, "m": 2, "c1": 0, "c2": 1, "cube": 0})
        self.assertTrue(d1["cube_ok"])
        d2 = tp.describe(tp.K1_MEMBER, {"n": 2, "m": 2, "c1": 0, "c2": 1, "cube": 1})
        self.assertFalse(d2["cube_ok"])
        self.assertEqual(tp.status_of(dict(d2, sat=True)), "sat_BAD")
        self.assertEqual(tp.status_of({"sat": False}), "unsat_in_family")
        self.assertEqual(tp.status_of({"status": "timeout"}), "timeout")

    def test_checks_reject_a_wrong_circuit(self):
        up = ec.lift(tp.W_MEMBER)
        bad = copy.deepcopy(up)
        bad["gates"][-1][2] = [0, 0, 0, 1]      # last XOR becomes AND
        self.assertFalse(tp.lift_ok(bad, 4, 0, 2))
        self.assertFalse(tp.check_lift(bad, 4, 0, 2, 3))
        # the right circuit for the wrong target
        self.assertFalse(tp.lift_ok(up, 4, 0, 1))
        self.assertFalse(tp.check_lift(up, 4, 0, 1, 3))

    def test_netlist(self):
        text = tp.netlist(ec.lift(tp.K1_MEMBER))
        self.assertIn("inputs x0..x1, y", text)
        self.assertIn("g0 = XOR(x0, y)", text)
        self.assertEqual(len(text.strip().splitlines()), 1 + 5 + 2)


class Cubes(unittest.TestCase):
    def test_cube_clauses(self):
        e = ec.Ext(2, 4, 2, 0, 1, max_sources=1)
        val = e.assignment(tp.K1_MEMBER)
        self.assertEqual(len(tp.cube_clauses(e, 0)), 5)
        self.assertTrue(holds(val, tp.cube_clauses(e, 0)))
        for s in range(1, 6):
            self.assertFalse(holds(val, tp.cube_clauses(e, s)))

    def test_specs(self):
        specs = tp.all_specs()
        labels = [s["label"] for s in specs]
        self.assertEqual(labels[:5], ["K1", "K2", "K3", "K4", "TA"])
        self.assertEqual(labels[5:], tp.TB_LABELS)
        self.assertEqual(len(labels), 19)
        self.assertEqual(len(set(labels)), 19)
        tb = specs[5:]
        self.assertEqual([s["cube"] for s in tb], list(range(14)))
        self.assertTrue(all((s["n"], s["k"], s["ms"]) == (4, 10, 1) for s in tb))
        self.assertEqual((specs[4]["n"], specs[4]["k"], specs[4]["ms"]), (4, 9, 2))
        self.assertTrue(all(s["c1"] == 0 and s["c2"] == 2 for s in specs[3:]))


def run(status, gates=None):
    r = {"status": status}
    if gates is not None:
        r["lifted_gates"] = gates
    return [r]


def good_controls():
    return {"K1": run("sat_verified", 5), "K2": run("unsat_in_family"),
            "K3": run("unsat_in_family"), "K4": run("sat_verified", 12)}


class Verdicts(unittest.TestCase):
    def test_t_eq_12(self):
        runs = good_controls()
        runs["TA"] = run("unsat_in_family")
        for lb in tp.TB_LABELS:
            runs[lb] = run("unsat_in_family")
        v = tp.verdicts(runs, True, 12)
        self.assertEqual(v["control"], "CONTROL_OK")
        self.assertEqual(v["t"], "T_EQ_12")
        self.assertEqual(v["tb_unsat"], 14)
        self.assertEqual(v["tb_open"], [])
        self.assertEqual(v["best_gates"], 12)
        self.assertEqual(v["tests"], "TESTS_OK")
        self.assertNotIn("bug", v)

    def test_open_cube_means_ge_11(self):
        runs = good_controls()
        runs["TA"] = run("unsat_in_family")
        for lb in tp.TB_LABELS:
            runs[lb] = run("unsat_in_family")
        runs["TB-07"] = run("timeout")
        v = tp.verdicts(runs, True, 12)
        self.assertEqual(v["t"], "T_GE_11")
        self.assertEqual(v["tb_open"], ["TB-07"])
        self.assertEqual(v["tb_unsat"], 13)

    def test_ta_timeout_is_open(self):
        runs = good_controls()
        runs["TA"] = run("timeout")
        v = tp.verdicts(runs, True, 12)
        self.assertEqual(v["t"], "T_OPEN")
        self.assertEqual(len(v["tb_open"]), 14)

    def test_found_circuits(self):
        runs = good_controls()
        runs["TA"] = run("sat_verified", 11)
        self.assertEqual(tp.verdicts(runs, True, 12)["t"], "T_LE_11")
        runs["TA"] = run("sat_verified", 10)
        self.assertEqual(tp.verdicts(runs, True, 12)["t"], "T_EQ_10")
        runs["TA"] = run("unsat_in_family")
        runs["TB-03"] = run("sat_verified", 11)
        v = tp.verdicts(runs, True, 12)
        self.assertEqual(v["t"], "T_EQ_11")
        self.assertEqual(v["best_gates"], 11)

    def test_controls_gate_the_lower_bound(self):
        runs = good_controls()
        runs["K2"] = run("sat_verified", 4)
        runs["TA"] = run("unsat_in_family")
        for lb in tp.TB_LABELS:
            runs[lb] = run("unsat_in_family")
        v = tp.verdicts(runs, False, 12)
        self.assertEqual(v["control"], "CONTROL_FAILED_K2")
        self.assertEqual(v["t"], "T_EQ_12_BUT_CONTROLS_NOT_OK")
        self.assertEqual(v["tests"], "TESTS_FAILED")
        runs = good_controls()
        runs["K3"] = run("timeout")
        self.assertEqual(tp.verdicts(runs, True, 12)["control"], "CONTROL_INCONCLUSIVE_K3")

    def test_bad_model_is_a_bug(self):
        runs = good_controls()
        runs["TA"] = run("sat_BAD")
        v = tp.verdicts(runs, True, 12)
        self.assertEqual(v["bug"], "BUG_UNVERIFIED_CIRCUIT")
        self.assertEqual(v["t"], "T_UNRELIABLE")

    def test_final(self):
        self.assertEqual(tp.final([]), "missing")
        self.assertEqual(tp.final(run("error")), "error")
        self.assertEqual(tp.final(run("timeout") + run("unsat_in_family")), "unsat_in_family")
        self.assertEqual(tp.final(run("sat_verified") + run("unsat_in_family")), "conflict")


if __name__ == "__main__":
    unittest.main()
