"""Tests for open22_sandwich.py (stdlib only). Apache-2.0.
MV2 of Munim, Inc.; made with AI agents working in MV2's name."""
import json
import os
import unittest

import open22_sandwich as o

# Hand-derived before the code ran:
# id: (s_max, DEC, threshold, status, window of still-possible profitable sizes)
EXPECTED = {
    1: (8, 5, 16, "closed_if_S6_ge_16", [8, 8]),
    2: (8, 6, 16, "closed_if_S6_ge_16", [8, 8]),
    3: (8, 4, 14, "closed_if_S6_ge_14", [8, 8]),
    4: (8, 6, 16, "closed_if_S6_ge_16", [8, 8]),
    5: (8, 5, 14, "closed_if_S6_ge_14", [8, 8]),
    6: (8, 7, 16, "closed_if_S6_ge_16", [8, 8]),
    7: (8, 5, 14, "closed_if_S6_ge_14", [8, 8]),
    8: (8, 3, 12, "closed", None),
    9: (9, 1, 11, "closed", None),
    10: (9, 5, 16, "closed_if_S6_ge_16", [9, 9]),
    11: (9, 4, 14, "closed_if_S6_ge_14", [9, 9]),
    12: (9, 6, 16, "closed_if_S6_ge_16", [9, 9]),
    13: (9, 2, 12, "closed", None),
    14: (9, 4, 14, "closed_if_S6_ge_14", [9, 9]),
    15: (9, 4, 14, "closed_if_S6_ge_14", [9, 9]),
    16: (9, 6, 16, "closed_if_S6_ge_16", [8, 9]),
    17: (9, 0, 10, "closed", None),
    18: (10, 0, 14, "closed_if_S6_ge_14", [10, 10]),
    19: (10, 5, 16, "closed_if_S6_ge_16", [8, 10]),
    20: (11, 0, 14, "closed_if_S6_ge_14", [11, 11]),
    21: (12, 0, 14, "closed_if_S6_ge_14", [12, 12]),
    22: (13, 0, 14, "closed_if_S6_ge_14", [13, 13]),
}

# s_max as printed by search 1 (GRADE-2026-12-02.md, table of open shapes).
GRADE_S_MAX = {1: 8, 2: 8, 3: 8, 4: 8, 5: 8, 6: 8, 7: 8, 8: 8, 9: 9, 10: 9,
               11: 9, 12: 9, 13: 9, 14: 9, 15: 9, 16: 9, 17: 9, 18: 10,
               19: 10, 20: 11, 21: 12, 22: 13}


class DecoderTests(unittest.TestCase):
    def test_every_decoder_is_correct(self):
        for shape in o.SHAPES:
            sid, n_p, n_d, out = shape[0], shape[1], shape[2], shape[3]
            gates, ys = shape[5]
            ok, bad = o.check_decoder(n_p + 2 * n_d, o.parse_out(out), gates, ys)
            self.assertTrue(ok, "shape %d (%s): %r" % (sid, out, bad))

    def test_broken_decoders_are_caught(self):
        groups = o.parse_out("P@0+P@1+P@1+P@2")
        gates = [("y1", "XOR", "g1", "g2"), ("a", "AND", "g1", "g2"),
                 ("y2", "AND", "a", "g3")]  # AND instead of OR: wrong
        self.assertFalse(o.check_decoder(6, groups, gates, ["g0", "y1", "y2"])[0])
        groups = o.parse_out("P@0+P@1+D@2")
        self.assertFalse(o.check_decoder(6, groups, [], ["g0", "g1", "g2p"])[0])
        # dropping the value cap makes the free decoder of shape 17 wrong
        self.assertFalse(o.check_decoder(10, groups, [], ["g0", "g1", "g2x"])[0])

    def test_known_blocks_meet_the_sandwich(self):
        # Stockmeyer's 4-gate decoder turns P+D into binary (3 units).
        gates, ys = o.DEC_P_PD
        groups = o.parse_out("P@0+P@1+D@1")
        self.assertTrue(o.check_decoder(6, groups, gates, ys)[0])


class TableTests(unittest.TestCase):
    def test_table_matches_hand_derivation(self):
        rows = {r["id"]: r for r in o.table()}
        self.assertEqual(sorted(rows), list(range(1, 23)))
        for sid, (s_max, dec, thr, status, window) in EXPECTED.items():
            r = rows[sid]
            self.assertEqual(r["s_max"], s_max, sid)
            self.assertEqual(r["s_max"], GRADE_S_MAX[sid], sid)
            self.assertEqual(r["dec"], dec, sid)
            self.assertEqual(r["threshold"], thr, sid)
            self.assertEqual(r["status"], status, sid)
            self.assertEqual(r["window"], window, sid)

    def test_counts(self):
        counts = {}
        for r in o.table():
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        self.assertEqual(counts, {"closed": 4, "closed_if_S6_ge_14": 10,
                                  "closed_if_S6_ge_16": 8})
        new_closed = [r["id"] for r in o.table()
                      if r["status"] == "closed" and r["prior"] == "new"]
        self.assertEqual(new_closed, [8, 13, 17])

    def test_new_closures_need_only_s6_at_least_12(self):
        rows = {r["id"]: r for r in o.table({5: 11, 6: 12})}
        for sid in (8, 13, 17):
            self.assertEqual(rows[sid]["status"], "closed", sid)

    def test_published_json_matches(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results", "open22-sandwich", "open22.json")
        if not os.path.exists(path):
            self.skipTest("results file not present next to this test")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        rows = {r["id"]: r for r in o.table()}
        self.assertEqual(len(data["shapes"]), 22)
        for r in data["shapes"]:
            for key in ("inputs", "outputs", "k", "n_d_in", "s_max",
                        "sat_no_circuit_up_to", "dec", "lb_sandwich",
                        "threshold", "status", "window", "prior"):
                self.assertEqual(r[key], rows[r["id"]][key], (r["id"], key))
            self.assertTrue(r["decoder_checked"], r["id"])
        self.assertEqual(data["counts"], {"closed": 4, "closed_if_S6_ge_14": 10,
                                          "closed_if_S6_ge_16": 8})


if __name__ == "__main__":
    unittest.main()
