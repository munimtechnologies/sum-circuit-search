# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Stdlib checks of the open-shape table (no network, no solver)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import job_open  # noqa: E402

PHI = {"P": 4.5, "D": 8.0}


def groups(name):
    out = []
    for g in name.split("+"):
        kind, w = g.split("@")
        out.append((kind, int(w)))
    return out


def wires(name):
    return sum(1 if k == "P" else 2 for k, _ in groups(name))


def phi(name):
    return sum(PHI[k] for k, _ in groups(name))


def s_max(ins, outs):
    diff = phi(ins) - phi(outs)
    s = int(diff)
    if s == diff:   # strictly less than the drop
        s -= 1
    return s


class TestOpenTable(unittest.TestCase):
    def test_count(self):
        self.assertEqual(len(job_open.OPEN), 17)

    def test_six_wires_and_not_binary(self):
        for ins, outs in job_open.OPEN:
            self.assertEqual(wires(ins), 6, ins)
            self.assertNotEqual(outs, "P@0+P@1+P@2")

    def test_start_below_s_max(self):
        n8 = n9 = n10 = 0
        for (ins, outs), proved in job_open.OPEN.items():
            sm = s_max(ins, outs)
            self.assertIn(proved, (7, 8))
            self.assertLess(proved, sm, (ins, outs))
            n8 += sm == 8
            n9 += sm == 9
            n10 += sm == 10
        self.assertEqual((n8, n9, n10), (8, 8, 1))


if __name__ == "__main__":
    unittest.main()
