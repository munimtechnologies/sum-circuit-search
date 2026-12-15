# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Helpers for job tpair-v1: the exact size of T(y; x0..x3) = 2y + x0+x1+x2+x3.

Theory: THEORY-SUM6-PAIR-2026-12-15.md. Plan and frozen predictions:
PLAN-TPAIR-2026-12-15.md.

T is SUM_6 with two inputs set equal. By Theorem T of the theory note,
size(T) >= 12 if and only if both of these families are empty:
  TA  Ext(4, 9, 3; 0 -> 2), at most two flip sources;
  TB  Ext(4, 10, 3; 0 -> 2), at most one flip source.
A member of either lifts to a circuit for T (the new input y is the last
one), which is then checked on all 32 rows by two evaluators.

Only the standard library and extcore.py are needed here.
"""
import extcore as ec

XOR = [0, 1, 1, 0]
AND = [0, 0, 0, 1]
OR = [0, 1, 1, 1]

ANSWERED = ("sat_verified", "unsat_in_family")


def _g(j, l, f, flip=(0, 0)):
    return {"pair": [j, l], "f": list(f), "flip": [flip[0], flip[1]]}


def _o(node, neg=0, flip=0):
    return {"node": node, "neg": neg, "flip": flip}


# A member of Ext(2, 4, 2; 0 -> 1) with ONE flip source (input 0). It lifts
# to the 5-gate full adder  r = y0 ^ x, sum = r ^ y1, u = y0 ^ y1,
# a = r & u, carry = y0 ^ a, in which the new input x is read once.
K1_MEMBER = {"n": 2, "gates": [
    _g(0, 1, XOR),               # node 2: u = y0 ^ y1
    _g(0, 1, XOR, (1, 0)),       # node 3: (y0 ^ flag) ^ y1
    _g(0, 2, AND, (1, 0)),       # node 4: (y0 ^ flag) & u
    _g(0, 4, XOR),               # node 5: y0 ^ node4
], "outs": [_o(3), _o(5)]}

# A member of Ext(4, 10, 3; 0 -> 2) with two flip sources (nodes 8 and 11).
# Phase 0 is "full adder, half adder, half adder" for SUM_4; it lifts to a
# 12-gate circuit for T: bit1 = c1 ^ c2 ^ y, bit2 = MAJ(c1, c2, y).
W_MEMBER = {"n": 4, "gates": [
    _g(0, 1, XOR),               # node 4:  p  = x0 ^ x1
    _g(0, 1, AND),               # node 5:  t  = x0 & x1
    _g(2, 4, AND),               # node 6:  q  = x2 & p
    _g(2, 4, XOR),               # node 7:  s1 = x2 ^ p
    _g(5, 6, OR),                # node 8:  c1 = t | q = MAJ(x0, x1, x2)
    _g(3, 7, XOR),               # node 9:  s  = x3 ^ s1          (bit 0)
    _g(3, 7, AND),               # node 10: c2 = x3 & s1
    _g(8, 10, XOR),              # node 11: u  = c1 ^ c2          (bit 1, flagged)
    _g(8, 11, AND, (1, 0)),      # node 12: w  = (c1 ^ flag) & u
    _g(8, 12, XOR),              # node 13: c1 ^ w                (bit 2)
], "outs": [_o(9), _o(11, 0, 1), _o(13)]}

# (label, n, k, m, c1, c2, max_sources, expected answer, time limit in seconds)
CONTROLS = (
    ("K1", 2, 4, 2, 0, 1, 1, "sat", 600),      # K1_MEMBER is in it
    ("K2", 2, 3, 2, 0, 1, 1, "unsat", 600),    # would lift to a 4-gate full adder
    ("K3", 4, 8, 3, 1, 2, 2, "unsat", 3600),   # would lift to a 10-gate F(5,1)
    ("K4", 4, 10, 3, 0, 2, 2, "sat", 3600),    # W_MEMBER is in it
)
TA = ("TA", 4, 9, 3, 0, 2, 2)
TB = ("TB", 4, 10, 3, 0, 2, 1)
TB_CUBES = 14                                  # one per signal of C' (4 inputs + 10 gates)
TB_LABELS = ["TB-%02d" % s for s in range(TB_CUBES)]


def make_spec(label, n, k, m, c1, c2, ms, limit, cube=None, expect=None,
              solver="cadical195"):
    return {"label": label, "n": n, "k": k, "m": m, "c1": c1, "c2": c2, "ms": ms,
            "limit": limit, "cube": cube, "expect": expect, "solver": solver}


def all_specs(solver="cadical195", ta_limit=10800, tb_limit=3600):
    """Controls first, then TA, then the 14 cubes of TB."""
    specs = [make_spec(lb, n, k, m, c1, c2, ms, lim, expect=ex, solver=solver)
             for lb, n, k, m, c1, c2, ms, ex, lim in CONTROLS]
    lb, n, k, m, c1, c2, ms = TA
    specs.append(make_spec(lb, n, k, m, c1, c2, ms, ta_limit, solver=solver))
    lb, n, k, m, c1, c2, ms = TB
    for s in range(TB_CUBES):
        specs.append(make_spec(TB_LABELS[s], n, k, m, c1, c2, ms, tb_limit, cube=s,
                               solver=solver))
    return specs


def cube_clauses(e, s):
    """Unit clauses for "no signal other than s is a flip source". The cubes
    s = 0 .. n+k-1 together cover every assignment with at most one source."""
    return [[-e.M[t]] for t in range(len(e.M)) if t != s]


def lift_target(n, c1, c2, row):
    """Value a lifted circuit must give on `row` of its n + 1 inputs: the
    first n bits are counted, bit n (the new input) adds c2 - c1."""
    low = row & ((1 << n) - 1)
    return c1 + bin(low).count("1") + (c2 - c1) * ((row >> n) & 1)


def lift_ok(circ, n, c1, c2):
    """Check a lifted circuit on every row with extcore.evaluate."""
    for row in range(1 << (n + 1)):
        bits = [(row >> i) & 1 for i in range(n + 1)]
        out = ec.evaluate(circ, bits)
        if sum(b << t for t, b in enumerate(out)) != lift_target(n, c1, c2, row):
            return False
    return True


def check_lift(circ, n, c1, c2, m):
    """The same check again with no extcore code and different arithmetic."""
    k = n + 1
    gates = circ["gates"]
    outs = circ["outs"]
    if len(outs) != m:
        return False
    for idx, g in enumerate(gates):
        if len(g) != 3:
            return False
        a, b, f = g
        if not (0 <= a < k + idx and 0 <= b < k + idx):
            return False
        if len(f) != 4 or any(x not in (0, 1) for x in f):
            return False
    for node, neg in outs:
        if not (0 <= node < k + len(gates)) or neg not in (0, 1):
            return False
    for row in range(2 ** k):
        v = {}
        for i in range(k):
            v[i] = (row // (2 ** i)) % 2
        for idx, (a, b, f) in enumerate(gates):
            v[k + idx] = f[v[a] * 2 + v[b]]
        want = c1 + sum(v[i] for i in range(n)) + (c2 - c1) * v[n]
        if want >= 2 ** m:
            return False
        for t, (node, neg) in enumerate(outs):
            if (v[node] ^ neg) != (want // (2 ** t)) % 2:
                return False
    return True


def describe(dec, spec):
    """Lift a decoded C' and run every check; fields of a child's answer."""
    n, c1, c2, m = spec["n"], spec["c1"], spec["c2"], spec["m"]
    up = ec.lift(dec)
    src = ec.flip_sources(dec)
    cube = spec.get("cube")
    return {"cprime": dec, "lifted": up, "lifted_gates": len(up["gates"]),
            "sources": src,
            "phases_ok": bool(ec.phases_ok(dec, c1, c2)),
            "lifted_ok": bool(lift_ok(up, n, c1, c2)),
            "independent_ok": bool(check_lift(up, n, c1, c2, m)),
            "cube_ok": bool(cube is None or all(s == cube for s in src))}


def status_of(res):
    if res.get("sat") is True:
        ok = (res.get("phases_ok") and res.get("lifted_ok") and
              res.get("independent_ok") and res.get("cube_ok"))
        return "sat_verified" if ok else "sat_BAD"
    if res.get("sat") is False:
        return "unsat_in_family"
    return res.get("status", "error")


def netlist(circ):
    """Readable text form of a lifted circuit; the new input is called y."""
    names = {(0, 0, 0, 1): "AND", (0, 1, 1, 0): "XOR", (0, 1, 1, 1): "OR"}
    k = circ["n"]

    def nm(s):
        if s < k - 1:
            return "x%d" % s
        if s == k - 1:
            return "y"
        return "g%d" % (s - k)

    lines = ["inputs x0..x%d, y" % (k - 2)]
    for i, (a, b, f) in enumerate(circ["gates"]):
        lines.append("g%d = %s(%s, %s)" % (
            i, names.get(tuple(f), "f" + "".join(map(str, f))), nm(a), nm(b)))
    for t, (node, neg) in enumerate(circ["outs"]):
        lines.append("out%d = %s%s" % (t, "NOT " if neg else "", nm(node)))
    return "\n".join(lines) + "\n"


# -- verdicts (frozen in PLAN-TPAIR-2026-12-15.md) ---------------------------
def final(rs):
    """One status for all runs of a label."""
    st = [r.get("status") for r in rs]
    if "sat_BAD" in st:
        return "sat_BAD"
    if "sat_verified" in st and "unsat_in_family" in st:
        return "conflict"
    for s in ("sat_verified", "unsat_in_family", "timeout"):
        if s in st:
            return s
    return "error" if st else "missing"


def control_states(runs):
    out = {}
    for c in CONTROLS:
        lb, expect = c[0], c[7]
        fin = final(runs.get(lb, []))
        good = "sat_verified" if expect == "sat" else "unsat_in_family"
        if fin == good:
            out[lb] = "OK"
        elif fin in ("sat_verified", "unsat_in_family", "sat_BAD", "conflict"):
            out[lb] = "FAILED"
        else:
            out[lb] = "INCONCLUSIVE"
    return out


def best_gates(runs, hand_gates=None):
    """Fewest gates of a checked circuit for T (K4, TA, TB cubes, hand circuit)."""
    best = hand_gates
    for lb in ["K4", "TA"] + TB_LABELS:
        for r in runs.get(lb, []):
            if r.get("status") == "sat_verified":
                g = r.get("lifted_gates")
                if g is not None and (best is None or g < best):
                    best = g
    return best


def t_verdict(runs, hand_gates=None):
    best = best_gates(runs, hand_gates)
    ta = final(runs.get("TA", []))
    tb = [final(runs.get(lb, [])) for lb in TB_LABELS]
    if any(x in ("conflict", "sat_BAD") for x in [ta] + tb):
        return "T_UNRELIABLE"
    if best is not None and best <= 9:
        return "CONFLICT_T_LE_9"
    if best == 10:
        return "T_EQ_10"
    if best == 11:
        return "T_EQ_11" if ta == "unsat_in_family" else "T_LE_11"
    if ta == "unsat_in_family" and all(x == "unsat_in_family" for x in tb):
        return "T_EQ_12" if best == 12 else "T_GE_12"
    if ta == "unsat_in_family":
        return "T_GE_11"
    return "T_OPEN"


def verdicts(runs, tests_ok, hand_gates=None):
    out = {"tests": "TESTS_OK" if tests_ok else "TESTS_FAILED"}
    every = [r for rs in runs.values() for r in rs]
    if any(r.get("status") == "sat_BAD" for r in every):
        out["bug"] = "BUG_UNVERIFIED_CIRCUIT"
    states = control_states(runs)
    bad = sorted(c for c in states if states[c] == "FAILED")
    unknown = sorted(c for c in states if states[c] == "INCONCLUSIVE")
    if bad:
        out["control"] = "CONTROL_FAILED_" + "_".join(bad)
    elif unknown:
        out["control"] = "CONTROL_INCONCLUSIVE_" + "_".join(unknown)
    else:
        out["control"] = "CONTROL_OK"
    t = t_verdict(runs, hand_gates)
    # Every verdict below rests on an UNSAT answer, so it needs the controls.
    if t in ("T_EQ_12", "T_GE_12", "T_EQ_11", "T_GE_11") and (
            out["control"] != "CONTROL_OK" or "bug" in out):
        t += "_BUT_CONTROLS_NOT_OK"
    out["t"] = t
    out["ta"] = final(runs.get("TA", []))
    fin = dict((lb, final(runs.get(lb, []))) for lb in TB_LABELS)
    out["tb_unsat"] = len([lb for lb in TB_LABELS if fin[lb] == "unsat_in_family"])
    out["tb_open"] = [lb for lb in TB_LABELS if fin[lb] not in ANSWERED]
    out["best_gates"] = best_gates(runs, hand_gates)
    return out
