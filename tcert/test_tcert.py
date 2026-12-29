# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Tests for job tcert-v1: the frozen rules (pure) and, when the released files
have been fetched, the instance shapes the certification relies on."""
import unittest

import tcert as tc


def stack_ready():
    try:
        import extcore  # noqa: F401
        import tpair  # noqa: F401
        import job_tpair  # noqa: F401
        import enc_ext2  # noqa: F401
        return True
    except Exception:
        return False


class Pure(unittest.TestCase):
    def test_t_value(self):
        self.assertEqual(tc.t_value(0), 0)
        self.assertEqual(tc.t_value(15), 4)
        self.assertEqual(tc.t_value(16), 2)
        self.assertEqual(tc.t_value(31), 6)

    def test_hand12(self):
        self.assertEqual(len(tc.HAND12["gates"]), 12)
        self.assertTrue(tc.check_netlist(tc.HAND12))

    def test_hand12_mutation_fails(self):
        bad = {"gates": list(tc.HAND12["gates"]), "outs": list(tc.HAND12["outs"])}
        bad["gates"][11] = (15, 4, tc.OR)
        self.assertFalse(tc.check_netlist(bad))

    def test_items(self):
        its = tc.items()
        labels = [i[0] for i in its]
        self.assertEqual(len(labels), len(set(labels)))
        self.assertEqual(len(its), 36)
        self.assertEqual(labels[:4], ["A-TB-00", "B-TB-00", "A-TB-01", "B-TB-01"])
        for enc in tc.ENCODERS:
            self.assertEqual(len(tc.target_labels(enc)), 15)
            for lb in tc.target_labels(enc):
                self.assertIn(lb, labels)
        for it in its:
            self.assertEqual(len(it), 7)
            if it[5] == "target":
                self.assertEqual(it[4], "unsat")
                if "-TB-" in it[0]:
                    self.assertEqual(it[2], (4, 10, 3, 0, 2, 1))
                    self.assertEqual(it[3], int(it[0][-2:]))
                else:
                    self.assertEqual(it[2], (4, 9, 3, 0, 2, 2))
                    self.assertIsNone(it[3])
        kinds = [it[5] for it in its]
        self.assertEqual(kinds.count("control"), 6)

    def test_cover(self):
        self.assertEqual(tc.cubes_cover(14), (15, True))
        _n, ok = tc.cubes_cover(14, cube_of=lambda s: set(range(14)))
        self.assertFalse(ok)

    def test_amo_present(self):
        cl = [[-1, -2], [-1, -3], [-3, -2], [4]]
        self.assertTrue(tc.amo_present(cl, [1, 2, 3]))
        self.assertFalse(tc.amo_present(cl[:2], [1, 2, 3]))

    def test_cube_units(self):
        self.assertEqual(tc.cube_units([7, 8, 9], 1), [[-7], [-9]])

        class E(object):
            src = [7, 8, 9]
        self.assertEqual(tc.ext2_cube_clauses(E, 0), [[-8], [-9]])

    def test_control_ok(self):
        self.assertTrue(tc.control_ok("sat", "sat_verified"))
        self.assertFalse(tc.control_ok("sat", "timeout"))
        self.assertTrue(tc.control_ok("unsat", "unsat_certified"))
        self.assertFalse(tc.control_ok("unsat", "unsat_check_timeout"))
        self.assertFalse(tc.control_ok("unsat", None))

    def test_verdict(self):
        cover = {"A": True, "B": True}
        allc = dict((lb, "unsat_certified") for enc in tc.ENCODERS
                    for lb in tc.target_labels(enc))
        V = tc.verdict
        self.assertEqual(V(True, True, True, cover, allc, True), "CERTIFIED_TWO_ENCODERS")
        self.assertEqual(V(False, True, True, cover, allc, True), "TOOLS_FAILED")
        self.assertEqual(V(True, True, True, cover, allc, False),
                         "CERTIFIED_TWO_ENCODERS_TESTS_FAILED")
        part = dict(allc)
        part["B-TB-00"] = "timeout"
        self.assertEqual(V(True, True, True, cover, part, True), "CERTIFIED_PUBLISHED_ENCODER")
        part2 = dict(allc)
        part2["A-TA"] = "unsat_check_rejected"
        self.assertEqual(V(True, True, True, cover, part2, True), "CERTIFIED_SECOND_ENCODER_ONLY")
        self.assertEqual(V(True, True, True, {"A": False, "B": True}, allc, True),
                         "CERTIFIED_SECOND_ENCODER_ONLY")
        both = dict(part)
        both["A-TB-05"] = "timeout"
        self.assertEqual(V(True, True, True, cover, both, True), "PARTIAL")
        self.assertEqual(V(True, True, True, cover, {}, True), "NOT_CERTIFIED")
        sat = dict(allc)
        sat["A-TB-03"] = "sat_verified"
        self.assertEqual(V(True, True, True, cover, sat, True), "T_CONFLICT")
        self.assertEqual(V(True, False, False, cover, sat, True), "T_CONFLICT")
        bad = dict(allc)
        bad["A-K4"] = "sat_BAD"
        self.assertEqual(V(True, True, True, cover, bad, True), "BUG")
        self.assertEqual(V(True, True, False, cover, allc, True), "CONTROL_FAILED")
        self.assertEqual(V(True, False, True, cover, allc, True), "CONTROL_FAILED")
        ctrl = dict(allc)
        ctrl["A-K4"] = "sat_verified"
        self.assertEqual(V(True, True, True, cover, ctrl, True), "CERTIFIED_TWO_ENCODERS")

    def test_count_certified(self):
        st = {"A-TA": "unsat_certified", "A-TB-00": "timeout", "B-TA": "unsat_certified"}
        self.assertEqual(tc.count_certified(st, "A"), 1)
        self.assertEqual(tc.count_certified(st, "B"), 1)


@unittest.skipUnless(stack_ready(), "released files not fetched")
class Stack(unittest.TestCase):
    def build(self, label):
        import job_tcert as jt
        it = [i for i in tc.items() if i[0] == label][0]
        return jt.build_item(it)

    def test_published_sizes(self):
        for lb, key in (("A-TA", "TA"), ("A-TB-00", "TB"), ("A-TB-13", "TB"), ("A-K4", "K4")):
            _spec, e, cl, _flags = self.build(lb)
            self.assertEqual((e.nv, len(cl)), tc.A_EXPECT[key], lb)

    def test_cube_tails(self):
        for enc in tc.ENCODERS:
            for s in (0, 5, 13):
                _spec, _e, cl, flags = self.build(tc.tb_label(enc, s))
                self.assertEqual(len(flags), 14)
                self.assertEqual(cl[-13:], tc.cube_units(flags, s))

    def test_amo(self):
        for enc in tc.ENCODERS:
            _spec, _e, cl, flags = self.build(tc.tb_label(enc, 0))
            self.assertTrue(tc.amo_present(cl, flags))
            _spec, _e, cl, flags = self.build("%s-TA" % enc)
            self.assertFalse(tc.amo_present(cl, flags))     # TA allows two sources

    def test_w_member_lifts_to_12(self):
        import extcore as ec
        import tpair as tp
        up = ec.lift(tp.W_MEMBER)
        self.assertEqual(len(up["gates"]), 12)
        self.assertTrue(tp.check_lift(up, 4, 0, 2, 3))


if __name__ == "__main__":
    unittest.main()
