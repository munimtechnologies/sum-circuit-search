# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job tpair-v1: the exact size of T(y; x0..x3) = 2y + x0 + x1 + x2 + x3.

Theory: THEORY-SUM6-PAIR-2026-12-15.md. Plan and frozen predictions:
PLAN-TPAIR-2026-12-15.md.

Steps (each solve is a child process killed at its own time limit; `workers`
of them run at a time, in this order):
  K1..K4  known-answer controls (K1, K4 must be SAT; K2, K3 UNSAT).
  TA      Ext(4, 9, 3; 0 -> 2), at most two flip sources, whole instance.
  TB-ss   Ext(4, 10, 3; 0 -> 2), one flip source, one cube per source ss.

Every model is lifted to a circuit for T and checked on all rows by
tpair.lift_ok (extcore.evaluate) and tpair.check_lift (no shared code). A
checked circuit proves an upper bound by itself. "UNSAT" says only that the
encoded family is empty; the lower bound then rests on the hand lemmas of
the theory note.

The unit tests run first, inside this job, and their result is recorded;
a failing test does not stop the solves, it marks the verdict.
"""
import argparse
import gzip
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extcore as ec  # noqa: E402
import tpair as tp  # noqa: E402

FALLBACK = ("cadical195", "cadical153", "glucose4", "minisat22")
CODE_FILES = ("extcore.py", "tpair.py", "job_tpair.py", "test_tpair.py")
INSTANCES = (("ext-4-9-3-0to2-ms2", (4, 9, 3, 0, 2, 2)),
             ("ext-4-10-3-0to2-ms1", (4, 10, 3, 0, 2, 1)))


def build(spec):
    """(encoder, clauses) for a spec; a cube's unit clauses come last."""
    e = ec.Ext(spec["n"], spec["k"], spec["m"], spec["c1"], spec["c2"],
               max_sources=spec["ms"])
    clauses = list(e.clauses)
    if spec.get("cube") is not None:
        clauses.extend(tp.cube_clauses(e, spec["cube"]))
    return e, clauses


def solve_one(spec):
    from pysat.solvers import Solver
    e, clauses = build(spec)
    names = [spec["solver"]] + [x for x in FALLBACK if x != spec["solver"]]
    last = None
    for name in names:
        try:
            solver = Solver(name=name, bootstrap_with=clauses)
        except Exception as exc:      # solver not built into this PySAT
            last = exc
            continue
        with solver:
            sat = bool(solver.solve())
            out = {"sat": sat, "solver": name, "vars": e.nv, "clauses": len(clauses)}
            if sat:
                out.update(tp.describe(e.decode(solver.get_model()), spec))
            return out
    raise RuntimeError("no PySAT solver available: %r" % (last,))


def read_child(base, rc):
    """Answer of a finished child: the last JSON line of its stdout."""
    lines = []
    try:
        with open(base + ".out") as fh:
            lines = [x for x in fh.read().splitlines() if x.startswith("{")]
    except OSError:
        pass
    if rc != 0 or not lines:
        err = ""
        try:
            with open(base + ".err") as fh:
                err = fh.read()[-2000:]
        except OSError:
            pass
        return {"status": "error", "returncode": rc, "stderr": err}
    out = json.loads(lines[-1])
    out["status"] = tp.status_of(out)
    return out


def run_pool(specs, workers, work_dir, on_result, poll=1.0):
    """Run every spec in a child process of THIS file, at most `workers` at
    a time; kill a child after its spec["limit"] seconds."""
    os.makedirs(work_dir, exist_ok=True)
    pending = list(specs)
    running = []
    while pending or running:
        while pending and len(running) < workers:
            spec = pending.pop(0)
            base = os.path.join(work_dir, spec["label"])
            fo = open(base + ".out", "w")
            fe = open(base + ".err", "w")
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--one",
                                  json.dumps(spec)], stdout=fo, stderr=fe)
            running.append((spec, p, time.time(), fo, fe, base))
        time.sleep(poll)
        still = []
        for item in running:
            spec, p, t0, fo, fe, base = item
            rc = p.poll()
            if rc is None and time.time() - t0 <= spec["limit"]:
                still.append(item)
                continue
            res = {"step": spec["label"], "spec": spec, "limit": spec["limit"]}
            if rc is None:
                p.kill()
                p.wait()
            fo.close()
            fe.close()
            res["seconds"] = round(time.time() - t0, 1)
            if rc is None:
                res["status"] = "timeout"
            else:
                res.update(read_child(base, rc))
            on_result(res)
        running = still


def run_tests():
    """Run test_tpair in a child process; never raises."""
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_tpair"],
                           cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, timeout=1800)
        return {"ok": p.returncode == 0, "returncode": p.returncode,
                "tail": p.stdout[-4000:]}
    except Exception as exc:
        return {"ok": False, "returncode": None, "tail": repr(exc)}


def hand_circuit():
    """The 12-gate circuit for T written by hand (tpair.W_MEMBER, lifted),
    checked on every row here. Never raises."""
    try:
        spec = {"n": 4, "m": 3, "c1": 0, "c2": 2, "cube": None}
        d = tp.describe(tp.W_MEMBER, spec)
        ok = bool(d["phases_ok"] and d["lifted_ok"] and d["independent_ok"])
        return {"ok": ok, "lifted_gates": d["lifted_gates"], "sources": d["sources"],
                "lifted": d["lifted"], "netlist": tp.netlist(d["lifted"])}
    except Exception as exc:
        return {"ok": False, "error": repr(exc)}


def write_instances(out_dir):
    """DIMACS of the two main families (no cube), for later reuse. Never raises."""
    done = []
    try:
        d = os.path.join(out_dir, "instances")
        os.makedirs(d, exist_ok=True)
        for name, (n, k, m, c1, c2, ms) in INSTANCES:
            e = ec.Ext(n, k, m, c1, c2, max_sources=ms)
            with gzip.open(os.path.join(d, name + ".cnf.gz"), "wt") as fh:
                fh.write(e.dimacs())
            done.append({"name": name, "vars": e.nv, "clauses": len(e.clauses)})
    except Exception as exc:
        done.append({"error": repr(exc)})
    return done


def code_hashes():
    out = {}
    for name in CODE_FILES:
        try:
            with open(os.path.join(HERE, name), "rb") as fh:
                out[name] = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            out[name] = None
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--ta-limit", type=int, default=10800)
    ap.add_argument("--tb-limit", type=int, default=3600)
    ap.add_argument("--solver", default="cadical195")
    args = ap.parse_args(argv)
    if args.one:
        print(json.dumps(solve_one(json.loads(args.one))))
        return 0
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-tpair.json")
    work = os.path.join(args.out_dir, "work")
    specs = tp.all_specs(args.solver, args.ta_limit, args.tb_limit)
    st = {"job": "tpair-v1", "labels": [s["label"] for s in specs],
          "code_sha256": code_hashes(), "workers": args.workers,
          "limits": {"ta": args.ta_limit, "tb": args.tb_limit},
          "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "runs": {}}
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)

    def save():
        with open(path + ".tmp", "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(path + ".tmp", path)

    save()
    st["tests"] = run_tests()
    print("TESTS %s" % ("OK" if st["tests"]["ok"] else "FAILED"), flush=True)
    print(st["tests"]["tail"][-1500:], flush=True)
    st["hand"] = hand_circuit()
    print("HAND %s" % json.dumps(dict((a, b) for a, b in st["hand"].items()
                                      if a not in ("lifted", "netlist"))), flush=True)
    if st["hand"].get("ok"):
        with open(os.path.join(args.out_dir, "circuit-HAND-T12.txt"), "w") as fh:
            fh.write(st["hand"]["netlist"])
    st["instances"] = write_instances(args.out_dir)
    print("INSTANCES %s" % json.dumps(st["instances"]), flush=True)
    save()

    def on_result(r):
        st["runs"].setdefault(r["step"], []).append(r)
        short = dict((a, b) for a, b in r.items() if a not in ("cprime", "lifted", "spec"))
        print(json.dumps(short), flush=True)
        if r.get("status") == "sat_verified":
            with open(os.path.join(args.out_dir, "circuit-%s.json" % r["step"]), "w") as fh:
                json.dump({"step": r["step"], "spec": r["spec"], "cprime": r["cprime"],
                           "lifted": r["lifted"]}, fh, indent=1)
            with open(os.path.join(args.out_dir, "circuit-%s.txt" % r["step"]), "w") as fh:
                fh.write(tp.netlist(r["lifted"]))
        save()

    run_pool(specs, args.workers, work, on_result)
    hand_gates = st["hand"]["lifted_gates"] if st["hand"].get("ok") else None
    st["verdicts"] = tp.verdicts(st["runs"], st["tests"]["ok"], hand_gates)
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    v = st["verdicts"]
    print("CONTROLS %s" % json.dumps(tp.control_states(st["runs"]), sort_keys=True),
          flush=True)
    print("VERDICT %s" % " ".join(
        "%s=%s" % (a, v[a] if isinstance(v[a], str) else json.dumps(v[a]))
        for a in sorted(v)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
