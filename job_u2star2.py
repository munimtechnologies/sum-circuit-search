# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job u2star-v2 (parts a and b): the 13 cubes of U2* that job u2star-v1
left open, with the two extra restrictions of u2star2.U2Star2 (at least
mc_bound(n) AND-type gates; at most reader_cap(n, k) readers per input).

Plan and frozen predictions: PLAN-U2STAR2-2026-12-13.md.

Steps (each solve is a child process killed at its time limit; `workers`
of them run at a time):
  V1..V4  the four controls of u2star-v1, now with the extras computed for
          their own (n, k): V1 and V4 must be SAT, V2 and V3 UNSAT.
  M       this part's cubes of U2Star2(5,12,3; 0->1), one pass, long limit.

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
import job_u2star as ju  # noqa: E402
import u2star as us  # noqa: E402
import u2star2 as u2  # noqa: E402

CODE_FILES = ("extcore.py", "job_sum6ub.py", "u2star.py", "job_u2star.py",
              "u2star2.py", "job_u2star2.py", "test_u2star2.py")
MAIN = (5, 12, 3)
CLOSED_BY_V1 = ("f00-m110",)
PARTS = 2
ANSWERED = ("sat_verified", "unsat_in_family")


def open_cubes():
    return [c for c in us.cube_list() if us.cube_name(c) not in CLOSED_BY_V1]


def part_cubes(part):
    cs = open_cubes()
    if part is None or part < 0:
        return cs
    return cs[part::PARTS]


def make_spec(label, n, k, m, cube=None, solver="cadical195"):
    return {"label": label, "n": n, "k": k, "m": m, "c1": 0, "c2": 1,
            "cube": list(cube) if cube is not None else None, "solver": solver,
            "mc_min": u2.mc_bound(n), "readers_max": u2.reader_cap(n, k)}


def main_specs(part=None, solver="cadical195"):
    n, k, m = MAIN
    return [make_spec("M-" + us.cube_name(c), n, k, m, c, solver) for c in part_cubes(part)]


def control_specs(solver="cadical195"):
    return [make_spec(lb, *ju.CONTROLS[lb][0], solver=solver)
            for lb in ("V1", "V2", "V3", "V4")]


def build(spec):
    """(encoder, clauses) for a spec; a cube's unit clauses come last."""
    e = u2.U2Star2(spec["n"], spec["k"], spec["m"], spec["c1"], spec["c2"],
                   mc_min=spec["mc_min"], readers_max=spec["readers_max"])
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
                out["and_gates"] = u2.and_count(dec)
                out["phases_ok"] = bool(ec.phases_ok(dec, spec["c1"], spec["c2"]))
                out["lifted_ok"] = bool(ec.computes_offset(up, spec["n"] + 1, spec["c1"]))
                out["independent_ok"] = bool(js.check_circuit(
                    {"gates": up["gates"], "outs": up["outs"]}, spec["n"] + 1,
                    spec["c1"], spec["m"]))
                out["cube_ok"] = bool(spec.get("cube") is None or
                                      list(us.cube_of(dec)) == list(spec["cube"]))
            return out
    raise RuntimeError("no PySAT solver available: %r" % (last,))


def run_pool(specs, limit, workers, work_dir, on_result, poll=2.0):
    """Run every spec in a child process of THIS file, at most `workers` at
    a time; kill a child after `limit` seconds."""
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
                res.update(ju.read_child(base, rc))
            on_result(res)
        running = still


def verdicts(runs, labels):
    """Frozen verdict rules of PLAN-U2STAR2-2026-12-13.md for one part."""
    out = {}
    every = [r for rs in runs.values() for r in rs]
    if any(r.get("status") == "sat_BAD" for r in every):
        out["bug"] = "BUG_UNVERIFIED_CIRCUIT"
    states = ju.control_states(runs)
    bad = [c for c in sorted(states) if states[c] == "FAILED"]
    unknown = [c for c in sorted(states) if states[c] == "INCONCLUSIVE"]
    if bad:
        out["control"] = "CONTROL_FAILED_" + "_".join(bad)
    elif unknown:
        out["control"] = "CONTROL_INCONCLUSIVE_" + "_".join(unknown)
    else:
        out["control"] = "CONTROL_OK"
    fin = dict((lb, ju.final_status(runs.get(lb, []))) for lb in labels)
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
    elif labels and len(closed) == len(labels):
        if out["control"] == "CONTROL_OK":
            out["u2star"] = "PART_EMPTY_BY_CUBES"
        else:
            out["u2star"] = "PART_EMPTY_BUT_CONTROLS_NOT_OK"
    else:
        out["u2star"] = "PART_OPEN"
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
    ap.add_argument("--part", type=int, default=-1)
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--small-limit", type=int, default=600)
    ap.add_argument("--v4-limit", type=int, default=3600)
    ap.add_argument("--limit", type=int, default=18000)
    ap.add_argument("--solver", default="cadical195")
    args = ap.parse_args(argv)
    if args.one:
        print(json.dumps(solve_one(json.loads(args.one))))
        return 0
    os.makedirs(args.out_dir, exist_ok=True)
    tag = "all" if args.part < 0 else "p%d" % args.part
    path = os.path.join(args.out_dir, "results-u2star2-%s.json" % tag)
    work = os.path.join(args.out_dir, "work")
    specs = main_specs(args.part, args.solver)
    labels = [s["label"] for s in specs]
    st = {"job": "u2star-v2", "part": tag, "cubes": labels,
          "code_sha256": code_hashes(), "workers": args.workers,
          "limits": {"small": args.small_limit, "v4": args.v4_limit, "main": args.limit},
          "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "runs": {}}
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    print("PART %s %s" % (tag, json.dumps(labels)), flush=True)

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
    ctl = control_specs(args.solver)
    run_pool(ctl[:3], args.small_limit, args.workers, work, on_result, poll=0.2)
    run_pool(ctl[3:], args.v4_limit, args.workers, work, on_result, poll=1.0)
    print("CONTROLS %s" % json.dumps(ju.control_states(st["runs"]), sort_keys=True),
          flush=True)
    run_pool(specs, args.limit, args.workers, work, on_result)
    st["verdicts"] = verdicts(st["runs"], labels)
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    v = st["verdicts"]
    print("VERDICT %s" % " ".join("%s=%s" % (a, json.dumps(v[a]) if not isinstance(v[a], str)
                                              else v[a]) for a in sorted(v)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
