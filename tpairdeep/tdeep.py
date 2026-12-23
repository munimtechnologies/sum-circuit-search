# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Frozen rules of job tpairdeep-v1 (PLAN-TPAIRDEEP-2026-12-23.md).
Standard library only.

tpair-v1 left two cubes of TB = Ext(4, 10, 3; 0 -> 2) with one flip source
unanswered: TB-00 and TB-01 (the flip source is input 0, resp. input 1).
TA and the other 12 TB cubes were UNSAT. This job closes or opens TB-00 and
TB-01 by two independent routes:

  cnc   march_cu splits the cube (level 1); every child is solved; a child
        that times out is split again (level 2) and every grandchild solved.
  long  the whole cube, solved once with a long time limit.

A cube is CLOSED if either route shows every part UNSAT; FOUND if any part
gives a checked circuit (11 gates for T, so size(T) = 11 given TA UNSAT).
"""

ANSWERED = ("sat_verified", "unsat_in_family")
NOT_RUN = "not_run"
TARGETS = (0, 1)                 # TB cubes left open by tpair-v1
CONTROL_UNSAT_CUBE = 9           # TB-09: UNSAT in 66 s in tpair-v1
# (vars, clauses) printed by tpair-v1 for the same specs.
EXPECTED = {"TB": (833, 73939), "K4": (833, 74199)}


def tb_label(s):
    return "TB-%02d" % s


def child_label(parent, j):
    return "%s-d%03d" % (parent, j)


def child_specs(spec, plabel, prefix, cubes, limit):
    """One spec per cube: the parent's prefix literals plus the cube's own."""
    out = []
    for j, c in enumerate(cubes):
        s = dict(spec)
        s["label"] = child_label(plabel, j)
        s["cnc"] = [int(x) for x in prefix] + [int(x) for x in c]
        s["limit"] = limit
        out.append(s)
    return out


def cnc_closed(level1, level2):
    """True if every level-1 child is UNSAT, or timed out and was split
    again with every grandchild UNSAT. level2: child step -> results."""
    if not level1:
        return False
    for r in level1:
        st = r.get("status")
        if st == "unsat_in_family":
            continue
        if st == "timeout":
            kids = level2.get(r.get("step")) or []
            if kids and all(k.get("status") == "unsat_in_family" for k in kids):
                continue
        return False
    return True


def routes(level1, level2, long_result):
    return {"cnc": cnc_closed(level1, level2),
            "long": bool(long_result) and long_result.get("status") == "unsat_in_family"}


def cube_state(level1, level2, long_result):
    """Checked in this order: BUG, CONFLICT, FOUND, CLOSED, ERROR,
    UNFINISHED, OPEN."""
    every = list(level1) + [k for ks in level2.values() for k in ks]
    if long_result:
        every.append(long_result)
    sts = [r.get("status") for r in every]
    rt = routes(level1, level2, long_result)
    if "sat_BAD" in sts:
        return "BUG"
    found = "sat_verified" in sts
    if found and (rt["cnc"] or rt["long"]):
        return "CONFLICT"
    if found:
        return "FOUND"
    if rt["cnc"] or rt["long"]:
        return "CLOSED"
    if "error" in sts:
        return "ERROR"
    if NOT_RUN in sts:
        return "UNFINISHED"
    return "OPEN"


def control_state(want, results):
    """A split known-answer instance: 'sat' wants a checked circuit in some
    child, 'unsat' wants every child UNSAT."""
    sts = [r.get("status") for r in results]
    if "sat_BAD" in sts:
        return "FAILED"
    if want == "sat":
        if "sat_verified" in sts:
            return "OK"
        if sts and all(s == "unsat_in_family" for s in sts):
            return "FAILED"
        return "INCONCLUSIVE"
    if "sat_verified" in sts:
        return "FAILED"
    if sts and all(s == "unsat_in_family" for s in sts):
        return "OK"
    return "INCONCLUSIVE"


def control_verdict(states, instances_ok):
    if not instances_ok:
        return "CONTROL_FAILED_INSTANCE"
    bad = sorted(k for k in states if states[k] == "FAILED")
    unknown = sorted(k for k in states if states[k] != "OK" and states[k] != "FAILED")
    if bad:
        return "CONTROL_FAILED_" + "_".join(bad)
    if unknown:
        return "CONTROL_INCONCLUSIVE_" + "_".join(unknown)
    return "CONTROL_OK"


def t_verdict(states, found_gates, control, tests_ok):
    """Combined with tpair-v1 (TA UNSAT, TB-02..TB-13 UNSAT, best 12 gates):
    T_UNRELIABLE, CONFLICT_T_LE_10, T_EQ_11, T_EQ_12, T_GE_11."""
    vals = [states[k] for k in sorted(states)]
    if any(v in ("BUG", "CONFLICT") for v in vals):
        return "T_UNRELIABLE"
    if any(v == "FOUND" for v in vals):
        g = min(found_gates) if found_gates else None
        if g is not None and g <= 10:
            return "CONFLICT_T_LE_10"
        return "T_EQ_11"
    if vals and all(v == "CLOSED" for v in vals):
        t = "T_EQ_12"
        if control != "CONTROL_OK" or not tests_ok:
            t += "_BUT_CONTROLS_NOT_OK"
        return t
    return "T_GE_11"


def strip(res):
    """A result without the bulky fields, for stdout and the summary."""
    return dict((a, b) for a, b in res.items() if a not in ("cprime", "lifted", "spec"))
