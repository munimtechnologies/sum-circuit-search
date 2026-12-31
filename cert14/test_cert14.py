# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests of cert14.py. The verdict tests need only the standard library; the
rebuild tests need the encoders fetched by fetch_cert14.py and are skipped
when those files are missing."""
import hashlib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cert14 as c4  # noqa: E402


def have(*names):
    return all(os.path.exists(os.path.join(HERE, n)) for n in names)


def rec(status, pin_ok=True):
    return {"status": status, "pin": {"ok": pin_ok}}


class TestVerdict(unittest.TestCase):
    def test_certified(self):
        r = {"M1": rec("unsat_certified"), "M2": rec("unsat_certified"), "M1b": rec("timeout")}
        self.assertEqual(c4.verdict(True, r), "CERTIFIED_M1_M2")

    def test_order(self):
        good = {"M1": rec("unsat_certified"), "M2": rec("unsat_certified")}
        self.assertEqual(c4.verdict(False, good), "TOOLS_FAILED")
        sat = dict(good, M1b=rec("sat_unexpected"))
        self.assertEqual(c4.verdict(True, sat), "SAT_FOUND")
        pin = dict(good, M2=rec("unsat_certified", pin_ok=False))
        self.assertEqual(c4.verdict(True, pin), "PIN_MISMATCH")
        part = dict(good, M1=rec("unsat_check_rejected"))
        self.assertEqual(c4.verdict(True, part), "NOT_CERTIFIED")
        self.assertEqual(c4.verdict(True, {"M2": rec("unsat_certified")}), "PIN_MISMATCH")

    def test_pins_are_sha256(self):
        for lb in c4.ITEMS:
            for key in ("cnf_sha256", "old_proof_sha256"):
                h = c4.PINS[lb][key]
                self.assertEqual(len(h), 64)
                int(h, 16)

    def test_dimacs_and_binding(self):
        cl = [[1, -2], [2, 3], [-1]]
        text = c4.dimacs(3, cl)
        self.assertEqual(text, "p cnf 3 3\n1 -2 0\n2 3 0\n-1 0\n")
        self.assertEqual(c4.binding_cnf(3, cl), "p cnf 3 2\n1 -2 0\n2 3 0\n")


@unittest.skipUnless(have("job_cert.py", "brute.py"), "job_cert.py not fetched")
class TestSameDimacsAsJobCert(unittest.TestCase):
    def test_same_text(self):
        import job_cert as jc
        cl = [[1, -2], [2, 3], [-1]]
        self.assertEqual(c4.dimacs(3, cl), jc.dimacs(3, cl))


@unittest.skipUnless(have("enc_ext2.py"), "enc_ext2.py not fetched")
class TestRebuildM2(unittest.TestCase):
    def test_size(self):
        nv, cl, _p = c4.build("M2")
        print("M2 size %d %d sha256 %s" % (nv, len(cl),
              hashlib.sha256(c4.dimacs(nv, cl).encode()).hexdigest()))
        self.assertEqual((nv, len(cl)), (1111, 23379))


@unittest.skipUnless(have("enc2.py", "brute.py", "stagecore.py"), "encoders not fetched")
class TestRebuildM1(unittest.TestCase):
    def test_size_enc2(self):
        nv, cl, _p = c4.build("M1")
        print("M1 size %d %d" % (nv, len(cl)))
        self.assertEqual((nv, len(cl)), (1334, 141404))

    def test_size_stagecore(self):
        nv, cl, _p = c4.build("M1b")
        print("M1b size %d %d" % (nv, len(cl)))
        self.assertEqual((nv, len(cl)), (618, 6825))


if __name__ == "__main__":
    unittest.main()
