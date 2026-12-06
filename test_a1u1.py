# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Stdlib tests for the cube logic of job_a1u1.py (job sstar-a1u1-v1).
They import only job_a1u1 (which imports job_sstarcert lazily inside main()).
Every expected value was worked out by hand."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import job_a1u1 as A  # noqa: E402

# occurrences: 1 -> 3, 2 -> 2, 3 -> 3, 4 -> 1  => order 1, 3, 2, 4
CL = [[1, 2], [-1, 3], [1, -3], [2, 3, 4]]


class SplitVars(unittest.TestCase):
    def test_most_frequent_first(self):
        self.assertEqual(A.split_vars(CL, 2), [1, 3])
        self.assertEqual(A.split_vars(CL, 4), [1, 3, 2, 4])
        self.assertEqual(A.split_vars(CL, 9), [1, 3, 2, 4])

    def test_exclude_literals(self):
        self.assertEqual(A.split_vars(CL, 2, exclude=[-1]), [3, 2])
        self.assertEqual(A.split_vars(CL, 2, exclude=[1, -3]), [2, 4])


class Cubes(unittest.TestCase):
    def test_all_sign_patterns(self):
        self.assertEqual(A.cubes([], [1, 3]), [[1, 3], [1, -3], [-1, 3], [-1, -3]])
        self.assertEqual(A.cubes([5], [2]), [[5, 2], [5, -2]])
        self.assertEqual(len(A.cubes([], [1, 2, 3, 4])), 16)
        self.assertEqual(A.cubes([7], []), [[7]])

    def test_covers(self):
        self.assertTrue(A.covers(A.cubes([], [1, 3])))
        self.assertTrue(A.covers([[]]))
        self.assertTrue(A.covers([[1], [-1, 2], [-1, -2]]))
        self.assertFalse(A.covers(A.cubes([], [1, 3])[:3]))          # one missing
        self.assertFalse(A.covers(A.cubes([], [1]) + [[1]]))         # overlap
        self.assertFalse(A.covers([[1, 2], [-1]]))                   # 1, -2 missing

    def test_tag(self):
        self.assertEqual(A.cube_tag([]), "whole")
        self.assertEqual(A.cube_tag([3, -12]), "p3_n12")


class Limits(unittest.TestCase):
    def test_limit_for(self):
        self.assertEqual(A.limit_for(3600, 10000), 3600)
        self.assertEqual(A.limit_for(3600, 1000), 700)
        self.assertEqual(A.limit_for(3600, 330), 60)
        self.assertIsNone(A.limit_for(3600, 200))


class PartitionTests(unittest.TestCase):
    def test_split_and_certify(self):
        p = A.Partition(A.cubes([], [1]))
        self.assertFalse(p.all_certified())
        p.mark([1], "unsat_certified")
        p.split([-1], A.cubes([-1], [2]))
        self.assertEqual(sorted(p.leaves), [(-1, -2), (-1, 2), (1,)])
        self.assertTrue(p.cover_ok())
        self.assertFalse(p.all_certified())
        p.mark([-1, 2], "unsat_certified")
        p.mark([-1, -2], "unsat_certified")
        self.assertTrue(p.all_certified())
        self.assertEqual(p.counts(), {"unsat_certified": 3})

    def test_timeout_leaf_blocks(self):
        p = A.Partition(A.cubes([], [1, 2]))
        for c in A.cubes([], [1, 2])[:3]:
            p.mark(c, "unsat_certified")
        p.mark([-1, -2], "timeout")
        self.assertFalse(p.all_certified())
        self.assertTrue(p.cover_ok())

    def test_empty_is_not_certified(self):
        p = A.Partition([])
        self.assertFalse(p.all_certified())


class Verdict(unittest.TestCase):
    def test_verdicts(self):
        self.assertEqual(A.verdict(False, [], "unsat_certified", True), "CONTROL_FAILED")
        self.assertEqual(A.verdict(True, ["main_p1"], None, False), "SAT_FOUND")
        self.assertEqual(A.verdict(True, [], "unsat_certified", False), "CERTIFIED")
        self.assertEqual(A.verdict(True, [], "timeout", True), "CERTIFIED")
        self.assertEqual(A.verdict(True, [], "timeout", False), "NOT_CERTIFIED")


if __name__ == "__main__":
    unittest.main()
