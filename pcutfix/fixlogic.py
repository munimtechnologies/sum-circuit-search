# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Pure helpers of job pcutfix-v1 (standard library only): the frozen state
rules and verdicts of PLAN-PCUTFIX-2026-12-30.md.

Words used here:
  cube        one of the 46 child sub-cubes pcut-v1 left open (open_cubes.json)
  grandchild  one sub-cube of a cube after march_cu splits it 4 levels deeper
              under base + P (stage X)
  stage X     every grandchild solved under base + P (pcut-v1's clauses, XOR class)
  stage E     every grandchild that timed out in stage X solved again under
              base + P-E (pcut2.PCut2, class E), same literals

Soundness of the carry-over (checked by test_pcutfix_enc.test_e_implies_xor):
every clause of P is a clause of P-E or is subsumed by one, over the same
variables. So every model of base + P-E is a model of base + P: march_cu's
cubes under base + P cover every model of base + P-E, and every UNSAT answer
under base + P stays UNSAT under base + P-E.
"""
import json

NOT_RUN = "not_run"
BAD = ("sat_BAD",)

# pcut-v1's instances (INSTANCE lines of its stdout)
BASE_NV = {"B": 1755, "A": 1813}
P_SHA = {"B": "0ee2a7b5b0f8fa7a456af4247b6310b5a79034b1b35b2673a16237aa96b0fb9c",
         "A": "f48355d930870ec10445e7e55e87e0d5e28aa0e1dd7a65661a4a2fbcc128bd7f"}
P_CLAUSES = {"B": 13287, "A": 10802}
# pcut-v1's PARENT lines for the parents it left open: (children, answered)
PCUT_V1_OPEN_PARENTS = {("B", 650): (15, 11), ("B", 670): (16, 8), ("B", 730): (9, 7),
                        ("B", 824): (16, 13), ("A", 68): (15, 10), ("A", 281): (16, 2),
                        ("A", 289): (16, 7), ("A", 335): (16, 15)}
PCUT_V1_CLOSED = {"B": 13, "A": 2}
PCUT_V1_TOTAL = {"B": 17, "A": 6}
N_CUBES = {"B": 17, "A": 29}
CLOSED = ("CLOSED_X", "CLOSED_E")


def load_open_cubes(path):
    with open(path) as fh:
        return json.load(fh)["cubes"]


def classify(res, found_statuses):
    """bug, found, unsat, timeout, not_run or error for one child result
    (already stripped of the bulky model fields)."""
    if res is None:
        return None
    s = res.get("status")
    if s in BAD:
        return "bug"
    if res.get("lifted_checked"):
        if not res.get("indep_sum_ok"):
            return "bug"
        if res.get("pmode") and res.get("indep_p_violations"):
            return "bug"
    if s == "unsat_in_family":
        return "unsat"
    if s in found_statuses:
        return "found"
    if s == "timeout":
        return "timeout"
    if s == NOT_RUN:
        return "not_run"
    return "error"


def gc_state(kx, ke):
    """Final state of one grandchild from its stage-X kind kx and its stage-E
    kind ke (None when stage E was not run for it)."""
    kinds = [kx] + ([ke] if ke is not None else [])
    if "bug" in kinds:
        return "BUG"
    if "found" in kinds:
        return "FOUND"
    if kx == "unsat":
        return "CLOSED_X"
    if kx == "timeout":
        if ke is None or ke == "not_run":
            return "UNFINISHED"
        if ke == "unsat":
            return "CLOSED_E"
        if ke == "timeout":
            return "OPEN"
        return "ERROR"
    if kx == "not_run":
        return "UNFINISHED"
    return "ERROR"


def combine(states):
    """State of a cube from its grandchildren, or of a parent from its open
    cubes: BUG, FOUND, ERROR, UNFINISHED, CLOSED_X, CLOSED_E, OPEN or EMPTY."""
    if not states:
        return "EMPTY"
    for s in ("BUG", "FOUND", "ERROR", "EMPTY", "UNFINISHED"):
        if s in states:
            return "ERROR" if s == "EMPTY" else s
    if all(s == "CLOSED_X" for s in states):
        return "CLOSED_X"
    if all(s in CLOSED for s in states):
        return "CLOSED_E"
    return "OPEN"


def family_summary(key, cube_states, parent_states, gc_states, budget_stop):
    """Frozen summary and verdict of one family (B frozen, A exploratory).
    cube_states: label -> state; parent_states: parent -> state;
    gc_states: list of all grandchild states."""
    sts = list(cube_states.values())
    n = len(sts)
    cx = sts.count("CLOSED_X")
    ce = sts.count("CLOSED_E")
    pc = sum(1 for s in parent_states.values() if s in CLOSED)
    out = {"cubes": n, "cubes_expected": N_CUBES[key], "closed": cx + ce,
           "closed_x": cx, "closed_e": ce, "open": sts.count("OPEN"),
           "parents_open_before": len(parent_states), "parents_closed": pc,
           "parents_closed_total": PCUT_V1_CLOSED[key] + pc,
           "parents_total": PCUT_V1_TOTAL[key],
           "gc_total": len(gc_states), "gc_closed_x": gc_states.count("CLOSED_X"),
           "gc_closed_e": gc_states.count("CLOSED_E"), "gc_open": gc_states.count("OPEN"),
           "budget_stop": bool(budget_stop)}
    if "BUG" in sts:
        v = "BUG"
    elif "FOUND" in sts:
        v = "FOUND"
    elif budget_stop or n != N_CUBES[key] or any(
            s in ("UNFINISHED", "ERROR", "EMPTY") for s in sts):
        v = "INCOMPLETE"
    elif cx == n:
        v = "FIX_CLOSES_ALL_X"
    elif cx + ce == n:
        v = "FIX_CLOSES_ALL_E"
    elif cx + ce > 0:
        v = "FIX_PARTIAL"
    else:
        v = "FIX_NONE"
    out["verdict"] = v
    return out


def control_verdict(states):
    vals = list(states.values())
    if not vals:
        return "CONTROL_SKIPPED"
    if any(v == "FAILED" for v in vals):
        return "CONTROL_FAILED"
    if all(v == "OK" for v in vals):
        return "CONTROL_OK"
    return "CONTROL_INCONCLUSIVE"
