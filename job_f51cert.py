# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job f51-cert-v1: proof-check the UNSAT answer behind size(SUM_6) >= 14.

Plan and frozen predictions: PLAN-F51-CERT-2026-12-07.md. Job f51-ext-v1 found
Ext(4, 9, 3; 1 -> 2) UNSAT with CaDiCaL 1.9.5 (805 s) and Glucose 4 (1,186 s),
so by Lemma E (THEORY-F51-EXT.md) F(5,1) has no 11-gate circuit and
size(SUM_6) >= 14. Those were solver answers only. This job:

  T  tool controls (job_cert.controls: a pigeonhole proof is verified by
     cake_lpr, an empty proof is rejected);
  P  rebuilds the published CNF with extcore.Ext(4, 9, 3, 1, 2) and checks
     its SHA-256 against f51-ext-v1's (B_SHA) and, if given, the saved file;
  E  four controls of the second encoder enc_ext2.Ext2 (written separately):
     E1 Ext2(2,3,2; 0->1) SAT, E2 Ext2(2,2,2; 0->1) UNSAT, E3 Ext2(4,9,3; 0->1)
     SAT (an 11-gate SUM_5 after lifting), E4 Ext2(4,8,3; 1->2) UNSAT;
  M1 the published CNF, whole, CaDiCaL 2.1.3 with a binary LRAT proof checked
     by cake_lpr; in parallel, cube-and-conquer on it (2^k cubes on the k most
     frequent variables, split again on timeout), each cube with its own
     checked proof, the cubes checked by brute force to cover every case;
  M2 the second encoder's CNF for the same question, whole, LRAT + cake_lpr.
Every SAT answer is decoded and checked by plain evaluation (both encoders'
checkers and the lifted circuit on every row). A timeout is never UNSAT.
Reuses job_cert.py (tools, solver, checker) and job_a1u1.py (cubes).
"""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# SHA-256 of extcore.Ext(4, 9, 3, 1, 2).dimacs(), as recorded by f51-ext-v1.
B_SHA = "3e7abf4936a9c79816e6ca6bd5b426d4d30b2033399503864a87a26d9a08263d"
RETRY = ("timeout", "proof_too_big", "unsat_check_timeout")


def verdict(controls_ok, enc2_ok, sat_found, m1_cert, m2_cert):
    if not controls_ok:
        return "CONTROL_FAILED"
    if sat_found:
        return "SAT_FOUND"
    if m1_cert and m2_cert and enc2_ok:
        return "CERTIFIED_TWO_ENCODERS"
    if m1_cert:
        return "CERTIFIED_PUBLISHED_ENCODER"
    if m2_cert and enc2_ok:
        return "CERTIFIED_SECOND_ENCODER_ONLY"
    return "NOT_CERTIFIED"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--tools-dir", default="/data/tools")
    ap.add_argument("--work-dir", default="/tmp/f51cert")
    ap.add_argument("--b-cnf", default="")
    ap.add_argument("--budget-minutes", type=float, default=960)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--control-limit", type=int, default=3600)
    ap.add_argument("--whole-limit", type=int, default=28800)
    ap.add_argument("--cube-limit", type=int, default=3600)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--split-more", type=int, default=2)
    ap.add_argument("--max-depth", type=int, default=2)
    ap.add_argument("--proof-cap-gb", type=float, default=100)
    ap.add_argument("--cake-heap-mb", type=int, default=6000)
    args = ap.parse_args(argv)

    import job_cert as jc
    import extcore as ec
    import enc_ext2 as e2
    from job_a1u1 import Partition, cube_tag, cubes, limit_for, split_vars

    jc.PROOF_CAP = int(args.proof_cap_gb * 1024 ** 3)
    jc.CAKE_HEAP_MB = args.cake_heap_mb

    t_start = time.time()
    deadline = t_start + 60 * args.budget_minutes
    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(args.work_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-f51cert.json")
    res = {"job": "f51-cert-v1", "args": vars(args), "cadical_tag": jc.CADICAL_TAG,
           "cake_commit": jc.CAKE_COMMIT, "proof_cap": jc.PROOF_CAP,
           "cake_heap_mb": jc.CAKE_HEAP_MB, "tools": {}, "controls_e": [],
           "records": [], "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    lock = threading.Lock()

    def save():
        with lock:
            with open(path, "w") as fh:
                json.dump(res, fh, indent=1)

    # T: tools
    tools_dir = args.tools_dir if jc.writable(args.tools_dir) else "/tmp/tools"
    res["tools_dir"] = tools_dir
    cad, cake = jc.build_tools(tools_dir, res["tools"])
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

    # P: the published CNF
    e_pub = ec.Ext(4, 9, 3, 1, 2)
    text = e_pub.dimacs()
    pin = {"generated_sha256": hashlib.sha256(text.encode()).hexdigest(),
           "vars": e_pub.nv, "clauses": len(e_pub.clauses)}
    pin["generated_ok"] = pin["generated_sha256"] == B_SHA
    if args.b_cnf and os.path.exists(args.b_cnf):
        pin["file_sha256"] = jc.sha256_file(args.b_cnf)
        pin["file_ok"] = pin["file_sha256"] == B_SHA
    res["pin"] = pin
    e_two = e2.Ext2(4, 9, 3, 1, 2)
    res["m2_size"] = [e_two.nv, len(e_two.clauses)]
    m2_text = e_two.dimacs()
    res["m2_cnf_sha256"] = hashlib.sha256(m2_text.encode()).hexdigest()
    if len(m2_text) < 1900000:
        with open(os.path.join(args.out_dir, "f51cert_M2_enc_ext2.cnf"), "w") as fh:
            fh.write(m2_text)
    controls_ok = tools_ok and pin["generated_ok"]
    save()

    check_sem = threading.Semaphore(1)        # one cake_lpr at a time (memory)

    def sat_check(enc, n, c1, c2, max_gates):
        def check(model):
            dec = enc.decode(model)
            up = ec.lift(dec)
            ok = (e2.phases_ok(dec, c1, c2) and ec.phases_ok(dec, c1, c2) and
                  c2 == c1 + 1 and ec.computes_offset(up, n + 1, c1) and
                  len(up["gates"]) <= max_gates)
            return ok, {"cprime": dec, "lifted": up, "lifted_gates": len(up["gates"])}
        return check

    def solve(tag, nvars, clauses, cube, limit, expect, check):
        cl = clauses + [[l] for l in cube]
        cnf = os.path.join(args.work_dir, tag + ".cnf")
        with open(cnf, "w") as fh:
            fh.write(jc.dimacs(nvars, cl))
        rec = {"tag": tag, "cube": list(cube), "expect": expect, "limit": limit,
               "vars": nvars, "clauses": len(cl), "cnf_sha256": jc.sha256_file(cnf)}
        proof = os.path.join(args.work_dir, tag + ".lrat")
        log = os.path.join(args.work_dir, tag + ".log")
        r = jc.run_solver(cad, extra, cnf, proof, limit, log, binary)
        rec.update(dict((k, v) for k, v in r.items() if k != "model"))
        if r["solver_status"] == "sat":
            ok, info = check(r["model"])
            rec["witness"] = info
            rec["status"] = "sat_verified" if ok else "sat_BAD"
        elif r["solver_status"] == "unsat":
            rec["proof_sha256"] = jc.sha256_file(proof)
            with check_sem:
                c = jc.run_checker(cake, cnf, proof, max(1800, 4 * int(r["solve_seconds"])))
            rec.update(c)
            rec["status"] = {"verified": "unsat_certified", "rejected": "unsat_check_rejected",
                             "timeout": "unsat_check_timeout"}[c["check"]]
        else:
            rec["status"] = r["solver_status"]
        for p in (proof, cnf, log):
            if os.path.exists(p):
                os.remove(p)
        return rec

    def solve_safe(*a):
        try:
            return solve(*a)
        except Exception as exc:              # report, never hide
            return {"tag": a[0], "cube": list(a[3]), "expect": a[5], "status": "error",
                    "error": repr(exc)[-1500:]}

    def emit(rec, where):
        with lock:
            res[where].append(rec)
        print(json.dumps(dict((k, v) for k, v in rec.items()
                              if k not in ("witness", "log_tail"))), flush=True)
        save()

    pool = ThreadPoolExecutor(max_workers=max(1, args.workers))

    # E: second-encoder controls, in parallel
    especs = [("E1", (2, 3, 2, 0, 1), "sat", 5), ("E2", (2, 2, 2, 0, 1), "unsat", 0),
              ("E3", (4, 9, 3, 0, 1), "sat", 11), ("E4", (4, 8, 3, 1, 2), "unsat", 0)]
    efuts = {}
    for name, (n, k, m, c1, c2), expect, mg in especs:
        enc = e2.Ext2(n, k, m, c1, c2)
        lim = limit_for(args.control_limit, deadline - time.time()) or 60
        f = pool.submit(solve_safe, "ctrl_" + name, enc.nv, enc.clauses, [], lim, expect,
                        sat_check(enc, n, c1, c2, mg))
        efuts[f] = name
    est = {}
    for f in list(efuts):
        rec = f.result()
        rec["control"] = efuts[f]
        est[efuts[f]] = rec.get("status")
        emit(rec, "controls_e")
    enc2_ok = (est.get("E1") == "sat_verified" and est.get("E2") == "unsat_certified" and
               est.get("E3") == "sat_verified")
    res["controls_summary"] = {"tools_ok": tools_ok, "pin_ok": pin["generated_ok"],
                               "enc2_ok": enc2_ok, "e_status": est}
    save()

    # M1 / M2
    pub_check = sat_check(e_pub, 4, 1, 2, 11)
    two_check = sat_check(e_two, 4, 1, 2, 11)
    clauses = e_pub.clauses
    vars1 = split_vars(clauses, args.k)
    part = Partition(cubes([], vars1))
    res["m1"] = {"vars": e_pub.nv, "clauses": len(clauses), "split_vars_level1": vars1}
    futs = {}

    def submit(kind, cube, depth, base):
        lim = limit_for(base, deadline - time.time())
        if lim is None:
            return False
        if kind == "m2":
            f = pool.submit(solve_safe, "m2_whole", e_two.nv, e_two.clauses, [], lim,
                            "unsat", two_check)
        else:
            f = pool.submit(solve_safe, "m1_" + cube_tag(cube), e_pub.nv, clauses,
                            list(cube), lim, "unsat", pub_check)
        futs[f] = (kind, tuple(cube), depth)
        return True

    whole1 = whole2 = None
    sat_found = []
    if controls_ok:
        submit("whole", [], 0, args.whole_limit)
        submit("m2", [], 0, args.whole_limit)
        for c in cubes([], vars1):
            if not submit("cube", c, 1, args.cube_limit):
                part.mark(c, "skipped_budget")
    while futs:
        finished, _ = wait(list(futs), return_when=FIRST_COMPLETED)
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
                whole1 = st
            elif kind == "m2":
                whole2 = st
            elif st in RETRY and depth < args.max_depth and whole1 != "unsat_certified":
                children = cubes(list(cube), split_vars(clauses, args.split_more, exclude=cube))
                part.split(list(cube), children)
                for c in children:
                    if not submit("cube", c, depth + 1, args.cube_limit):
                        part.mark(c, "skipped_budget")
            else:
                part.mark(cube, st)
        m1_done = whole1 == "unsat_certified" or part.all_certified()
        if m1_done:
            for f in list(futs):
                if futs[f][0] == "cube" and f.cancel():
                    part.mark(list(futs[f][1]), "cancelled")
                    futs.pop(f)
        if sat_found or (m1_done and whole2 is not None):
            break
        if m1_done and not any(v[0] == "m2" for v in futs.values()):
            break

    cover = part.cover_ok()
    m1_cert = whole1 == "unsat_certified" or (part.all_certified() and cover)
    m2_cert = whole2 == "unsat_certified"
    v = verdict(controls_ok, enc2_ok, sat_found, m1_cert, m2_cert)
    res["summary"] = {"controls_ok": controls_ok, "enc2_ok": enc2_ok,
                      "m1_whole": whole1, "m2_whole": whole2,
                      "m1_leaves": len(part.leaves), "m1_leaf_counts": part.counts(),
                      "m1_cover_ok": cover, "m1_certified": m1_cert,
                      "m2_certified": m2_cert, "sat_found": sat_found, "verdict": v,
                      "still_running_at_stop": len(futs)}
    res["minutes"] = round((time.time() - t_start) / 60, 1)
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    print("SUMMARY " + json.dumps(res["summary"]), flush=True)
    print("VERDICT " + v, flush=True)
    sys.stdout.flush()
    os._exit(0)   # do not wait for solver calls still running after a decision


if __name__ == "__main__":
    main()
