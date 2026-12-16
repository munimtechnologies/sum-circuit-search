# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Pure helpers of job cncdeep-v1 (standard library only).

cncdeep-v1 takes the sampled sub-cubes that timed out in the pilot
cncpilot-v1, splits each one 4 levels deeper and solves every child. This
module holds the frozen rules of PLAN-CNCDEEP-2026-12-16.md: the state of a
re-split parent, the control states, and the per-target summary and verdict.
"""
import cncpilot as cp

FEASIBLE_SECONDS = cp.FEASIBLE_SECONDS  # 500,000 CPU seconds per target cube
NOT_RUN = "not_run"  # a child the time budget never started


def strip(res):
    """A result without the bulky model fields."""
    return dict((a, b) for a, b in res.items() if a not in ("cprime", "d", "lifted"))


def parent_state(results):
    """BUG, FOUND, ERROR, UNFINISHED, CLOSED, OPEN or EMPTY for the children
    of one re-split parent. CLOSED = every child UNSAT in the family."""
    sts = [r.get("status") for r in results]
    if not sts:
        return "EMPTY"
    if any(s in cp.BAD for s in sts):
        return "BUG"
    if any(s in cp.FOUND for s in sts):
        return "FOUND"
    if any(s not in cp.ANSWERED and s not in ("timeout", NOT_RUN) for s in sts):
        return "ERROR"
    if any(s == NOT_RUN for s in sts):
        return "UNFINISHED"
    if all(s == "unsat_in_family" for s in sts):
        return "CLOSED"
    return "OPEN"


def parent_cost(results, limit):
    """CPU seconds the children cost (timeouts count as the full limit;
    children never started count 0)."""
    return round(sum(cp.cube_time(r, limit) for r in results
                     if r.get("status") != NOT_RUN), 2)


def control_state(pstate, want):
    """OK, FAILED or INCONCLUSIVE for a re-split control parent."""
    if pstate in ("BUG", "MISMATCH"):
        return "FAILED"
    if want == "sat":
        if pstate == "FOUND":
            return "OK"
        if pstate == "CLOSED":
            return "FAILED"
        return "INCONCLUSIVE"
    if pstate == "CLOSED":
        return "OK"
    if pstate == "FOUND":
        return "FAILED"
    return "INCONCLUSIVE"


def deep_summary(states, costs, pilot, feasible=FEASIBLE_SECONDS):
    """Frozen summary of one target. `states`/`costs` are those of the k
    re-split parents (a sample of the pilot's timeouts when k is smaller).
    `pilot` holds n_cubes, sampled, timeouts and answered_seconds of the
    pilot. The projection replaces each pilot timeout (300 s) by the mean
    cost of a re-split parent:

      projected = n_cubes / sampled * (answered_seconds + timeouts * mean_cost)

    It is a lower bound unless every re-split parent is CLOSED."""
    k = len(states)
    closed = states.count("CLOSED")
    mean_cost = (sum(costs) / k) if k else 0.0
    total = pilot["answered_seconds"] + pilot["timeouts"] * mean_cost
    projected = pilot["n_cubes"] * total / float(pilot["sampled"])
    out = {"parents": k, "closed": closed, "open": states.count("OPEN"),
           "found": states.count("FOUND"), "unfinished": states.count("UNFINISHED"),
           "errors": states.count("ERROR") + states.count("EMPTY"),
           "bugs": states.count("BUG"),
           "closed_ci95": [round(x, 4) for x in cp.wilson(closed, k)],
           "mean_parent_seconds": round(mean_cost, 2),
           "projected_cpu_seconds": round(projected, 1),
           "projection_is_lower_bound": closed < k,
           "covers_all_timeouts": k == pilot["timeouts"]}
    if "BUG" in states:
        v = "BUG"
    elif "FOUND" in states:
        v = "FOUND"
    elif k == 0:
        v = "NO_PARENTS"
    elif "ERROR" in states or "EMPTY" in states:
        v = "ERROR"
    elif "UNFINISHED" in states:
        v = "INCOMPLETE"
    elif closed == k:
        v = "FEASIBLE" if projected <= feasible else "SLOW"
    elif 2 * closed >= k:
        v = "DEEPER2"
    else:
        v = "HARD2"
    out["verdict"] = v
    return out
