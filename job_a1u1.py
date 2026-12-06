# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Certify the one missing s* layer answer: no layer A1 -> U1 with <= 8 gates
(job sstar-a1u1-v1, plan PLAN-SSTAR-A1U1-2026-12-06.md).

Job sstar-cert-v1 checked 80 of the 81 UNSAT answers behind "mu* = 7" for
layered s* circuits with LRAT proofs and cake_lpr. The one it could not
certify, A1 -> U1 at s = 8, is the one the bound needs: without it the
certified minimum mean drops to 5/2 (cycle A1 -> U1 -> A1 with 0 + 5).

This job attacks that single instance (the same stagecore CNF as sstar-cert-v1)
in two ways at once on several workers:
  * the whole instance with a long time limit, and
  * cube-and-conquer: the k most frequent variables of the CNF give 2^k cubes
    (every sign pattern, so they cover every assignment); a cube that times out
    is split again on the next most frequent variables, up to --max-depth.
Each cube's CNF is the instance plus the cube's unit clauses, solved by CaDiCaL
with a binary LRAT proof that cake_lpr must verify ("s VERIFIED UNSAT").
If every leaf cube is verified and the leaves cover all assignments of their
variables (checked by brute force, covers()), the instance is UNSAT.

Controls first: tool controls (job_cert.controls), A1 -> U1 at s = 9 must be
SAT with a decoded layer that is correct on every row, and cube-and-conquer on
U0 -> A1 at s = 4 (certified whole by sstar-cert-v1) must certify every cube.

Imports job_sstarcert.py (published) and the files fetch_pinned.py downloads
(stagecore.py, enc2.py, job_cert.py, brute.py at a pinned commit).
"""
import argparse
import itertools
import json
import os
import sys
import threading
import time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

RETRY = ("timeout", "proof_too_big", "unsat_check_timeout")


def split_vars(clauses, k, exclude=()):
    """The k variables that occur most often in clauses (ties: smaller index),
    leaving out the variables of `exclude` (literals or variables)."""
    cnt = Counter(abs(l) for c in clauses for l in c)
    ex = set(abs(v) for v in exclude)
    order = sorted((v for v in cnt if v not in ex), key=lambda v: (-cnt[v], v))
    return order[:k]


def cubes(base, variables):
    """All 2^k extensions of the cube `base` (a list of literals) by `variables`."""
    out = []
    for signs in itertools.product((1, -1), repeat=len(variables)):
        out.append(list(base) + [s * v for s, v in zip(signs, variables)])
    return out


def covers(cube_list):
    """True iff every assignment of the variables used by the cubes satisfies
    exactly one cube (so the cubes partition the assignments)."""
    vs = sorted({abs(l) for c in cube_list for l in c})
    if len(vs) > 20:
        raise ValueError("too many cube variables to check by brute force")
    for bits in itertools.product((False, True), repeat=len(vs)):
        val = dict(zip(vs, bits))
        hits = sum(1 for c in cube_list if all(val[abs(l)] == (l > 0) for l in c))
        if hits != 1:
            return False
    return True


def cube_tag(cube):
    if not cube:
        return "whole"
    return "_".join(("p%d" if l > 0 else "n%d") % abs(l) for l in cube)


def limit_for(base, remaining):
    """Per-call limit: the base, cut to what is left of the budget minus 300 s
    (at least 60 s); None when less than 300 s is left."""
    if remaining < 300:
        return None
    return int(min(base, max(60, remaining - 300)))


class Partition:
    """The leaves of the cube tree with their status."""

    def __init__(self, first):
        self.leaves = {tuple(c): "open" for c in first}

    def mark(self, cube, status):
        self.leaves[tuple(cube)] = status

    def split(self, cube, children):
        del self.leaves[tuple(cube)]
        for c in children:
            self.leaves[tuple(c)] = "open"

    def all_certified(self):
        return bool(self.leaves) and all(v == "unsat_certified" for v in self.leaves.values())

    def cover_ok(self):
        return covers([list(c) for c in self.leaves])

    def counts(self):
        return dict(Counter(self.leaves.values()))


def verdict(controls_ok, sat_found, whole_status, part_ok):
    if not controls_ok:
        return "CONTROL_FAILED"
    if sat_found:
        return "SAT_FOUND"
    if whole_status == "unsat_certified" or part_ok:
        return "CERTIFIED"
    return "NOT_CERTIFIED"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--tools-dir", default="/data/tools")
    ap.add_argument("--work-dir", default="/tmp/a1u1")
    ap.add_argument("--budget-minutes", type=float, default=960)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--split-more", type=int, default=2)
    ap.add_argument("--max-depth", type=int, default=2)
    ap.add_argument("--whole-limit", type=int, default=28800)
    ap.add_argument("--cube-limit", type=int, default=3600)
    args = ap.parse_args(argv)

    import job_sstarcert as jss   # needs the pinned files next to it
    jc, sc = jss.jc, jss.sc

    t_start = time.time()
    deadline = t_start + 60 * args.budget_minutes
    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(args.work_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-a1u1.json")
    res = {"job": "sstar-a1u1-v1", "args": vars(args), "cadical_tag": jc.CADICAL_TAG,
           "cake_commit": jc.CAKE_COMMIT, "tools": {}, "records": []}
    lock = threading.Lock()

    def save():
        with lock:
            with open(path, "w") as fh:
                json.dump(res, fh, indent=1)

    tools_dir = args.tools_dir if jc.writable(args.tools_dir) else "/tmp/tools"
    res["tools_dir"] = tools_dir
    cad, cake = jc.build_tools(tools_dir, res["tools"])
    save()
    if not cad or not cake:
        res["summary"] = {"verdict": "TOOLS_FAILED"}
        save()
        print("VERDICT TOOLS_FAILED", flush=True)
        return 0
    extra = jc.probe_extra(cad, args.work_dir)
    res["solver_extra_flags"] = extra
    res["controls"] = jc.controls(cad, cake, extra, args.work_dir)
    binary = res["controls"].get("binary") is not False
    tools_ok = bool(res["controls"].get("php_verified")) and \
        res["controls"].get("empty_proof_rejected") is True
    save()
    check_sem = threading.Semaphore(1)   # one cake_lpr at a time (memory)

    def solve(tag, inst, cube, limit, expect):
        n, m, rows, nvars, clauses, dec = inst
        cl = clauses + [[l] for l in cube]
        cnf = os.path.join(args.work_dir, tag + ".cnf")
        with open(cnf, "w") as fh:
            fh.write(jc.dimacs(nvars, cl))
        rec = {"tag": tag, "cube": list(cube), "expect": expect, "limit": limit,
               "vars": nvars, "clauses": len(cl), "cnf_sha256": jc.sha256_file(cnf)}
        proof = os.path.join(args.work_dir, tag + ".lrat")
        log = os.path.join(args.work_dir, tag + ".log")
        r = jc.run_solver(cad, extra, cnf, proof, limit, log, binary)
        rec.update({k: v for k, v in r.items() if k != "model"})
        if r["solver_status"] == "sat":
            circ = dec(r["model"])
            ok = sc.check_relation(n, m, rows, circ)
            rec["circuit"] = circ
            rec["status"] = "sat_verified" if ok else "sat_BAD"
        elif r["solver_status"] == "unsat":
            rec["proof_sha256"] = jc.sha256_file(proof)
            with check_sem:
                c = jc.run_checker(cake, cnf, proof, max(600, 3 * int(r["solve_seconds"])))
            rec.update(c)
            rec["status"] = {"verified": "unsat_certified", "rejected": "unsat_check_rejected",
                             "timeout": "unsat_check_timeout"}[c["check"]]
        else:
            rec["status"] = r["solver_status"]
        for p in (proof, cnf, log):
            if os.path.exists(p):
                os.remove(p)
        return rec

    def solve_safe(tag, inst, cube, limit, expect):
        try:
            return solve(tag, inst, cube, limit, expect)
        except Exception as exc:          # report, never hide
            return {"tag": tag, "cube": list(cube), "expect": expect, "status": "error",
                    "error": repr(exc)[-1500:]}

    def emit(rec, where):
        with lock:
            res[where].append(rec)
        print(json.dumps({k: v for k, v in rec.items() if k not in ("circuit", "log_tail")}),
              flush=True)
        save()

    items = jss.items()
    main_it = [it for it in items if it["from"] == "A1" and it["to"] == "U1"][0]
    assert main_it["s"] == 8, main_it
    ctrl_it = [it for it in items if it["from"] == "U0" and it["to"] == "A1"][0]
    assert ctrl_it["s"] == 4, ctrl_it

    # Control 1: A1 -> U1 at s = 9 (search 4's exact minimum) must be SAT.
    res["sat_control"] = []
    sat_it = dict(main_it, s=9)
    rec = solve_safe("ctrl_sat_A1_U1_9", jss.build_cnf(sat_it, "stagecore"), [],
                     limit_for(1800, deadline - time.time()) or 60, "sat")
    emit(rec, "sat_control")
    sat_ok = rec.get("status") == "sat_verified"

    # Control 2: cube-and-conquer on U0 -> A1 at s = 4 (3 split variables, 8 cubes).
    res["cube_control"] = []
    cinst = jss.build_cnf(ctrl_it, "stagecore")
    cvars = split_vars(cinst[4], 3)
    cpart = Partition(cubes([], cvars))
    for c in cubes([], cvars):
        lim = limit_for(600, deadline - time.time())
        if lim is None:
            cpart.mark(c, "skipped_budget")
            continue
        rec = solve_safe("ctrl_cube_U0_A1_4_" + cube_tag(c), cinst, c, lim, "unsat")
        emit(rec, "cube_control")
        cpart.mark(c, rec.get("status"))
    cube_ok = cpart.all_certified() and cpart.cover_ok()
    controls_ok = tools_ok and sat_ok and cube_ok
    res["controls_summary"] = {"tools_ok": tools_ok, "sat_control_ok": sat_ok,
                               "cube_control_ok": cube_ok, "cube_control_vars": cvars,
                               "cube_control_counts": cpart.counts()}
    save()

    # Main: A1 -> U1 at s = 8, whole instance + cubes, on a pool of workers.
    inst = jss.build_cnf(main_it, "stagecore")
    clauses = inst[4]
    base_cnf = os.path.join(args.work_dir, "A1_U1_8_stagecore.cnf")
    with open(base_cnf, "w") as fh:
        fh.write(jc.dimacs(inst[3], clauses))
    res["main"] = {"from": "A1", "to": "U1", "s": 8, "vars": inst[3], "clauses": len(clauses),
                   "rows": len(inst[2]), "cnf_sha256": jc.sha256_file(base_cnf)}
    if os.path.getsize(base_cnf) < 1500000:
        with open(base_cnf) as src, open(os.path.join(args.out_dir, "A1_U1_8_stagecore.cnf"), "w") as dst:
            dst.write(src.read())
    os.remove(base_cnf)
    vars1 = split_vars(clauses, args.k)
    res["main"]["split_vars_level1"] = vars1
    part = Partition(cubes([], vars1))
    save()

    pool = ThreadPoolExecutor(max_workers=max(1, args.workers))
    futs = {}

    def submit(kind, cube, depth, base):
        lim = limit_for(base, deadline - time.time())
        if lim is None:
            return False
        tag = "main_" + cube_tag(cube)
        f = pool.submit(solve_safe, tag, inst, list(cube), lim, "unsat")
        futs[f] = (kind, tuple(cube), depth)
        return True

    whole_status = None
    sat_found = []
    if controls_ok:
        submit("whole", [], 0, args.whole_limit)
        for c in cubes([], vars1):
            if not submit("cube", c, 1, args.cube_limit):
                part.mark(c, "skipped_budget")
    while futs:
        finished, _pending = wait(list(futs), return_when=FIRST_COMPLETED)
        for f in finished:
            kind, cube, depth = futs.pop(f)
            rec = f.result()
            rec["kind"] = kind
            rec["depth"] = depth
            emit(rec, "records")
            st = rec.get("status")
            if st in ("sat_verified", "sat_BAD"):
                sat_found.append(rec["tag"])
            if kind == "whole":
                whole_status = st
                continue
            if st in RETRY and depth < args.max_depth:
                more = split_vars(clauses, args.split_more, exclude=cube)
                children = cubes(list(cube), more)
                part.split(list(cube), children)
                for c in children:
                    if not submit("cube", c, depth + 1, args.cube_limit):
                        part.mark(c, "skipped_budget")
            else:
                part.mark(cube, st)
        if whole_status == "unsat_certified" or part.all_certified() or sat_found:
            break

    cover = part.cover_ok()
    part_ok = part.all_certified() and cover
    v = verdict(controls_ok, sat_found, whole_status, part_ok)
    res["summary"] = {"controls_ok": controls_ok, "whole_status": whole_status,
                      "leaves": len(part.leaves), "leaf_counts": part.counts(),
                      "cover_ok": cover, "cubes_certified_all": part_ok,
                      "sat_found": sat_found, "verdict": v,
                      "still_running_at_stop": len(futs)}
    res["minutes"] = round((time.time() - t_start) / 60, 1)
    save()
    print("SUMMARY " + json.dumps(res["summary"]), flush=True)
    print("VERDICT " + v, flush=True)
    sys.stdout.flush()
    os._exit(0)   # do not wait for solver calls still running after a decision


if __name__ == "__main__":
    main()
