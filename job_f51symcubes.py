# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Job f51-symcubes-v1: F(5,1) at 11 gates, split into 103 symmetry-reduced cubes.

Same question as f51-cubes-v1 (PLAN-F51-CUBES-2026-12-03.md): is there an 11-gate
circuit for F(5,1) = 1 + (number of ones among 5 bits), on 3 output bits? None would
give size(SUM_6) >= 14 by Lemma 0' (THEORY-SUM6-ADDENDUM.md).

f51-cubes-v1 fixes gate n to (0, 1, f0), f0 in FIRST_FS, and the full choice of gate
n + 1: 300 cubes for n = 5. Once gate n is (0, 1, f0), relabelling inputs 2..n-1
among themselves leaves gate n unchanged, and so does swapping inputs 0 and 1 when f0
is symmetric (AND, XOR, OR). F(k, c) is symmetric in its inputs, so two choices of
gate n + 1 that such a relabelling maps onto each other give equisatisfiable cubes.
This job keeps one cube per orbit: the one whose gate n + 1, written (j, k, f) with
j < k, is the smallest under these relabellings. That leaves 103 cubes for n = 4
and n = 5 (87 for n = 3), and every circuit in canonical form lies in exactly one.

Optional deeper split (--split3 i,j,...): cube i is replaced by its 105 sub-cubes
(n = 5) that also fix gate n + 2 completely (C(n+2, 2) input pairs x 5 functions;
no symmetry reduction at that depth). Optional sharding (--shard a/K): only the main
work items at positions = a mod K are run, so several machines can share one run.

Encoder: stagecore.encode_relation(all_used=True) (pinned commit 313ccf4), exactly
s gates, all used; the same as f51-cubes-v1. Helpers come unchanged from
job_f51cubes.py. A timed-out cube is reported as a timeout, never as UNSAT.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import permutations

import job_f51cubes as base

ALL_FS = base.ALL_FS
FIRST_FS = base.FIRST_FS
JOB = "f51-symcubes-v1"


# ------------------------------------------------------------- symmetry
def is_symmetric(f):
    return f[1] == f[2]


def group(n, f0):
    """Input relabellings (perm[i] = new label of input i) that keep gate n equal
    to (0, 1, f0): any permutation of inputs 2..n-1, times the swap of inputs 0
    and 1 when f0 is symmetric."""
    heads = [[0, 1]]
    if is_symmetric(f0):
        heads.append([1, 0])
    out = []
    for h in heads:
        for p in permutations(range(2, n)):
            out.append(h + list(p))
    return out


def image_gate(gate, perm, n):
    """Gate (j, k, f) after relabelling the inputs by perm; kept as j < k by
    swapping the two inputs and transposing the table, as relabel_inputs does."""
    j, k, f = gate
    a = perm[j] if j < n else j
    b = perm[k] if k < n else k
    f = tuple(f)
    if a > b:
        a, b, f = b, a, (f[0], f[2], f[1], f[3])
    return (a, b, f)


def canon_gate1(gate1, f0, n):
    return min(image_gate(gate1, p, n) for p in group(n, f0))


def rep_of(cube, n):
    """The symmetry-reduced representative of an f51-cubes-v1 cube."""
    g0, g1 = cube[0], cube[1]
    return (tuple((g0[0], g0[1], tuple(g0[2]))), canon_gate1(g1, g0[2], n))


def sym_cubes(n):
    """Cubes of f51-cubes-v1 (same order) whose gate n + 1 is the smallest of its orbit."""
    out = []
    for c in base.cubes(n):
        g0, g1 = c
        if canon_gate1(g1, g0[2], n) == tuple(g1):
            out.append(c)
    return out


def canonical2(circ):
    """Relabel inputs so gate n is (0, 1, f0), f0 in FIRST_FS, and gate n + 1 is
    the smallest of its orbit. Needs at least two gates."""
    c = base.canonical(circ)
    n = c["n"]
    f0 = tuple(c["gates"][0][2])
    g1 = c["gates"][1]
    best = min(group(n, f0), key=lambda p: image_gate(g1, p, n))
    return base.relabel_inputs(c, best)


def prefix(circ, d):
    return tuple((g[0], g[1], tuple(g[2])) for g in circ["gates"][:d])


def sub_cubes(n, cube):
    """cube + every full choice (j2, k2, f2) of gate n + 2."""
    out = []
    for k2 in range(n + 2):
        for j2 in range(k2):
            for f2 in ALL_FS:
                out.append(tuple(cube) + ((j2, k2, tuple(f2)),))
    return out


def cube_lits(e, cube):
    lits = []
    for i, (j, k, f) in enumerate(cube):
        lits += base.gate_lits(e, e.n + i, j, k, f)
    return lits


# ------------------------------------------------------------ work items
def work_items(n, split3=()):
    """[(cube id, cube)]: id 'i' for sym cube i, 'i.j' for sub-cube j of cube i."""
    split3 = set(split3)
    items = []
    for i, c in enumerate(sym_cubes(n)):
        if i in split3:
            for jdx, sc_ in enumerate(sub_cubes(n, c)):
                items.append(("%d.%d" % (i, jdx), sc_))
        else:
            items.append((str(i), tuple(c)))
    return items


def cube_by_id(n, cid):
    parts = str(cid).split(".")
    c = tuple(sym_cubes(n)[int(parts[0])])
    if len(parts) == 2:
        c = sub_cubes(n, c)[int(parts[1])]
    elif len(parts) != 1:
        raise ValueError(cid)
    return c


def parse_shard(text):
    a, k = text.split("/")
    a, k = int(a), int(k)
    if not (k >= 1 and 0 <= a < k):
        raise ValueError(text)
    return a, k


def shard(items, a, k):
    return [it for pos, it in enumerate(items) if pos % k == a]


# --------------------------------------------------------------- solving
def solve_cube(kind, s, cid):
    import stagecore as sc
    from pysat.solvers import Solver
    n, m, rows = base.relation(kind)
    k, c = base.parse_kind(kind)
    e = sc.encode_relation(n, m, rows, s, all_used=True)
    cube = cube_by_id(n, cid)
    clauses = e.clauses + [[l] for l in cube_lits(e, cube)]
    last = None
    for name in base.SOLVERS:
        try:
            solver = Solver(name=name, bootstrap_with=clauses)
        except Exception as exc:      # solver not built into this PySAT
            last = exc
            continue
        with solver:
            t0 = time.time()
            sat = bool(solver.solve())
            out = {"kind": kind, "s": s, "cube": str(cid), "sat": sat, "solver": name,
                   "solve_seconds": round(time.time() - t0, 2),
                   "vars": e.nvars, "clauses": len(clauses)}
            if sat:
                circ = sc.decode(e, solver.get_model())
                out["circuit"] = circ
                out["verified"] = bool(sc.check_relation(n, m, rows, circ)
                                       and base.computes_offset(circ, k, c)
                                       and prefix(circ, len(cube)) == tuple(cube))
            return out
    raise RuntimeError("no PySAT solver available: %r" % (last,))


def run_cube(kind, s, cid, limit):
    t0 = time.time()
    rec = {"kind": kind, "s": s, "cube": str(cid), "limit": limit}
    try:
        p = subprocess.run([sys.executable, os.path.abspath(__file__), "--cube", kind, str(s), str(cid)],
                           capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        rec.update(status="timeout", seconds=round(time.time() - t0, 1))
        return rec
    rec["seconds"] = round(time.time() - t0, 1)
    lines = [l for l in p.stdout.splitlines() if l.startswith("{")]
    if p.returncode != 0 or not lines:
        rec.update(status="error", stderr=p.stderr[-1500:])
        return rec
    rec.update(json.loads(lines[-1]))
    if rec["sat"]:
        rec["status"] = "sat_verified" if rec.get("verified") else "sat_BAD"
    else:
        rec["status"] = "unsat"
    return rec


def run_family(kind, s, items, limit, workers, stop_on_sat, deadline, sink):
    stop = threading.Event()

    def task(cid):
        left = deadline - time.time()
        if stop.is_set() or left < 30:
            return {"kind": kind, "s": s, "cube": cid, "status": "not_run"}
        r = run_cube(kind, s, cid, min(limit, int(left)))
        if stop_on_sat and r["status"] == "sat_verified":
            stop.set()
        return r

    recs = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(task, cid) for cid, _c in items]
        for fut in as_completed(futs):
            r = fut.result()
            recs.append(r)
            sink(r)
    order = {cid: i for i, (cid, _c) in enumerate(items)}
    recs.sort(key=lambda r: order[r["cube"]])
    return recs


def family_summary(recs):
    out = base.family_summary(recs)
    out["timeouts"] = [r["cube"] for r in recs if r["status"] == "timeout"]
    out["not_run"] = [r["cube"] for r in recs if r["status"] == "not_run"]
    return out


def verdict(fams, complete):
    """As f51-cubes-v1; a shard whose main cubes are all UNSAT only says
    SHARD_ALL_UNSAT (the other shards must be read too)."""
    v = base.verdict(fams)
    if v == "F51_GE_12_SO_SUM6_GE_14" and not complete:
        return "SHARD_ALL_UNSAT"
    return v


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cube", nargs=3, metavar=("KIND", "S", "ID"))
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--control-limit", type=int, default=600)
    ap.add_argument("--main-limit", type=int, default=1800)
    ap.add_argument("--budget-minutes", type=float, default=1440)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--split3", default="", help="comma-separated sym cube indices to split on gate n+2")
    args = ap.parse_args(argv)
    if args.cube:
        print(json.dumps(solve_cube(args.cube[0], int(args.cube[1]), args.cube[2])))
        return 0
    a, k = parse_shard(args.shard)
    split3 = [int(x) for x in args.split3.split(",") if x.strip()]
    t_start = time.time()
    deadline = t_start + 60 * args.budget_minutes
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-f51symcubes.json")
    res = {"job": JOB, "workers": args.workers, "control_limit": args.control_limit,
           "main_limit": args.main_limit, "budget_minutes": args.budget_minutes,
           "shard": [a, k], "split3": split3,
           "f41_nine_ok": base.computes_offset(base.F41_NINE, 4, 1),
           "sym_cube_counts": {str(n): len(sym_cubes(n)) for n in (3, 4, 5)},
           "families": {}, "records": {}, "circuits": {}}

    def save():
        with open(path, "w") as fh:
            json.dump(res, fh, indent=1)

    main_items = shard(work_items(5, split3), a, k)
    res["main_items"] = len(main_items)
    plan = [("sum3@4", "sum3", 4, False, args.control_limit, work_items(3)),
            ("sum3@5", "sum3", 5, True, args.control_limit, work_items(3)),
            ("sum4@9", "sum4", 9, True, args.control_limit, work_items(4)),
            ("f41@9", "f41", 9, True, args.control_limit, work_items(4)),
            ("sum4@8", "sum4", 8, False, args.control_limit, work_items(4)),
            ("f51@11", "f51", 11, False, args.main_limit, main_items)]
    for name, kind, s, stop_on_sat, limit, items in plan:
        res["records"][name] = []
        t0 = time.time()

        def sink(r, name=name):
            if r.get("status") == "sat_verified" and "circuit" in r:
                res["circuits"]["%s/cube%s" % (name, r["cube"])] = r["circuit"]
            res["records"][name].append({kk: v for kk, v in r.items() if kk != "circuit"})
            if r.get("status") not in ("unsat", "not_run"):
                print(json.dumps({kk: v for kk, v in r.items() if kk != "circuit"}), flush=True)
            if len(res["records"][name]) % 5 == 0:
                save()
        recs = run_family(kind, s, items, limit, args.workers, stop_on_sat, deadline, sink)
        res["records"][name] = [{kk: v for kk, v in r.items() if kk != "circuit"} for r in recs]
        fs = family_summary(recs)
        fs["wall_seconds"] = round(time.time() - t0, 1)
        res["families"][name] = fs
        print("FAMILY %s %s" % (name, json.dumps(fs)), flush=True)
        save()
    res["verdict"] = verdict(res["families"], complete=(k == 1))
    res["minutes"] = round((time.time() - t_start) / 60, 1)
    save()
    print("VERDICT %s" % res["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
