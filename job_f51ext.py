# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job f51-ext-v1: decide F(5,1) at 11 gates through Lemma E.

Plan and frozen predictions: PLAN-F51-EXT-2026-12-05.md. Proof of the lemma:
THEORY-F51-EXT.md. Needs PySAT and extcore.py (same folder).

Steps (each solve runs in a child process killed at its time limit):
  A1  Ext(2,3,2; 0->1)  must be SAT; lifts to a <= 5-gate SUM_3 circuit.
  A2  Ext(2,2,2; 0->1)  must be UNSAT (SUM_3 needs 5 gates).
  A3  Ext(4,9,3; 0->1)  must be SAT; lifts to an 11-gate SUM_5 circuit.
      (Lemma E applies to SUM_5 at 11: size(SUM_4) = 9, size(F(4,1)) = 9.)
  A4  Ext(4,8,3; 0->1)  expected UNSAT (SUM_4 needs 9 gates).
  A5  Ext(4,8,3; 1->2)  expected UNSAT (F(4,1) needs 9 gates).
  B   Ext(4,9,3; 1->2)  THE QUESTION, two different solvers in parallel.
      UNSAT  <=> F(5,1) has no 11-gate circuit  => size(SUM_6) >= 14.
      SAT    gives an 11-gate F(5,1) circuit (then step C).
  C   Ext(5,11,3; 0->1) only if B is SAT: SUM_6 at 13 gates through the
      same lemma (size(SUM_5) = 11, size(F(5,1)) = 11).
B runs only if A1, A2 and A3 pass. A timeout proves nothing.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extcore as ec  # noqa: E402

FALLBACK = ("cadical195", "cadical153", "glucose4", "minisat22")


def solve_one(spec):
    from pysat.solvers import Solver
    e = ec.Ext(spec["n"], spec["k"], spec["m"], spec["c1"], spec["c2"])
    names = [spec["solver"]] + [x for x in FALLBACK if x != spec["solver"]]
    last = None
    for name in names:
        try:
            solver = Solver(name=name, bootstrap_with=e.clauses)
        except Exception as exc:      # solver not built into this PySAT
            last = exc
            continue
        with solver:
            sat = bool(solver.solve())
            out = {"sat": sat, "solver": name, "vars": e.nv, "clauses": len(e.clauses)}
            if sat:
                dec = e.decode(solver.get_model())
                up = ec.lift(dec)
                out["cprime"] = dec
                out["lifted"] = up
                out["lifted_gates"] = len(up["gates"])
                out["phases_ok"] = bool(ec.phases_ok(dec, spec["c1"], spec["c2"]))
                out["lifted_ok"] = bool(spec["c2"] == spec["c1"] + 1 and
                                        ec.computes_offset(up, spec["n"] + 1, spec["c1"]))
            return out
    raise RuntimeError("no PySAT solver available: %r" % (last,))


def _status(res):
    if res.get("sat") is True:
        ok = res.get("phases_ok") and res.get("lifted_ok")
        return "sat_verified" if ok else "sat_BAD"
    if res.get("sat") is False:
        return "unsat"
    return res.get("status", "error")


def run_many(label, specs, limit):
    """Run specs in parallel child processes; kill each at `limit` seconds."""
    procs = []
    t0 = time.time()
    for spec in specs:
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--one",
                              json.dumps(spec)], stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True)
        procs.append((spec, p))
    results = []
    for spec, p in procs:
        left = max(1.0, limit - (time.time() - t0))
        base = {"step": label, "spec": spec, "limit": limit}
        try:
            out, err = p.communicate(timeout=left)
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
            base.update({"status": "timeout", "seconds": round(time.time() - t0, 1)})
            results.append(base)
            continue
        base["seconds"] = round(time.time() - t0, 1)
        lines = [l for l in out.splitlines() if l.startswith("{")]
        if p.returncode != 0 or not lines:
            base.update({"status": "error", "stderr": err[-2000:]})
        else:
            base.update(json.loads(lines[-1]))
            base["status"] = _status(base)
        results.append(base)
    return results


def verdict(st):
    every = [r for rs in st["runs"].values() for r in rs]
    if any(r["status"] == "sat_BAD" for r in every):
        return "BUG_UNVERIFIED_CIRCUIT"
    if not st["controls_ok"]:
        return "CONTROLS_FAILED"
    for name in ("A4", "A5"):
        if any(r["status"] == "sat_verified" for r in st["runs"].get(name, [])):
            return "CONTRADICTS_PUBLISHED_SIZES"
    b = [r["status"] for r in st["runs"].get("B", [])]
    if "sat_verified" in b and "unsat" in b:
        return "SOLVER_CONFLICT"
    if "sat_verified" in b:
        c = [r["status"] for r in st["runs"].get("C", [])]
        if "sat_verified" in c:
            return "F51_EQ_11_AND_SUM6_EQ_13"
        if "unsat" in c:
            return "F51_EQ_11_AND_SUM6_GE_14"
        return "F51_EQ_11"
    if "unsat" in b:
        return "F51_GE_12_SO_SUM6_GE_14"
    return "UNDECIDED"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--tiny-limit", type=int, default=300)
    ap.add_argument("--control-limit", type=int, default=1800)
    ap.add_argument("--main-limit", type=int, default=18000)
    ap.add_argument("--c-limit", type=int, default=7200)
    ap.add_argument("--solvers", default="cadical195,glucose4")
    args = ap.parse_args(argv)
    if args.one:
        print(json.dumps(solve_one(json.loads(args.one))))
        return 0
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-f51ext.json")
    st = {"job": "f51-ext-v1", "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "runs": {}, "controls_ok": False}

    def save():
        with open(path, "w") as fh:
            json.dump(st, fh, indent=1)

    def spec(n, k, c1, c2, m, solver="cadical195"):
        return {"n": n, "k": k, "m": m, "c1": c1, "c2": c2, "solver": solver}

    def go(label, specs, limit):
        rs = run_many(label, specs, limit)
        st["runs"][label] = rs
        for r in rs:
            short = dict((a, b) for a, b in r.items() if a not in ("cprime", "lifted"))
            print(json.dumps(short), flush=True)
        save()
        return [r["status"] for r in rs]

    # The main instance's CNF, for later proof checking.
    main_e = ec.Ext(4, 9, 3, 1, 2)
    text = main_e.dimacs()
    with open(os.path.join(args.out_dir, "f51ext_B.cnf"), "w") as fh:
        fh.write(text)
    st["B_cnf_sha256"] = hashlib.sha256(text.encode()).hexdigest()
    st["B_cnf_size"] = [main_e.nv, len(main_e.clauses)]
    save()

    a1 = go("A1", [spec(2, 3, 0, 1, 2)], args.tiny_limit)[0]
    a2 = go("A2", [spec(2, 2, 0, 1, 2)], args.tiny_limit)[0]
    a3 = go("A3", [spec(4, 9, 0, 1, 3)], args.control_limit)[0]
    st["controls_ok"] = (a1 == "sat_verified" and a2 == "unsat" and a3 == "sat_verified")
    go("A4", [spec(4, 8, 0, 1, 3)], args.control_limit)
    go("A5", [spec(4, 8, 1, 2, 3)], args.control_limit)
    if st["controls_ok"]:
        solvers = [x for x in args.solvers.split(",") if x]
        b = go("B", [spec(4, 9, 1, 2, 3, s) for s in solvers], args.main_limit)
        if "sat_verified" in b and "unsat" not in b:
            go("C", [spec(5, 11, 0, 1, 3)], args.c_limit)
    st["verdict"] = verdict(st)
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    print("VERDICT %s" % st["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
