# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Frozen rules of job tcert-v1 (PLAN-TCERT-2026-12-28.md).

The question: are the solver answers behind size(T) >= 12, for
T = 2y + x0 + x1 + x2 + x3, backed by proofs that a verified checker accepts,
under two separately written encoders?

By Theorem T of THEORY-SUM6-PAIR-2026-12-15.md (unreviewed), size(T) = 12 iff
TA = Ext(4, 9, 3; 0 -> 2) with at most two flip sources and
TB = Ext(4, 10, 3; 0 -> 2) with at most one flip source are both empty.
tpair-v1 and tpairdeep-v1 found TA and all 14 TB cubes UNSAT with PySAT's
CaDiCaL 1.9.5, without proof files. This job re-solves every one of those 15
instances with CaDiCaL 2.1.3 writing an LRAT proof, checks each proof with
cake_lpr, and does the same for the second encoder enc_ext2.Ext2.

Standard library only; no solver is needed to import this module.
"""

XOR = [0, 1, 1, 0]
OR = [0, 1, 1, 1]
NAB = [0, 1, 0, 0]       # f[2a + b] = 1 only for a = 0, b = 1
ANB = [0, 0, 1, 0]       # f[2a + b] = 1 only for a = 1, b = 0

TB_SIGNALS = 14          # 4 inputs + 10 gates of C'
ENCODERS = ("A", "B")    # A = extcore.Ext (published), B = enc_ext2.Ext2 (second)

# Instance sizes of the published encoder, as printed by tpair-v1 / tpairdeep-v1.
A_EXPECT = {"TA": (710, 55134), "TB": (833, 73939), "K4": (833, 74199)}

# Per-call solve limits (seconds).
BIG_LIMIT = 16200        # TB-00, TB-01 (5,388 / 5,509 s whole in tpairdeep-v1)
TARGET_LIMIT = 9000      # TA and TB-02 .. TB-13
CONTROL_LIMIT = 3600

STATUSES = ("unsat_certified", "unsat_check_rejected", "unsat_check_timeout",
            "sat_verified", "sat_BAD", "timeout", "proof_too_big", "error",
            "skipped_budget", "unknown")

# A 12-gate circuit for T found by the K4 control of tpairdeep-v1
# (out/circuit-K4-d208.txt). Inputs: x0..x3 = nodes 0..3, y = node 4;
# gate i is node 5 + i and computes f[2 * v(a) + v(b)].
HAND12 = {
    "gates": [
        (0, 1, OR),      # 5  g0 = x0 | x1
        (5, 4, XOR),     # 6  g1 = g0 ^ y
        (0, 1, XOR),     # 7  g2 = x0 ^ x1
        (2, 3, XOR),     # 8  g3 = x2 ^ x3
        (2, 7, XOR),     # 9  g4 = x2 ^ g2
        (6, 7, XOR),     # 10 g5 = g1 ^ g2
        (3, 9, XOR),     # 11 g6 = x3 ^ g4          (bit 0)
        (8, 9, NAB),     # 12 g7 = !g3 & g4
        (5, 12, XOR),    # 13 g8 = g0 ^ g7
        (6, 12, XOR),    # 14 g9 = g1 ^ g7          (bit 1)
        (10, 13, ANB),   # 15 g10 = g5 & !g8
        (15, 4, XOR),    # 16 g11 = g10 ^ y         (bit 2)
    ],
    "outs": [11, 14, 16],
}


def t_value(row):
    """2y + x0 + x1 + x2 + x3 for row bits x0..x3 = bits 0..3, y = bit 4."""
    return sum((row >> i) & 1 for i in range(4)) + 2 * ((row >> 4) & 1)


def check_netlist(circ, n_in=5):
    """True iff circ computes T on all 2^n_in rows (plain evaluation)."""
    for row in range(1 << n_in):
        v = [(row >> i) & 1 for i in range(n_in)]
        for a, b, f in circ["gates"]:
            v.append(f[2 * v[a] + v[b]])
        got = sum(v[node] << t for t, node in enumerate(circ["outs"]))
        if got != t_value(row):
            return False
    return True


def tb_label(enc, s):
    return "%s-TB-%02d" % (enc, s)


def items():
    """(label, encoder, (n, k, m, c1, c2, max_sources), cube, expect, kind, limit),
    in submission order: the two hard cubes of both encoders first, then the
    controls, then TA, then the other TB cubes from the hardest (earliest
    source) down."""
    out = []
    for s in (0, 1):
        for enc in ENCODERS:
            out.append((tb_label(enc, s), enc, (4, 10, 3, 0, 2, 1), s, "unsat", "target",
                        BIG_LIMIT))
    out += [
        ("A-K3", "A", (4, 8, 3, 1, 2, 2), None, "unsat", "control", CONTROL_LIMIT),
        ("A-K4", "A", (4, 10, 3, 0, 2, 2), None, "sat", "control", CONTROL_LIMIT),
        ("B-K1", "B", (2, 4, 2, 0, 1, 1), None, "sat", "control", CONTROL_LIMIT),
        ("B-E2", "B", (2, 2, 2, 0, 1, 2), None, "unsat", "control", CONTROL_LIMIT),
        ("B-E4", "B", (4, 8, 3, 1, 2, 2), None, "unsat", "control", CONTROL_LIMIT),
        ("B-K4", "B", (4, 10, 3, 0, 2, 2), None, "sat", "control", CONTROL_LIMIT),
    ]
    for enc in ENCODERS:
        out.append(("%s-TA" % enc, enc, (4, 9, 3, 0, 2, 2), None, "unsat", "target",
                    TARGET_LIMIT))
    for s in range(2, TB_SIGNALS):
        for enc in ENCODERS:
            out.append((tb_label(enc, s), enc, (4, 10, 3, 0, 2, 1), s, "unsat", "target",
                        TARGET_LIMIT))
    return out


def target_labels(enc):
    return ["%s-TA" % enc] + [tb_label(enc, s) for s in range(TB_SIGNALS)]


def ext2_cube_clauses(e, s):
    """Units for "no signal other than s is a flip source" in enc_ext2.Ext2
    (its source flags are e.src), the same cube tpair.cube_clauses uses on
    extcore's e.M."""
    return [[-e.src[t]] for t in range(len(e.src)) if t != s]


def cube_units(vs, s):
    return [[-vs[t]] for t in range(len(vs)) if t != s]


def amo_present(clauses, vs):
    """True iff every clause (-a, -b), a != b in vs, is among the clauses: then
    every model has at most one true variable in vs."""
    have = set(frozenset(c) for c in clauses if len(c) == 2)
    for i, a in enumerate(vs):
        for b in vs[i + 1:]:
            if frozenset((-a, -b)) not in have:
                return False
    return True


def cubes_cover(nsig, cube_of=None):
    """Enumerate every assignment of nsig source flags with at most one true
    flag and check it satisfies some cube. cube_of(s) gives the set of flags
    the cube for s forces false (default: every flag other than s).
    Returns (number checked, ok)."""
    if cube_of is None:
        def cube_of(s):
            return set(t for t in range(nsig) if t != s)
    checked = 0
    for r in range(1 << nsig):
        if bin(r).count("1") > 1:
            continue
        checked += 1
        true = set(t for t in range(nsig) if (r >> t) & 1)
        if not any(not (true & cube_of(s)) for s in range(nsig)):
            return checked, False
    return checked, True


def control_ok(expect, status):
    if expect == "sat":
        return status == "sat_verified"
    return status == "unsat_certified"


def encoder_certified(statuses, enc, cover):
    """All 15 targets of encoder enc certified and its cube cover proven."""
    return bool(cover.get(enc)) and all(
        statuses.get(lb) == "unsat_certified" for lb in target_labels(enc))


def verdict(tools_ok, pins_ok, controls_ok, cover, statuses, tests_ok):
    """statuses: label -> status for every item that ran (targets and controls).

    Order: TOOLS_FAILED; BUG (a model failed a check); T_CONFLICT (a checked
    circuit in a target family, i.e. size(T) <= 11); CONTROL_FAILED; then
    CERTIFIED_TWO_ENCODERS / CERTIFIED_PUBLISHED_ENCODER /
    CERTIFIED_SECOND_ENCODER_ONLY / PARTIAL / NOT_CERTIFIED, with
    _TESTS_FAILED appended when the unit tests did not pass."""
    if not tools_ok:
        return "TOOLS_FAILED"
    if any(st == "sat_BAD" for st in statuses.values()):
        return "BUG"
    targets = set(target_labels("A") + target_labels("B"))
    if any(statuses.get(lb) == "sat_verified" for lb in targets):
        return "T_CONFLICT"
    if not (pins_ok and controls_ok):
        return "CONTROL_FAILED"
    a = encoder_certified(statuses, "A", cover)
    b = encoder_certified(statuses, "B", cover)
    if a and b:
        v = "CERTIFIED_TWO_ENCODERS"
    elif a:
        v = "CERTIFIED_PUBLISHED_ENCODER"
    elif b:
        v = "CERTIFIED_SECOND_ENCODER_ONLY"
    elif any(statuses.get(lb) == "unsat_certified" for lb in targets):
        v = "PARTIAL"
    else:
        v = "NOT_CERTIFIED"
    if not tests_ok:
        v += "_TESTS_FAILED"
    return v


def count_certified(statuses, enc):
    return sum(1 for lb in target_labels(enc) if statuses.get(lb) == "unsat_certified")
