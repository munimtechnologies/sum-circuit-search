# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Stdlib checks of the search-1c shape table (no network, no solver).

Hand counts (phi(P) = 4.5, phi(D) = 8; s_max = largest integer strictly below the drop):
  4P+D (26) -> P+P+D (17): drop 9  -> s_max 8   (ids 3, 4)
  6P   (27) -> 4P    (18): drop 9  -> s_max 8   (id 6)
  4P+D (26) -> D+D   (16): drop 10 -> s_max 9   (id 10)
  6P   (27) -> D+P+P (17): drop 10 -> s_max 9   (ids 11, 12, 14, 15, 16)
  6P   (27) -> D+D   (16): drop 11 -> s_max 10  (id 19)
  => (n8, n9, n10) = (3, 6, 1); bounds: five shapes at 7, five at 8.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import job_open   # noqa: E402
import job_open2  # noqa: E402

PHI = {"P": 4.5, "D": 8.0}

# closed by search 1b or by hand: must not be rerun
CLOSED = [
    ("P@0+P@0+D@0+D@0", "D@0+D@1"),                     # id 1, search 1b
    ("P@0+P@0+P@0+P@0+D@0", "D@0+P@1+P@1"),             # id 2, search 1b
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@0+P@1+P@2"),     # id 5, search 1b
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@1+P@1+P@1"),     # id 7, search 1b
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@1+P@1+P@2"),     # id 8, hand + search 1b
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+D@1+P@2"),         # id 13, hand
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@1+D@2"),         # id 17, hand
]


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


class TestOpen2Table(unittest.TestCase):
    def test_count(self):
        self.assertEqual(len(job_open2.OPEN2), 10)

    def test_subset_of_search_1b(self):
        # every shape was in search 1b, and no bound went down
        for key, proved in job_open2.OPEN2.items():
            self.assertIn(key, job_open.OPEN)
            self.assertGreaterEqual(proved, job_open.OPEN[key])

    def test_closed_left_out(self):
        for key in CLOSED:
            self.assertIn(key, job_open.OPEN)
            self.assertNotIn(key, job_open2.OPEN2)
        # 17 (search 1b) - 7 closed = 10
        self.assertEqual(len(job_open.OPEN) - len(CLOSED), len(job_open2.OPEN2))

    def test_six_wires_and_not_binary(self):
        for ins, outs in job_open2.OPEN2:
            self.assertEqual(wires(ins), 6, ins)
            self.assertNotEqual(outs, "P@0+P@1+P@2")

    def test_start_below_s_max(self):
        n8 = n9 = n10 = 0
        b7 = b8 = 0
        for (ins, outs), proved in job_open2.OPEN2.items():
            sm = s_max(ins, outs)
            self.assertIn(proved, (7, 8))
            self.assertLess(proved, sm, (ins, outs))
            n8 += sm == 8
            n9 += sm == 9
            n10 += sm == 10
            b7 += proved == 7
            b8 += proved == 8
        self.assertEqual((n8, n9, n10), (3, 6, 1))
        self.assertEqual((b7, b8), (5, 5))

    def test_main_swaps_table(self):
        # job_open2.main() must replace the module global that job_open.main() reads
        saved_open, saved_main = job_open.OPEN, job_open.main
        seen = {}
        try:
            job_open.main = lambda: seen.setdefault("open", job_open.OPEN)
            job_open2.main()
            self.assertIs(seen["open"], job_open2.OPEN2)
        finally:
            job_open.OPEN, job_open.main = saved_open, saved_main


if __name__ == "__main__":
    unittest.main()
