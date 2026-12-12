# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job u2star-v1: the Case A family of 14-gate SUM_6 circuits with the
restrictions of Proposition A* (u2star.U2Star), split into 14 cubes.

Plan and frozen predictions: PLAN-U2STAR-2026-12-12.md. Theory:
THEORY-SUM6-CASEA-STAR-2026-12-12.md.

Steps (each solve is a child process killed at its time limit; `workers`
of them run at a time):
  V1  U2Star(2,3,2; 0->1)  must be SAT (a 5-gate full adder, see the tests).
  V2  U2Star(2,2,2; 0->1)  must be UNSAT (SUM_3 needs 5 gates).
  V3  U2Star(3,6,3; 0->1)  must be UNSAT (SUM_4 needs 9 gates).
  V4  U2Star(4,9,3; 0->1)  must be SAT (11-gate SUM_5 circuits exist; by
      Lemma E and Lemma L every one of them gives a member).
  M   the 14 cubes of U2Star(5,12,3; 0->1): pass 1 with a short limit, pass 2
      with a long limit for the cubes that timed out.

Every model is lifted and checked on every row by extcore.computes_offset and
by job_sum6ub.check_circuit (no shared code). A found circuit proves an upper
bound by itself; "all cubes UNSAT" says only that the encoded family is empty.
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
import job_sum6ub as js  # noqa: E402
import u2star as us  # noqa: E402

CODE_FILES = ("extcore.py", "job_sum6ub.py", "u2star.py", "job_u2star.py",
              "test_u2star.py")
MAIN = (5, 12, 3)
ANSWERED = ("sat_verified", "unsat_in_family")
CONTROLS = {
    "V1": ((2, 3, 2), "sat"),
    "V2": ((2, 2, 2), "unsat"),
    "V3": ((3, 6, 3), "unsat"),
    "V4": ((4, 9, 3), "sat"),
}


def make_spec(label, n, k, m, cube=None, solver="cadical195"):
    return {"label": label, "n": n, "k": k, "m": m, "c1": 0, "c2": 1,
            "cube": list(cube) if cube is not None else None, "solver": solver}


def main_specs(solver="cadical195"):
    n, k, m = MAIN
    return [make_spec("M-" + us.cube_name(c), n, k, m, c, solver) for c in us.cube_list()]


def build(spec):
    """(encoder, clauses) for a spec; a cube's unit clauses come last."""
    e = us.U2Star(spec["n"], spec["k"], spec["m"], spec["c1"], spec["c2"])
    clauses = list(e.clauses)
    if spec.get("cube") is not None:
        clauses.extend(e.cube(tuple(spec["cube"])))
    return e, clauses


def solve_one(spec):
    from pysat.solvers import Solver
    e, clauses = build(spec)
    names = [spec["solver"]] + [x for x in js.FALLBACK if x != spec["solver"]]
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
                up = ec.lift(dec)
                out["cprime"] = dec
                out["lifted"] = up
                out["lifted_gates"] = len(up["gates"])
                out["phases_ok"] = bool(ec.phases_ok(dec, spec["c1"], spec["c2"]))
                out["lifted_ok"] = bool(ec.computes_offset(up, spec["n"] + 1, spec["c1"]))
                out["independent_ok"] = bool(js.check_circuit(
                    {"gates": up["gates"], "outs": up["outs"]}, spec["n"] + 1,
                    spec["c1"], spec["m"]))
                out["cube_ok"] = bool(spec.get("cube") is None or
                                      list(us.cube_of(dec)) == list(spec["cube"]))
            return out
    raise RuntimeError("no PySAT solver available: %r" % (last,))


def status_of(res):
    st = js.status_of(res)
    if st == "sat_verified" and res.get("cube_ok") is False:
        # The decoded member is real, but its cube was read from its actual
        # flags and sources, while the solver may have set an unused M[s]
        # to true; this is not a bug in the circuit, so it is reported.
        return "sat_verified_other_cube"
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
    """One status for a step from all its runs."""
    sts = [r.get("status") for r in rs]
    if "sat_BAD" in sts:
        return "sat_BAD"
    found = [s for s in sts if s in ("sat_verified", "sat_verified_other_cube")]
    if found and "unsat_in_family" in sts:
        return "conflict"
    if found:
        return "sat_verified"
    for key in ("unsat_in_family", "timeout"):
        if key in sts:
            return key
    return "error" if sts else "missing"


def control_states(runs):
    """OK, FAILED or INCONCLUSIVE for V1-V4."""
    out = {}
    for label, (_, want) in sorted(CONTROLS.items()):
        fs = final_status(runs.get(label, []))
        if fs in ("sat_BAD", "conflict"):
            out[label] = "FAILED"
        elif want == "sat":
            out[label] = {"sat_verified": "OK", "unsat_in_family": "FAILED"}.get(
                fs, "INCONCLUSIVE")
        else:
            out[label] = {"unsat_in_family": "OK", "sat_verified": "FAILED"}.get(
                fs, "INCONCLUSIVE")
    return out


def verdicts(runs):
    """Frozen verdict rules of PLAN-U2STAR-2026-12-12.md."""
    out = {}
    every = [r for rs in runs.values() for r in rs]
    if any(r.get("status") == "sat_BAD" for r in every):
        out["bug"] = "BUG_UNVERIFIED_CIRCUIT"
    states = control_states(runs)
    bad = [c for c in sorted(states) if states[c] == "FAILED"]
    unknown = [c for c in sorted(states) if states[c] == "INCONCLUSIVE"]
    if bad:
        out["control"] = "CONTROL_FAILED_" + "_".join(bad)
    elif unknown:
        out["control"] = "CONTROL_INCONCLUSIVE_" + "_".join(unknown)
    else:
        out["control"] = "CONTROL_OK"
    labels = [s["label"] for s in main_specs()]
    fin = dict((lb, final_status(runs.get(lb, []))) for lb in labels)
    closed = [lb for lb in labels if fin[lb] == "unsat_in_family"]
    found = [lb for lb in labels if fin[lb] == "sat_verified"]
    gates = [r["lifted_gates"] for lb in found for r in runs[lb]
             if r.get("status") in ("sat_verified", "sat_verified_other_cube")]
    out["closed_cubes"] = len(closed)
    out["open_cubes"] = [lb for lb in labels if fin[lb] not in ANSWERED]
    if any(fin[lb] == "conflict" for lb in labels):
        out["u2star"] = "CONFLICT_SAME_CUBE"
    elif gates and min(gates) <= MAIN[1] + 1:
        out["u2star"] = "CONFLICT_SUM6_LE_13"
    elif gates:
        out["u2star"] = "SUM6_LE_14"
    elif len(closed) == len(labels):
        if out["control"] == "CONTROL_OK":
            out["u2star"] = "U2STAR_EMPTY_BY_CUBES"
        else:
            out["u2star"] = "U2STAR_EMPTY_BUT_CONTROLS_NOT_OK"
    else:
        out["u2star"] = "U2STAR_OPEN"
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
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--small-limit", type=int, default=600)
    ap.add_argument("--v4-limit", type=int, default=3600)
    ap.add_argument("--pass1", type=int, default=1800)
    ap.add_argument("--pass2", type=int, default=7200)
    ap.add_argument("--solver", default="cadical195")
    args = ap.parse_args(argv)
    if args.one:
        print(json.dumps(solve_one(json.loads(args.one))))
        return 0
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-u2star.json")
    work = os.path.join(args.out_dir, "work")
    st = {"job": "u2star-v1", "code_sha256": code_hashes(), "workers": args.workers,
          "limits": {"small": args.small_limit, "v4": args.v4_limit,
                     "pass1": args.pass1, "pass2": args.pass2},
          "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "runs": {}}
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)

    def save():
        with open(path + ".tmp", "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(path + ".tmp", path)

    def on_result(r):
        st["runs"].setdefault(r["step"], []).append(r)
        short = dict((a, b) for a, b in r.items() if a not in ("cprime", "lifted", "spec"))
        print(json.dumps(short), flush=True)
        if r.get("status") in ("sat_verified", "sat_verified_other_cube"):
            with open(os.path.join(args.out_dir, "circuit-%s.json" % r["step"]), "w") as fh:
                json.dump({"step": r["step"], "spec": r["spec"], "cprime": r["cprime"],
                           "lifted": r["lifted"]}, fh, indent=1)
            with open(os.path.join(args.out_dir, "circuit-%s.txt" % r["step"]), "w") as fh:
                fh.write(js.netlist(r["lifted"]))
        save()

    save()
    sv = args.solver
    small = [make_spec(lb, *CONTROLS[lb][0], solver=sv) for lb in ("V1", "V2", "V3")]
    run_pool(small, args.small_limit, args.workers, work, on_result, poll=0.2)
    run_pool([make_spec("V4", *CONTROLS["V4"][0], solver=sv)], args.v4_limit,
             args.workers, work, on_result, poll=1.0)
    print("CONTROLS %s" % json.dumps(control_states(st["runs"]), sort_keys=True), flush=True)
    specs = main_specs(sv)
    run_pool(specs, args.pass1, args.workers, work, on_result)
    again = [s for s in specs if final_status(st["runs"].get(s["label"], [])) == "timeout"]
    print("PASS1 answered=%d timeout=%d" % (len(specs) - len(again), len(again)), flush=True)
    run_pool(again, args.pass2, args.workers, work, on_result)
    st["verdicts"] = verdicts(st["runs"])
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    v = st["verdicts"]
    print("VERDICT %s" % " ".join("%s=%s" % (a, json.dumps(v[a]) if not isinstance(v[a], str)
                                              else v[a]) for a in sorted(v)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
