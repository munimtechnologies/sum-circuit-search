# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Job f51-cubes-v1: split F(5,1) at 11 gates into 300 cubes and solve them in parallel.

Why (GRADE-F51-2026-12-03.md, GRADE-SUM6LB-2026-12-03.md): on one CPU, CaDiCaL could
not decide F(5,1) at 11 gates in 8,400 s (no rules) or 10,800 s (rules R1, R2).
size(F(5,1)) >= 12 would give size(SUM_6) >= 14 by Lemma 0' (THEORY-SUM6-ADDENDUM.md).

F(k, c) = c + (number of ones among k bits), written on 3 output bits.

Cubes. In a circuit with n inputs, the first gate (node n) can only read inputs.
F(k, c) is symmetric in its inputs, so relabelling the inputs gives a circuit for
the same relation in which the first gate reads inputs (0, 1). If its function
is "not first and second" (0100), swapping inputs 0 and 1 turns it into
"first and not second" (0010). So every circuit has an equivalent one whose first
gate is (0, 1, f) with f in FIRST_FS (4 functions). A cube fixes that choice and
the full choice (j, k, f) of the second gate (node n + 1): 4 x C(n+1, 2) x 5 cubes
(300 for n = 5). Every model of the CNF picks exactly one (j, k, f) per gate, so
the cubes cover every circuit in this canonical form. No other symmetry breaking
and no other rule is added.

Mode: stagecore.encode_relation(all_used=True), i.e. exactly s gates, all used,
all non-degenerate. For F(5,1) at 11 that is enough: size(F(5,1)) >= 11 already
follows from size(F(4,1)) >= 9 (certified with LRAT by circuit-cert-v1) and
Lemma 0', so a circuit with at most 11 gates would have exactly 11, all used.

Stages: controls (known answers), then F(5,1) at 11. Per-cube time limit; a
cube that times out is reported, never read as UNSAT.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product

SOLVERS = ("cadical195", "cadical153", "glucose4")

XOR = [0, 1, 1, 0]
AND = [0, 0, 0, 1]
OR = [0, 1, 1, 1]
FIRST_FS = ([0, 0, 0, 1], [0, 0, 1, 0], [0, 1, 1, 0], [0, 1, 1, 1])
ALL_FS = ([0, 0, 0, 1], [0, 0, 1, 0], [0, 1, 0, 0], [0, 1, 1, 0], [0, 1, 1, 1])
FPQ = ((0, 1), (1, 0), (1, 1))

# 9-gate circuit for F(4,1), copied from job_f51.py (checked there on all 16 rows).
F41_NINE = {"n": 4, "gates": [
    [0, 1, XOR], [0, 1, OR], [2, 4, XOR], [3, 6, XOR], [3, 4, XOR],
    [6, 8, OR], [4, 9, XOR], [5, 10, XOR], [5, 10, AND],
], "outs": [[7, 1], [11, 0], [12, 0]]}


# ------------------------------------------------------------ relations
def parse_kind(kind):
    """'sum4' -> (4, 0); 'f51' -> (5, 1)."""
    if kind.startswith("sum"):
        return int(kind[3:]), 0
    if kind.startswith("f") and len(kind) == 3:
        return int(kind[1]), int(kind[2])
    raise ValueError(kind)


def offset_relation(k, c, m=3):
    """(n, m, rows) in stagecore's format for F(k, c)."""
    outs = list(product((0, 1), repeat=m))
    rows = []
    for r in range(1 << k):
        v = bin(r).count("1") + c
        rows.append((r, frozenset(Y for Y in outs if sum(Y[i] << i for i in range(m)) == v)))
    return k, m, rows


def relation(kind):
    k, c = parse_kind(kind)
    return offset_relation(k, c, 3)


# ------------------------------------------- independent evaluator (not stagecore)
def evaluate(circ, bits):
    vals = list(bits)
    for j, k, f in circ["gates"]:
        vals.append(f[2 * vals[j] + vals[k]])
    out = []
    for src, pol in circ["outs"]:
        x = 0 if src < 0 else vals[src]
        out.append(x ^ pol)
    return out


def computes_offset(circ, k, c):
    if circ["n"] != k:
        return False
    for r in range(1 << k):
        bits = [(r >> i) & 1 for i in range(k)]
        y = evaluate(circ, bits)
        if sum(b << i for i, b in enumerate(y)) != bin(r).count("1") + c:
            return False
    return True


# ----------------------------------------------------------------- cubes
def cubes(n):
    """List of ((0, 1, f0), (j1, k1, f1)) for gates n and n + 1."""
    out = []
    for f0 in FIRST_FS:
        for k1 in range(n + 1):
            for j1 in range(k1):
                for f1 in ALL_FS:
                    out.append(((0, 1, tuple(f0)), (j1, k1, tuple(f1))))
    return out


def gate_lits(e, g, j, k, f):
    lits = [e.first[g, j], e.second[g, k]]
    for pq in FPQ:
        v = e.f[g, pq]
        lits.append(v if f[2 * pq[0] + pq[1]] else -v)
    return lits


def cube_lits(e, cube):
    (j0, k0, f0), (j1, k1, f1) = cube
    return gate_lits(e, e.n, j0, k0, f0) + gate_lits(e, e.n + 1, j1, k1, f1)


def relabel_inputs(circ, perm):
    """Input i becomes input perm[i]; keeps j < k by swapping a gate's inputs
    (and transposing its table) when needed."""
    n = circ["n"]

    def mp(x):
        return perm[x] if 0 <= x < n else x
    gates = []
    for j, k, f in circ["gates"]:
        a, b = mp(j), mp(k)
        f = list(f)
        if a > b:
            a, b, f = b, a, [f[0], f[2], f[1], f[3]]
        gates.append([a, b, f])
    outs = [[mp(src), pol] for src, pol in circ["outs"]]
    return {"n": n, "gates": gates, "outs": outs}


def canonical(circ):
    """Relabel inputs so the first gate is (0, 1, f) with f in FIRST_FS."""
    n = circ["n"]
    j, k, _f = circ["gates"][0]
    perm = [None] * n
    perm[j], perm[k] = 0, 1
    rest = [i for i in range(n) if i not in (j, k)]
    for idx, i in enumerate(rest):
        perm[i] = 2 + idx
    c = relabel_inputs(circ, perm)
    if list(c["gates"][0][2]) == [0, 1, 0, 0]:
        sw = list(range(n))
        sw[0], sw[1] = 1, 0
        c = relabel_inputs(c, sw)
    return c


def cube_of(circ):
    g0, g1 = circ["gates"][0], circ["gates"][1]
    return ((g0[0], g0[1], tuple(g0[2])), (g1[0], g1[1], tuple(g1[2])))


# ----------------------------------------------------------------- solving
def solve_cube(kind, s, idx):
    import stagecore as sc
    from pysat.solvers import Solver
    n, m, rows = relation(kind)
    k, c = parse_kind(kind)
    e = sc.encode_relation(n, m, rows, s, all_used=True)
    cube = cubes(n)[idx]
    clauses = e.clauses + [[l] for l in cube_lits(e, cube)]
    last = None
    for name in SOLVERS:
        try:
            solver = Solver(name=name, bootstrap_with=clauses)
        except Exception as exc:      # solver not built into this PySAT
            last = exc
            continue
        with solver:
            t0 = time.time()
            sat = bool(solver.solve())
            out = {"kind": kind, "s": s, "cube": idx, "sat": sat, "solver": name,
                   "solve_seconds": round(time.time() - t0, 2),
                   "vars": e.nvars, "clauses": len(clauses)}
            if sat:
                circ = sc.decode(e, solver.get_model())
                out["circuit"] = circ
                out["verified"] = bool(sc.check_relation(n, m, rows, circ)
                                       and computes_offset(circ, k, c)
                                       and cube_of(circ) == cube)
            return out
    raise RuntimeError("no PySAT solver available: %r" % (last,))


def run_cube(kind, s, idx, limit):
    t0 = time.time()
    base = {"kind": kind, "s": s, "cube": idx, "limit": limit}
    try:
        p = subprocess.run([sys.executable, os.path.abspath(__file__), "--cube", kind, str(s), str(idx)],
                           capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        base.update(status="timeout", seconds=round(time.time() - t0, 1))
        return base
    base["seconds"] = round(time.time() - t0, 1)
    lines = [l for l in p.stdout.splitlines() if l.startswith("{")]
    if p.returncode != 0 or not lines:
        base.update(status="error", stderr=p.stderr[-1500:])
        return base
    base.update(json.loads(lines[-1]))
    if base["sat"]:
        base["status"] = "sat_verified" if base.get("verified") else "sat_BAD"
    else:
        base["status"] = "unsat"
    return base


def tally(recs):
    t = {}
    for r in recs:
        t[r["status"]] = t.get(r["status"], 0) + 1
    return t


def run_family(kind, s, limit, workers, stop_on_sat, deadline, sink):
    """Solve every cube of (kind, s); sink(record) is called in the main thread."""
    n = relation(kind)[0]
    total = len(cubes(n))
    stop = threading.Event()

    def task(i):
        left = deadline - time.time()
        if stop.is_set() or left < 30:
            return {"kind": kind, "s": s, "cube": i, "status": "not_run"}
        r = run_cube(kind, s, i, min(limit, int(left)))
        if stop_on_sat and r["status"] == "sat_verified":
            stop.set()
        return r

    recs = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(task, i) for i in range(total)]
        for fut in as_completed(futs):
            r = fut.result()
            recs.append(r)
            sink(r)
    recs.sort(key=lambda r: r["cube"])
    return recs


def family_summary(recs):
    t = tally(recs)
    us = sorted(r["seconds"] for r in recs if r["status"] == "unsat")
    out = {"cubes": len(recs), "tally": t,
           "all_unsat": t.get("unsat", 0) == len(recs),
           "any_sat_verified": t.get("sat_verified", 0) > 0}
    if us:
        out["unsat_seconds"] = {"min": us[0], "median": us[len(us) // 2], "max": us[-1],
                                "total": round(sum(us), 1)}
    return out


def verdict(fams):
    """fams: name -> family_summary. Returns the job verdict string."""
    for f in fams.values():
        if f["tally"].get("sat_BAD") or f["tally"].get("error"):
            return "BUG_OR_ERROR"
    for name in ("sum3@4", "sum4@8"):            # known UNSAT
        if fams[name]["any_sat_verified"]:
            return "CONTROL_CONFLICT"
    for name in ("sum3@5", "sum4@9", "f41@9"):   # known SAT
        if fams[name]["all_unsat"]:
            return "CONTROL_CONFLICT"
    if not (fams["sum3@4"]["all_unsat"] and fams["sum3@5"]["any_sat_verified"]
            and fams["sum4@9"]["any_sat_verified"] and fams["f41@9"]["any_sat_verified"]):
        return "CONTROL_UNDECIDED"
    main = fams["f51@11"]
    if main["any_sat_verified"]:
        return "F51_EQ_11"
    if main["all_unsat"]:
        return "F51_GE_12_SO_SUM6_GE_14"
    return "PARTIAL"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cube", nargs=3, metavar=("KIND", "S", "IDX"))
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--control-limit", type=int, default=300)
    ap.add_argument("--main-limit", type=int, default=300)
    ap.add_argument("--budget-minutes", type=float, default=300)
    args = ap.parse_args(argv)
    if args.cube:
        print(json.dumps(solve_cube(args.cube[0], int(args.cube[1]), int(args.cube[2]))))
        return 0
    t_start = time.time()
    deadline = t_start + 60 * args.budget_minutes
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-f51cubes.json")
    res = {"job": "f51-cubes-v1", "workers": args.workers, "control_limit": args.control_limit,
           "main_limit": args.main_limit, "budget_minutes": args.budget_minutes,
           "f41_nine_ok": computes_offset(F41_NINE, 4, 1),
           "cube_counts": {str(n): len(cubes(n)) for n in (3, 4, 5)},
           "families": {}, "records": {}, "circuits": {}}

    def save():
        with open(path, "w") as fh:
            json.dump(res, fh, indent=1)

    plan = [("sum3@4", "sum3", 4, False, args.control_limit),
            ("sum3@5", "sum3", 5, True, args.control_limit),
            ("sum4@9", "sum4", 9, True, args.control_limit),
            ("f41@9", "f41", 9, True, args.control_limit),
            ("sum4@8", "sum4", 8, False, args.control_limit),
            ("f51@11", "f51", 11, False, args.main_limit)]
    for name, kind, s, stop_on_sat, limit in plan:
        res["records"][name] = []
        t0 = time.time()

        def sink(r, name=name):
            if r.get("status") == "sat_verified" and "circuit" in r:
                res["circuits"]["%s/cube%d" % (name, r["cube"])] = r["circuit"]
            res["records"][name].append({k: v for k, v in r.items() if k != "circuit"})
            if r.get("status") not in ("unsat", "not_run"):
                print(json.dumps({k: v for k, v in r.items() if k != "circuit"}), flush=True)
            if len(res["records"][name]) % 10 == 0:
                save()
        recs = run_family(kind, s, limit, args.workers, stop_on_sat, deadline, sink)
        res["records"][name] = [{k: v for k, v in r.items() if k != "circuit"} for r in recs]
        fs = family_summary(recs)
        fs["wall_seconds"] = round(time.time() - t0, 1)
        res["families"][name] = fs
        print("FAMILY %s %s" % (name, json.dumps(fs)), flush=True)
        save()
    res["verdict"] = verdict(res["families"])
    res["minutes"] = round((time.time() - t_start) / 60, 1)
    save()
    print("VERDICT %s" % res["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
