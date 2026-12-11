# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job casebcube-v1: the Case B family of 14-gate SUM_6 circuits, split into
24 cubes (which gate is h, which operand of it is bypassed) and with the
three extra restrictions of casebcube.CaseBX.

Plan and frozen predictions: PLAN-CASEBCUBE-2026-12-11.md. Theory:
THEORY-SUM6-CASEB-2026-12-10.md and THEORY-SUM6-CASEB-ADDENDUM-2026-12-11.md.

Steps (each solve is a child process killed at its time limit; `workers`
of them run at a time):
  K1  the 6 cubes of CaseBX(2,3,2), extras on: cubes (h=2, slot=0) and
      (h=2, slot=1) must be SAT (the full adder, written both ways).
  K2  the 12 cubes of CaseB(3,6,3), extras off: all must be UNSAT.
  K3  cube (h=7, slot=0) of CaseBX(4,10,3), extras on: must be SAT (the
      12-gate SUM_5 "full adder, full adder, half adder").
  M   the 24 cubes of CaseBX(5,12,3) with leaf_xor, leaf_fanout = 2 and the
      extras: pass 1 with a short limit, pass 2 with a long limit for the
      cubes that timed out.

Every model is lifted and checked on all rows by casebcore.computes_offset
and by job_caseb.check_circuit (no shared code). A found circuit proves an
upper bound by itself; "all cubes UNSAT" says only that the encoded family
is empty.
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
import casebcore as cb  # noqa: E402
import casebcube as cx  # noqa: E402
import job_caseb as jc  # noqa: E402

CODE_FILES = ("casebcore.py", "casebcube.py", "job_caseb.py", "job_casebcube.py",
              "test_casebcube.py")
MAIN = (5, 12, 3)
ANSWERED = ("sat_verified", "unsat_in_family")


def make_spec(label, n, k, m, leaf, extra, h=None, slot=None, solver="cadical195"):
    return {"label": label, "n": n, "k": k, "m": m, "c1": 1, "c2": 0,
            "leaf": bool(leaf), "extra": bool(extra), "h": h, "slot": slot,
            "solver": solver}


def cube_label(prefix, h, slot):
    return "%s-h%02d-s%d" % (prefix, h, slot)


def cube_specs(prefix, n, k, m, leaf, extra, solver="cadical195"):
    return [make_spec(cube_label(prefix, h, s), n, k, m, leaf, extra, h, s, solver)
            for h in range(k) for s in (0, 1)]


def build(spec):
    """(encoder, clauses) for a spec; the cube's unit clauses come last."""
    extra = bool(spec["extra"])
    e = cx.CaseBX(spec["n"], spec["k"], spec["m"], spec["c1"], spec["c2"],
                  leaf_xor=bool(spec["leaf"]),
                  leaf_fanout=2 if spec["leaf"] else None,
                  h_literal=extra, c_fanout=2 if extra else None,
                  input_bypass_zero=extra)
    clauses = list(e.clauses)
    if spec.get("h") is not None:
        clauses.extend(e.cube(spec["h"], spec["slot"]))
    return e, clauses


def solve_one(spec):
    from pysat.solvers import Solver
    e, clauses = build(spec)
    names = [spec["solver"]] + [x for x in jc.FALLBACK if x != spec["solver"]]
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
                dec = e.decode(solver.get_model())
                up = cb.lift(dec)
                out["d"] = dec
                out["lifted"] = up
                out["lifted_gates"] = len(up["gates"])
                out["phases_ok"] = bool(cb.phases_ok(dec, spec["c1"], spec["c2"]))
                out["lifted_ok"] = bool(cb.computes_offset(up, spec["n"] + 1, spec["c2"]))
                out["independent_ok"] = bool(jc.check_circuit(
                    {"gates": up["gates"], "outs": up["outs"]}, spec["n"] + 1,
                    spec["c2"], spec["m"]))
                out["cube_ok"] = bool(spec.get("h") is None or (
                    dec["h"] == spec["h"] and dec["slot"] == spec["slot"]))
            return out
    raise RuntimeError("no PySAT solver available: %r" % (last,))


def status_of(res):
    st = jc.status_of(res)
    if st == "sat_verified" and res.get("cube_ok") is False:
        return "sat_BAD"
    return st


def read_child(base, rc):
    """Result fields from a finished child's output files."""
    try:
        with open(base + ".out") as fh:
            lines = [l for l in fh.read().splitlines() if l.startswith("{")]
    except OSError:
        lines = []
    if rc != 0 or not lines:
        err = ""
        try:
            with open(base + ".err") as fh:
                err = fh.read()[-2000:]
        except OSError:
            pass
        return {"status": "error", "returncode": rc, "stderr": err}
    out = json.loads(lines[-1])
    out["status"] = status_of(out)
    return out


def run_pool(specs, limit, workers, work_dir, on_result, poll=2.0):
    """Run every spec in a child process, at most `workers` at a time; kill
    a child after `limit` seconds. Calls on_result(result) as each ends."""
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
            if rc is None and time.time() - t0 <= limit:
                still.append(item)
                continue
            res = {"step": spec["label"], "spec": spec, "limit": limit}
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


def final_status(rs):
    """One status for a cube from all its runs."""
    sts = [r.get("status") for r in rs]
    if "sat_BAD" in sts:
        return "sat_BAD"
    if "sat_verified" in sts and "unsat_in_family" in sts:
        return "conflict"
    for key in ("sat_verified", "unsat_in_family", "timeout"):
        if key in sts:
            return key
    return "error" if sts else "missing"


def control_states(runs):
    """OK, FAILED or INCONCLUSIVE for K1, K2 and K3."""
    def fs(label):
        return final_status(runs.get(label, []))

    out = {}
    k1 = [fs(cube_label("K1", h, s)) for h in range(3) for s in (0, 1)]
    need = (fs(cube_label("K1", 2, 0)), fs(cube_label("K1", 2, 1)))
    if "sat_BAD" in k1 or "conflict" in k1 or "unsat_in_family" in need:
        out["K1"] = "FAILED"
    elif need == ("sat_verified", "sat_verified") and all(x in ANSWERED for x in k1):
        out["K1"] = "OK"
    else:
        out["K1"] = "INCONCLUSIVE"
    k2 = [fs(cube_label("K2", h, s)) for h in range(6) for s in (0, 1)]
    if any(x in ("sat_BAD", "conflict", "sat_verified") for x in k2):
        out["K2"] = "FAILED"
    elif all(x == "unsat_in_family" for x in k2):
        out["K2"] = "OK"
    else:
        out["K2"] = "INCONCLUSIVE"
    k3 = fs(cube_label("K3", 7, 0))
    if k3 in ("sat_BAD", "conflict", "unsat_in_family"):
        out["K3"] = "FAILED"
    elif k3 == "sat_verified":
        out["K3"] = "OK"
    else:
        out["K3"] = "INCONCLUSIVE"
    return out


def verdicts(runs):
    """Frozen verdict rules of PLAN-CASEBCUBE-2026-12-11.md."""
    out = {}
    every = [r for rs in runs.values() for r in rs]
    if any(r.get("status") == "sat_BAD" for r in every):
        out["bug"] = "BUG_UNVERIFIED_CIRCUIT"
    states = control_states(runs)
    bad = [c for c in ("K1", "K2", "K3") if states[c] == "FAILED"]
    unknown = [c for c in ("K1", "K2", "K3") if states[c] == "INCONCLUSIVE"]
    if bad:
        out["control"] = "CONTROL_FAILED_" + "_".join(bad)
    elif unknown:
        out["control"] = "CONTROL_INCONCLUSIVE_" + "_".join(unknown)
    else:
        out["control"] = "CONTROL_OK"
    labels = [cube_label("M", h, s) for h in range(MAIN[1]) for s in (0, 1)]
    fin = dict((lb, final_status(runs.get(lb, []))) for lb in labels)
    closed = [lb for lb in labels if fin[lb] == "unsat_in_family"]
    found = [lb for lb in labels if fin[lb] == "sat_verified"]
    gates = [r["lifted_gates"] for lb in found for r in runs[lb]
             if r.get("status") == "sat_verified"]
    out["closed_cubes"] = len(closed)
    out["open_cubes"] = [lb for lb in labels if fin[lb] not in ANSWERED]
    if any(fin[lb] == "conflict" for lb in labels):
        out["caseb"] = "CONFLICT_SAME_CUBE"
    elif gates and min(gates) <= MAIN[1] + 1:
        out["caseb"] = "CONFLICT_SUM6_LE_13"
    elif gates:
        out["caseb"] = "SUM6_LE_14"
    elif len(closed) == len(labels):
        if out["control"] == "CONTROL_OK":
            out["caseb"] = "CASEB_EMPTY_BY_CUBES"
        else:
            out["caseb"] = "CASEB_EMPTY_BUT_CONTROLS_NOT_OK"
    else:
        out["caseb"] = "CASEB_OPEN"
    return out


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
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--k1-limit", type=int, default=300)
    ap.add_argument("--k2-limit", type=int, default=600)
    ap.add_argument("--k3-limit", type=int, default=3000)
    ap.add_argument("--pass1", type=int, default=1200)
    ap.add_argument("--pass2", type=int, default=10800)
    ap.add_argument("--solver", default="cadical195")
    args = ap.parse_args(argv)
    if args.one:
        print(json.dumps(solve_one(json.loads(args.one))))
        return 0
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-casebcube.json")
    work = os.path.join(args.out_dir, "work")
    st = {"job": "casebcube-v1", "code_sha256": code_hashes(), "workers": args.workers,
          "limits": {"k1": args.k1_limit, "k2": args.k2_limit, "k3": args.k3_limit,
                     "pass1": args.pass1, "pass2": args.pass2},
          "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "runs": {}}
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)

    def save():
        with open(path + ".tmp", "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(path + ".tmp", path)

    def on_result(r):
        st["runs"].setdefault(r["step"], []).append(r)
        short = dict((a, b) for a, b in r.items() if a not in ("d", "lifted", "spec"))
        print(json.dumps(short), flush=True)
        if r.get("status") == "sat_verified":
            with open(os.path.join(args.out_dir, "circuit-%s.json" % r["step"]), "w") as fh:
                json.dump({"step": r["step"], "spec": r["spec"], "d": r["d"],
                           "lifted": r["lifted"]}, fh, indent=1)
            with open(os.path.join(args.out_dir, "circuit-%s.txt" % r["step"]), "w") as fh:
                fh.write(jc.netlist(r["lifted"]))
        save()

    save()
    sv = args.solver
    run_pool(cube_specs("K1", 2, 3, 2, False, True, sv), args.k1_limit, args.workers,
             work, on_result, poll=0.2)
    run_pool(cube_specs("K2", 3, 6, 3, False, False, sv), args.k2_limit, args.workers,
             work, on_result, poll=0.2)
    run_pool([make_spec(cube_label("K3", 7, 0), 4, 10, 3, False, True, 7, 0, sv)],
             args.k3_limit, args.workers, work, on_result, poll=1.0)
    print("CONTROLS %s" % json.dumps(control_states(st["runs"]), sort_keys=True), flush=True)
    n, k, m = MAIN
    main_specs = cube_specs("M", n, k, m, True, True, sv)
    run_pool(main_specs, args.pass1, args.workers, work, on_result)
    again = [s for s in main_specs
             if final_status(st["runs"].get(s["label"], [])) == "timeout"]
    print("PASS1 answered=%d timeout=%d" % (len(main_specs) - len(again), len(again)),
          flush=True)
    run_pool(again, args.pass2, args.workers, work, on_result)
    st["verdicts"] = verdicts(st["runs"])
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    v = st["verdicts"]
    print("VERDICT %s" % " ".join("%s=%s" % (a, json.dumps(v[a]) if not isinstance(v[a], str)
                                              else v[a]) for a in sorted(v)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
