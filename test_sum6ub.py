# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Standard-library tests for job_sum6ub.py (no PySAT needed).

Every expected value was worked out by hand.
"""
import unittest

import extcore as ec
import job_sum6ub as job

# 5-gate full adder on (x0, x1, x2): 3 = x0^x2, 4 = x1^x2, 5 = 3&4,
# 6 = 5^x2 (carry), 7 = 3^x1 (sum). Computes SUM_3 on 2 output bits.
FULL_ADDER = {"n": 3, "gates": [
    [0, 2, ec.XOR], [1, 2, ec.XOR], [3, 4, ec.AND], [5, 2, ec.XOR], [3, 1, ec.XOR],
], "outs": [[7, 0], [6, 0]]}

# The C' of test_extcore.py: lifts to a 5-gate SUM_3 circuit.
CPRIME = {"n": 2, "gates": [
    {"pair": [0, 1], "f": ec.XOR, "flip": [0, 0]},
    {"pair": [1, 2], "f": ec.AND, "flip": [1, 0]},
    {"pair": [1, 3], "f": ec.XOR, "flip": [0, 0]},
], "outs": [{"node": 2, "neg": 0, "flip": 1}, {"node": 4, "neg": 0, "flip": 0}]}


class Checker(unittest.TestCase):
    def test_full_adder_passes(self):
        self.assertTrue(job.check_circuit(FULL_ADDER, 3, 0, m=2))

    def test_offset_one_fails(self):
        # The full adder computes x0+x1+x2, not 1+x0+x1+x2.
        self.assertFalse(job.check_circuit(FULL_ADDER, 3, 1, m=2))

    def test_wrong_polarity_fails(self):
        bad = dict(FULL_ADDER, outs=[[7, 1], [6, 0]])
        self.assertFalse(job.check_circuit(bad, 3, 0, m=2))

    def test_forward_reference_rejected(self):
        bad = {"gates": [[0, 3, ec.XOR]], "outs": [[3, 0], [3, 0]]}
        self.assertFalse(job.check_circuit(bad, 3, 0, m=2))

    def test_wrong_output_count_rejected(self):
        self.assertFalse(job.check_circuit(FULL_ADDER, 3, 0, m=3))

    def test_lifted_cprime_passes(self):
        up = ec.lift(CPRIME)
        self.assertEqual(len(up["gates"]), 5)
        self.assertTrue(job.check_circuit(up, 3, 0, m=2))

    def test_netlist(self):
        text = job.netlist(FULL_ADDER)
        lines = text.splitlines()
        self.assertEqual(lines[0], "inputs x0..x2")
        self.assertEqual(lines[1], "g0 = XOR(x0, x2)")
        self.assertEqual(lines[3], "g2 = AND(g0, g1)")
        self.assertEqual(lines[6], "out0 = g4")
        self.assertEqual(lines[7], "out1 = g3")


class Plan(unittest.TestCase):
    def test_specs(self):
        self.assertEqual(job.make_spec("U3", "glucose4"),
                         {"label": "U3", "n": 5, "k": 13, "m": 3, "c1": 0, "c2": 1,
                          "solver": "glucose4"})
        self.assertEqual(job.make_spec("U1", "cadical195")["k"], 10)
        self.assertEqual(job.make_spec("U2", "cadical195")["k"], 12)
        self.assertEqual(job.make_spec("A3", "cadical195")["c1"], 0)

    def test_targets_fit_three_bits(self):
        # n + c2 + ... : the largest value in any step is 5 + 1 = 6 < 8.
        for label, (n, k, c1, c2) in job.STEPS.items():
            self.assertLess(n + max(c1, c2), 8, label)
        e = ec.Ext(5, 1, 3, 0, 1)
        self.assertEqual(e.R, 32)

    def test_status(self):
        ok = {"sat": True, "phases_ok": True, "lifted_ok": True, "independent_ok": True}
        self.assertEqual(job.status_of(ok), "sat_verified")
        self.assertEqual(job.status_of(dict(ok, independent_ok=False)), "sat_BAD")
        self.assertEqual(job.status_of({"sat": False}), "unsat_in_family")
        self.assertEqual(job.status_of({"status": "timeout"}), "timeout")


class Verdicts(unittest.TestCase):
    def test_typical(self):
        runs = {"A3": [{"status": "sat_verified", "lifted_gates": 11}],
                "U1": [{"status": "timeout"}, {"status": "sat_verified", "lifted_gates": 12}],
                "U2": [{"status": "timeout"}],
                "U3": [{"status": "unsat_in_family"}]}
        self.assertEqual(job.verdicts(runs), {"control": "CONTROL_OK", "f51": "F51_LE_12",
                                              "sum6": "SUM6_NOT_IMPROVED"})

    def test_improvements_and_conflicts(self):
        runs = {"A3": [{"status": "sat_verified", "lifted_gates": 10}],
                "U1": [{"status": "sat_verified", "lifted_gates": 11}],
                "U2": [{"status": "sat_verified", "lifted_gates": 14},
                       {"status": "sat_BAD", "lifted_gates": 13}],
                "U3": [{"status": "sat_verified", "lifted_gates": 15}]}
        v = job.verdicts(runs)
        self.assertEqual(v["bug"], "BUG_UNVERIFIED_CIRCUIT")
        self.assertEqual(v["control"], "CONTRADICTS_SUM5_EQ_11")
        self.assertEqual(v["f51"], "CONFLICT_F51_LE_11")
        self.assertEqual(v["sum6"], "SUM6_LE_14")

    def test_fifteen_and_missing_control(self):
        runs = {"A3": [{"status": "timeout"}],
                "U3": [{"status": "sat_verified", "lifted_gates": 15}]}
        v = job.verdicts(runs)
        self.assertEqual(v["control"], "CONTROL_NOT_SAT")
        self.assertEqual(v["f51"], "F51_NOT_FOUND")
        self.assertEqual(v["sum6"], "SUM6_LE_15")
        self.assertNotIn("bug", v)

    def test_conflict_thirteen(self):
        runs = {"U3": [{"status": "sat_verified", "lifted_gates": 13}]}
        self.assertEqual(job.verdicts(runs)["sum6"], "CONFLICT_SUM6_LE_13")


if __name__ == "__main__":
    unittest.main()
