# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Cube-and-conquer pilot helpers (standard library only).

Job cncpilot-v1 asks how much work it would take to close, by cube and
conquer, one open cube of each of the two families that a 14-gate SUM_6
circuit must belong to (Case A: U2*, Case B: CaseBX). This module holds the
pure parts: DIMACS text, reading march_cu's cube file and its stdout, a
simple fallback splitter, the seeded sample, the Wilson interval and the
frozen verdict rules of PLAN-CNCPILOT-2026-12-15.md.
"""
import math
import random

# CPU seconds per target cube that MV2's machines could spend on each of the
# 37 open cubes (13 of U2*, 24 of Case B) in about two weeks of ~16 cores.
FEASIBLE_SECONDS = 500000.0
ANSWERED = ("unsat_in_family", "sat_verified", "sat_verified_other_cube")
FOUND = ("sat_verified", "sat_verified_other_cube")
BAD = ("sat_BAD", "conflict")


def max_var(clauses):
    m = 0
    for c in clauses:
        for x in c:
            a = abs(int(x))
            if a > m:
                m = a
    return m


def dimacs_text(nv, clauses):
    """DIMACS CNF text; the header's variable count is at least max_var."""
    nv = max(int(nv), max_var(clauses))
    out = ["p cnf %d %d" % (nv, len(clauses))]
    for c in clauses:
        out.append(" ".join(str(int(x)) for x in c) + " 0")
    return "\n".join(out) + "\n"


def parse_cubes(text):
    """Cubes from an .icnf text: every line 'a l1 l2 ... 0'. 'a 0' is the
    empty cube (march_cu writes it when the root is refuted)."""
    cubes = []
    for line in text.splitlines():
        parts = line.split()
        if not parts or parts[0] != "a":
            continue
        lits = [int(x) for x in parts[1:]]
        if not lits or lits[-1] != 0 or 0 in lits[:-1]:
            raise ValueError("bad cube line: %r" % line)
        cubes.append(lits[:-1])
    return cubes


def cubes_text(cubes):
    return "".join("a " + "".join("%d " % x for x in c) + "0\n" for c in cubes)


def parse_march_stdout(text):
    """The 's ...' answer of march_cu (SAT, UNSAT, UNKNOWN or None) and the
    literals of its 'v ...' lines (a model, when it found one)."""
    status = None
    model = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("s "):
            word = s[2:].strip()
            if word == "SATISFIABLE":
                status = "SAT"
            elif word == "UNSATISFIABLE":
                status = "UNSAT"
            elif word == "UNKNOWN":
                status = "UNKNOWN"
        elif s.startswith("v "):
            for x in s[2:].split():
                v = int(x)
                if v != 0:
                    model.append(v)
    return {"status": status, "model": model}


def simple_cubes(clauses, depth):
    """Fallback splitter, used only if march_cu cannot be built: the `depth`
    most frequent variables not fixed by a unit clause (ties: lower index),
    all 2**depth sign patterns. The cubes partition the assignments."""
    fixed = set(abs(int(c[0])) for c in clauses if len(c) == 1)
    count = {}
    for c in clauses:
        for x in c:
            v = abs(int(x))
            if v not in fixed:
                count[v] = count.get(v, 0) + 1
    order = sorted(count, key=lambda v: (-count[v], v))[:depth]
    cubes = []
    for bits in range(2 ** len(order)):
        cubes.append([v if (bits >> i) & 1 else -v for i, v in enumerate(order)])
    return cubes


def sample_indices(n, k, seed):
    """A seeded uniform sample of min(k, n) indices out of range(n), sorted."""
    return sorted(random.Random(seed).sample(range(n), min(k, n)))


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes out of n."""
    if n == 0:
        return (0.0, 1.0)
    p = float(k) / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def cube_time(r, limit):
    """Seconds a sampled cube cost, capped at the limit; unanswered = limit."""
    if r.get("status") in ANSWERED:
        t = r.get("solve_seconds")
        if t is None:
            t = r.get("seconds", limit)
        return min(float(t), float(limit))
    return float(limit)


def summarize(results, n_cubes, limit, feasible=FEASIBLE_SECONDS):
    """Frozen per-target summary and verdict (PLAN-CNCPILOT-2026-12-15.md)."""
    k = len(results)
    sts = [r.get("status") for r in results]
    answered = [s for s in sts if s in ANSWERED]
    found = [s for s in sts if s in FOUND]
    unsat = [s for s in sts if s == "unsat_in_family"]
    errors = [s for s in sts if s not in ANSWERED and s != "timeout" and s not in BAD]
    times = [cube_time(r, limit) for r in results]
    solved = sorted(cube_time(r, limit) for r in results if r.get("status") in ANSWERED)
    mean = sum(times) / k if k else 0.0
    projected = mean * n_cubes
    lo, hi = wilson(len(answered), k)
    out = {"sampled": k, "answered": len(answered), "unsat": len(unsat),
           "found": len(found), "timeouts": sts.count("timeout"), "errors": len(errors),
           "answered_ci95": [round(lo, 4), round(hi, 4)], "n_cubes": n_cubes,
           "mean_seconds": round(mean, 2),
           "median_solved_seconds": (round(solved[len(solved) // 2], 2) if solved else None),
           "max_solved_seconds": (round(solved[-1], 2) if solved else None),
           "projected_cpu_seconds": round(projected, 1),
           "projection_is_lower_bound": len(answered) < k}
    if any(s in BAD for s in sts):
        v = "BUG"
    elif found:
        v = "FOUND"
    elif k == 0:
        v = "NO_SAMPLE"
    elif errors:
        v = "ERROR"
    elif len(answered) == k:
        v = "FEASIBLE" if projected <= feasible else "SLOW"
    elif 2 * len(answered) >= k:
        v = "DEEPER"
    else:
        v = "HARD"
    out["verdict"] = v
    return out


def control_state(results, want):
    """OK, FAILED or INCONCLUSIVE for a control solved cube by cube."""
    sts = [r.get("status") for r in results]
    if not sts:
        return "INCONCLUSIVE"
    if any(s in BAD for s in sts):
        return "FAILED"
    if want == "sat":
        if any(s in FOUND for s in sts):
            return "OK"
        if all(s == "unsat_in_family" for s in sts):
            return "FAILED"
        return "INCONCLUSIVE"
    if any(s in FOUND for s in sts):
        return "FAILED"
    if all(s == "unsat_in_family" for s in sts):
        return "OK"
    return "INCONCLUSIVE"


def control_verdict(states):
    """CONTROL_OK, CONTROL_FAILED_<labels> or CONTROL_INCONCLUSIVE_<labels>."""
    bad = [lb for lb in sorted(states) if states[lb] == "FAILED"]
    unknown = [lb for lb in sorted(states) if states[lb] == "INCONCLUSIVE"]
    if bad:
        return "CONTROL_FAILED_" + "_".join(bad)
    if unknown:
        return "CONTROL_INCONCLUSIVE_" + "_".join(unknown)
    return "CONTROL_OK"
