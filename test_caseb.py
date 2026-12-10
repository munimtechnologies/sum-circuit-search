# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Standard-library tests for job_caseb.py (no PySAT needed).

Every expected value was worked out by hand.
"""
import unittest

import casebcore as cb
import job_caseb as job

# 5-gate full adder on (x0, x1, x2): 3 = x0^x2, 4 = x1^x2, 5 = 3&4,
# 6 = 5^x2 (carry), 7 = 3^x1 (sum). Computes SUM_3 on 2 output bits.
FULL_ADDER = {"n": 3, "gates": [
    [0, 2, cb.XOR], [1, 2, cb.XOR], [3, 4, cb.AND], [5, 2, cb.XOR], [3, 1, cb.XOR],
], "outs": [[7, 0], [6, 0]]}

# The Case-B form of the full adder (see test_casebcore.py).
FA_DEC = {"n": 2, "gates": [
    {"pair": [0, 1], "f": cb.XOR, "flip": [0, 0]},
    {"pair": [0, 1], "f": cb.AND, "flip": [0, 0]},
    {"pair": [2, 3], "f": cb.OR, "flip": [0, 0]},
], "outs": [{"node": 2, "neg": 1, "flip": 1}, {"node": 4, "neg": 0, "flip": 0}],
    "h": 2, "slot": 0, "c0": 0}


class Checker(unittest.TestCase):
    def test_full_adder_passes(self):
        self.assertTrue(job.check_circuit(FULL_ADDER, 3, 0, m=2))

    def test_offset_one_fails(self):
        self.assertFalse(job.check_circuit(FULL_ADDER, 3, 1, m=2))

    def test_wrong_polarity_fails(self):
        bad = dict(FULL_ADDER, outs=[[7, 1], [6, 0]])
        self.assertFalse(job.check_circuit(bad, 3, 0, m=2))

    def test_forward_reference_rejected(self):
        bad = {"gates": [[0, 3, cb.XOR]], "outs": [[3, 0], [3, 0]]}
        self.assertFalse(job.check_circuit(bad, 3, 0, m=2))

    def test_wrong_output_count_rejected(self):
        self.assertFalse(job.check_circuit(FULL_ADDER, 3, 0, m=3))

    def test_lifted_case_b_full_adder_passes(self):
        up = cb.lift(FA_DEC)
        self.assertEqual(len(up["gates"]), 5)
        self.assertTrue(job.check_circuit(up, 3, 0, m=2))
        self.assertFalse(job.check_circuit(up, 3, 1, m=2))

    def test_netlist(self):
        text = job.netlist(cb.lift(FA_DEC))
        lines = text.splitlines()
        self.assertEqual(lines[0], "inputs x0..x2")
        self.assertEqual(lines[1], "g0 = XOR(x0, x1)")
        self.assertEqual(lines[2], "g1 = XNOR(g0, x2)")
        self.assertEqual(lines[3], "g2 = AND(x0, x1)")
        self.assertEqual(lines[4], "g3 = AND(g0, x2)")
        self.assertEqual(lines[5], "g4 = OR(g3, g2)")
        self.assertEqual(lines[6], "out0 = NOT g1")
        self.assertEqual(lines[7], "out1 = g4")

    def test_netlist_unnamed_gate(self):
        text = job.netlist({"n": 2, "gates": [[0, 1, [1, 0, 1, 1]]], "outs": [[2, 0]]})
        self.assertEqual(text.splitlines()[1], "g0 = f1011(x0, x1)")


class Plan(unittest.TestCase):
    def test_specs(self):
        self.assertEqual(job.make_spec("M", "glucose4"),
                         {"label": "M", "n": 5, "k": 12, "m": 3, "c1": 1, "c2": 0,
                          "leaf": True, "solver": "glucose4"})
        self.assertEqual(job.make_spec("T4", "cadical195")["k"], 10)
        self.assertFalse(job.make_spec("T5", "cadical195")["leaf"])
        self.assertEqual(sorted(job.STEPS), ["M", "T1", "T2", "T3", "T4", "T5"])

    def test_targets_fit(self):
        # D outputs up to n + 1 and the lifted circuit counts n + 1 bits, on
        # the same m outputs.
        for label, (n, k, m, leaf, expect) in job.STEPS.items():
            self.assertLess(n + 1, 2 ** m, label)
            self.assertIn(expect, ("sat", "unsat", None), label)

    def test_build(self):
        e = job.build(job.make_spec("T2", "cadical195"))
        self.assertEqual((e.n, e.k, e.m, e.c1, e.c2), (2, 3, 2, 1, 0))
        self.assertFalse(e.leaf_xor)
        self.assertIsNone(e.u)
        self.assertEqual(e.unsatisfied(e.assignment(FA_DEC)), [])
        big = job.build({"label": "x", "n": 2, "k": 3, "m": 2, "c1": 1, "c2": 0,
                         "leaf": True, "solver": "cadical195"})
        self.assertTrue(big.leaf_xor)
        self.assertEqual(big.leaf_fanout, 2)
        self.assertEqual(len(big.u), 3)

    def test_status(self):
        ok = {"sat": True, "phases_ok": True, "lifted_ok": True, "independent_ok": True}
        self.assertEqual(job.status_of(ok), "sat_verified")
        self.assertEqual(job.status_of(dict(ok, independent_ok=False)), "sat_BAD")
        self.assertEqual(job.status_of({"sat": False}), "unsat_in_family")
        self.assertEqual(job.status_of({"status": "timeout"}), "timeout")

    def test_code_hashes(self):
        h = job.code_hashes()
        self.assertEqual(sorted(h), ["casebcore.py", "job_caseb.py",
                                     "test_caseb.py", "test_casebcore.py"])
        self.assertEqual(len(h["job_caseb.py"]), 64)


GOOD = {"T1": [{"status": "unsat_in_family"}],
        "T2": [{"status": "sat_verified", "lifted_gates": 5}],
        "T3": [{"status": "unsat_in_family"}],
        "T4": [{"status": "sat_verified", "lifted_gates": 12}],
        "T5": [{"status": "unsat_in_family"}]}


class Verdicts(unittest.TestCase):
    def test_control_state(self):
        self.assertEqual(job.control_state("T1", [{"status": "unsat_in_family"}]), "OK")
        self.assertEqual(job.control_state("T1", [{"status": "sat_verified"}]), "FAILED")
        self.assertEqual(job.control_state("T1", [{"status": "timeout"}]), "INCONCLUSIVE")
        self.assertEqual(job.control_state("T2", [{"status": "sat_verified"}]), "OK")
        self.assertEqual(job.control_state("T2", [{"status": "unsat_in_family"}]), "FAILED")
        self.assertEqual(job.control_state("T2", []), "INCONCLUSIVE")
        self.assertEqual(job.control_state("T4", [{"status": "sat_BAD"}]), "BUG")

    def test_open(self):
        runs = dict(GOOD, M=[{"status": "timeout"}, {"status": "timeout"}])
        self.assertEqual(job.verdicts(runs), {"control": "CONTROL_OK", "caseb": "CASEB_OPEN"})

    def test_empty(self):
        runs = dict(GOOD, M=[{"status": "timeout"}, {"status": "unsat_in_family"}])
        self.assertEqual(job.verdicts(runs), {"control": "CONTROL_OK", "caseb": "CASEB_EMPTY"})

    def test_found(self):
        runs = dict(GOOD, M=[{"status": "sat_verified", "lifted_gates": 14},
                             {"status": "timeout"}])
        self.assertEqual(job.verdicts(runs)["caseb"], "SUM6_LE_14")

    def test_conflicts(self):
        runs = dict(GOOD, M=[{"status": "sat_verified", "lifted_gates": 14},
                             {"status": "unsat_in_family"}])
        self.assertEqual(job.verdicts(runs)["caseb"], "CONFLICT_SOLVERS_DISAGREE")
        runs = dict(GOOD, M=[{"status": "sat_verified", "lifted_gates": 13}])
        self.assertEqual(job.verdicts(runs)["caseb"], "CONFLICT_SUM6_LE_13")

    def test_controls_not_ok(self):
        runs = dict(GOOD, T5=[{"status": "timeout"}], M=[{"status": "unsat_in_family"}])
        v = job.verdicts(runs)
        self.assertEqual(v["control"], "CONTROL_INCONCLUSIVE_T5")
        self.assertEqual(v["caseb"], "CASEB_EMPTY_BUT_CONTROLS_NOT_OK")
        runs = dict(GOOD, T2=[{"status": "unsat_in_family"}], T5=[{"status": "timeout"}])
        v = job.verdicts(runs)
        self.assertEqual(v["control"], "CONTROL_FAILED_T2")
        self.assertEqual(v["caseb"], "CASEB_OPEN")
        self.assertNotIn("bug", v)

    def test_bug(self):
        runs = dict(GOOD, M=[{"status": "sat_BAD", "lifted_gates": 14}])
        v = job.verdicts(runs)
        self.assertEqual(v["bug"], "BUG_UNVERIFIED_CIRCUIT")
        self.assertEqual(v["caseb"], "CASEB_OPEN")
        self.assertEqual(v["control"], "CONTROL_OK")


if __name__ == "__main__":
    unittest.main()
