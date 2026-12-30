# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Pure helpers of job p12time-v1 (standard library only): random decoded
members for the self-tests, clause evaluation, and the frozen control rules
of PLAN-P12TIME-2026-12-30.md."""

FOUND = ("sat_verified", "sat_verified_other_cube")
BAD = ("sat_BAD", "conflict")

TABLES = ([0, 1, 1, 0], [0, 1, 1, 0], [0, 1, 1, 0],
          [0, 0, 0, 1], [0, 0, 1, 0], [0, 1, 0, 0], [0, 1, 1, 1])


# -- self-test helpers ---------------------------------------------------------
def random_dec(e, rng, caseb, max_sources):
    """A random decoded C' in the family format (it need not compute anything:
    the self-test only compares clauses with the checker on its lift)."""
    n, k, m = e.n, e.k, e.m
    S = n + k
    srcs = set(rng.sample(range(S), rng.randint(0, max_sources)))
    gates = []
    for i in range(k):
        prs = [tuple(int(z) for z in p) for p in e.pairs[i]]
        inp = [p for p in prs if p[1] < n]
        pr = rng.choice(inp) if (inp and rng.random() < 0.5) else rng.choice(prs)
        f = list(rng.choice(TABLES))
        flip = [1 if (pr[sl] in srcs and rng.random() < 0.6) else 0 for sl in (0, 1)]
        gates.append({"pair": [pr[0], pr[1]], "f": f, "flip": flip})
    outs = []
    for t in range(m):
        node = rng.randrange(n) if rng.random() < 0.1 else rng.randrange(n, S)
        fl = 1 if (node in srcs and rng.random() < 0.4) else 0
        outs.append({"node": node, "neg": rng.randint(0, 1), "flip": fl})
    dec = {"n": n, "gates": gates, "outs": outs}
    if caseb:
        h = rng.randrange(k)
        slot = rng.randint(0, 1)
        gates[h]["flip"][slot] = 0
        dec.update({"h": h, "slot": slot, "c0": rng.randint(0, 1)})
    return dec


def base_values(e, dec, caseb):
    """Values of the base variables the P12 clauses read, from a decoded C'."""
    val = {}
    for i, g in enumerate(dec["gates"]):
        prs = [tuple(int(z) for z in p) for p in e.pairs[i]]
        idx = prs.index(tuple(int(z) for z in g["pair"]))
        for x, v in enumerate(e.sel[i]):
            val[v] = (x == idx)
        for b in (1, 2, 3):
            val[e.fn[i][b]] = bool(g["f"][b])
        for sl in (0, 1):
            val[e.fl[i][sl]] = bool(g["flip"][sl])
    for t, o in enumerate(dec["outs"]):
        for s, v in enumerate(e.outsel[t]):
            val[v] = (s == int(o["node"]))
        val[e.flo[t]] = bool(o["flip"])
    if caseb:
        for i, v in enumerate(e.hs):
            val[v] = (i == int(dec["h"]))
        val[e.slot] = bool(dec["slot"])
    return val


def clause_ok(cl, val):
    for x in cl:
        b = val[abs(x)]
        if (x > 0 and b) or (x < 0 and not b):
            return True
    return False


def check_dec(p, dec, lift, violations):
    """(definition clauses the exact assignment breaks, rules of the forbid
    clauses it breaks, checker violations of the lift)."""
    val = base_values(p.e, dec, p.caseb)
    val.update(p.aux_values(dec))
    bad_defs = [cl for cl in p.defs if not clause_ok(cl, val)]
    fired = sorted(set(rule for rule, cl in p.forbid if not clause_ok(cl, val)))
    viol = violations(lift(dec))
    return bad_defs, fired, viol


# -- controls ------------------------------------------------------------------
def control_state(base, p12, want):
    """OK, FAILED or INCONCLUSIVE for one control parent run in both arms.

    base / p12: {"status": ..., "p12_violations": [...] (only when a model
    was found)}. FAILED means a soundness or machinery failure: a bad model,
    an UNSAT control answered SAT, a SAT control closed by BASE, or a SAT
    control whose BASE model satisfies P1-P5 (by the independent checker)
    while the P12 arm closes it."""
    sb, sp = base.get("status"), p12.get("status")
    if sb in BAD or sp in BAD:
        return "FAILED"
    if sp in FOUND and sb == "unsat_in_family":
        return "FAILED"
    if want == "unsat":
        if sb in FOUND or sp in FOUND:
            return "FAILED"
        if sb == "unsat_in_family" and sp == "unsat_in_family":
            return "OK"
        return "INCONCLUSIVE"
    if sb == "unsat_in_family":
        return "FAILED"
    if sb not in FOUND or "p12_violations" not in base:
        return "INCONCLUSIVE"
    clean = not base["p12_violations"]
    if sp in FOUND:
        return "OK"
    if sp == "unsat_in_family":
        return "FAILED" if clean else "OK"
    return "INCONCLUSIVE"


def control_verdict(states):
    bad = [lb for lb in sorted(states) if states[lb] == "FAILED"]
    unknown = [lb for lb in sorted(states) if states[lb] == "INCONCLUSIVE"]
    if bad:
        return "CONTROL_FAILED_" + "_".join(bad)
    if unknown:
        return "CONTROL_INCONCLUSIVE_" + "_".join(unknown)
    return "CONTROL_OK"
