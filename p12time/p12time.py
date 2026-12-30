# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Frozen summary and verdict rules of job p12time-v1
(PLAN-P12TIME-2026-12-30.md). Standard library only.

A parent is one of the 13 sub-cubes that cncdeep-v1 left open. Each arm
(BASE = the released encoding; P12 = BASE plus p12clauses.P12Clauses) splits
the parent with march_cu and solves every child with the same cap. A parent's
state comes from cncdeep.parent_state (CLOSED, OPEN, FOUND, BUG, ERROR,
UNFINISHED, EMPTY) and its cost is the children's CPU seconds (a timeout
counts the full cap) plus the march_cu seconds."""
import math

import p12gain as pg

# Recorded states of the same 13 parents (not part of the frozen verdict).
CNCDEEP_V1 = {46: "OPEN", 111: "OPEN", 421: "OPEN", 459: "OPEN", 650: "OPEN", 670: "OPEN",
              730: "OPEN", 824: "OPEN", 68: "OPEN", 210: "OPEN", 281: "OPEN", 289: "OPEN",
              335: "OPEN"}
CNCDEEP_V1_COST_B = {46: 2366.78, 111: 2401.38, 421: 1103.47, 459: 675.84, 650: 2136.76,
                     670: 3455.76, 730: 1486.83, 824: 1142.03}
PCUT_V1 = {46: "CLOSED", 111: "CLOSED", 421: "CLOSED", 459: "CLOSED", 650: "OPEN",
           670: "OPEN", 730: "OPEN", 824: "OPEN", 68: "OPEN", 210: "CLOSED", 281: "OPEN",
           289: "OPEN", 335: "OPEN"}
B_OPEN = (46, 111, 421, 459, 650, 670, 730, 824)
A_OPEN = (68, 210, 281, 289, 335)

ARM_STATUS = {"FOUND": "sat_verified", "CLOSED": "unsat_in_family", "BUG": "sat_BAD",
              "OPEN": "timeout", "UNFINISHED": "not_run"}


def control_parent(results, state):
    """Parent-level record for p12gain.control_state."""
    d = {"status": ARM_STATUS.get(state, "error")}
    found = [r for r in results if r.get("status") in pg.FOUND and "p12_violations" in r]
    if found:
        clean = [r for r in found if not r["p12_violations"]]
        d["p12_violations"] = [] if clean else found[0]["p12_violations"]
    return d


def time_summary(rows, bug_flag=False):
    """rows: [{"cube", "base_state", "base_cost", "p12_state", "p12_cost"}].
    Returns the summary with its frozen verdict."""
    k = len(rows)
    sb = [r["base_state"] for r in rows]
    sp = [r["p12_state"] for r in rows]
    every = sb + sp
    closed_b = sum(1 for s in sb if s == "CLOSED")
    closed_p = sum(1 for s in sp if s == "CLOSED")
    logs = []
    table = []
    for r in rows:
        b = max(float(r["base_cost"]), 0.01)
        p = max(float(r["p12_cost"]), 0.01)
        logs.append(math.log(b / p))
        table.append({"cube": r["cube"], "base": r["base_state"], "p12": r["p12_state"],
                      "base_s": round(float(r["base_cost"]), 2),
                      "p12_s": round(float(r["p12_cost"]), 2), "ratio": round(b / p, 3)})
    gm = math.exp(sum(logs) / k) if k else 1.0
    contradiction = any(b == "CLOSED" and p == "FOUND" for b, p in zip(sb, sp))
    out = {"pairs": k, "closed_base": closed_b, "closed_p12": closed_p,
           "geomean_ratio": round(gm, 3),
           "cost_base": round(sum(float(r["base_cost"]) for r in rows), 2),
           "cost_p12": round(sum(float(r["p12_cost"]) for r in rows), 2),
           "closed_p12_only": sorted(r["cube"] for r in rows
                                     if r["p12_state"] == "CLOSED" and r["base_state"] != "CLOSED"),
           "closed_base_only": sorted(r["cube"] for r in rows
                                      if r["base_state"] == "CLOSED" and r["p12_state"] != "CLOSED"),
           "rows": table}
    if bug_flag or "BUG" in every or contradiction:
        v = "BUG"
    elif "FOUND" in every:
        v = "FOUND"
    elif k == 0:
        v = "NO_PAIRS"
    elif any(s not in ("CLOSED", "OPEN") for s in every):
        v = "INCOMPLETE"
    elif closed_p == k:
        v = "P12_CLOSES_ALL"
    elif closed_p >= closed_b + 4 and gm >= 4.0:
        v = "STRONG"
    elif gm >= 1.5:
        v = "GAIN"
    elif gm > 1.0 / 1.5:
        v = "NO_GAIN"
    else:
        v = "WORSE"
    out["verdict"] = v
    return out


def agreement(rows):
    """Not frozen: how the fresh arms compare with the recorded jobs."""
    base_same = sorted(r["cube"] for r in rows if r["base_state"] == CNCDEEP_V1.get(r["cube"]))
    p12_same = sorted(r["cube"] for r in rows if r["p12_state"] == PCUT_V1.get(r["cube"]))
    return {"base_matches_cncdeep_v1": base_same, "p12_matches_pcut_v1": p12_same,
            "p12_differs_from_pcut_v1": sorted(r["cube"] for r in rows
                                               if r["cube"] in PCUT_V1
                                               and r["p12_state"] != PCUT_V1[r["cube"]])}
