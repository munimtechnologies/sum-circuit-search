# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job sum6-ub-v1: look for SMALLER circuits with the Lemma E construction.

Plan and frozen predictions: PLAN-SUM6-UB-2026-12-07.md. Construction:
THEORY-F51-EXT.md (the "conversely" part of Lemma E): a k-gate circuit C' on
n inputs that computes F(n, c) and, with the edges leaving at most two of its
signals complemented, F(n, c+1), lifts to a circuit of at most k + 2 gates
for F(n+1, c). Every model found here is lifted and then checked on every
row twice: by extcore.computes_offset and by check_circuit below, which
shares no code with extcore. A found circuit is a proof of an UPPER bound by
itself. "UNSAT" here only says that no circuit of this restricted form exists
(normalised gates, all gates used, first gate on inputs 0 and 1, colex
order, at most two flip sources); it is NOT a lower bound.

Steps (each solve runs in a child process killed at its time limit):
  A3  Ext(4,9,3; 0->1)   control, must be SAT: lifts to an 11-gate SUM_5.
  U1  Ext(4,10,3; 1->2)  F(5,1) in at most 12 gates (two solvers).
  U2  Ext(5,12,3; 0->1)  SUM_6 in at most 14 gates (two solvers).
  U3  Ext(5,13,3; 0->1)  SUM_6 in at most 15 gates (two solvers).
A3 and U1 run together first; U2 and U3 run together after them.
Published: size(SUM_6) <= 16 (Kulikov, Pechenev, Slezkin, arXiv:2102.12579).
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extcore as ec  # noqa: E402

FALLBACK = ("cadical195", "cadical153", "glucose4", "minisat22")

# (label, n, k, c1, c2): C' has n inputs and k gates; the lift has n + 1 inputs.
STEPS = {
    "A3": (4, 9, 0, 1),
    "U1": (4, 10, 1, 2),
    "U2": (5, 12, 0, 1),
    "U3": (5, 13, 0, 1),
}


def make_spec(label, solver):
    n, k, c1, c2 = STEPS[label]
    return {"label": label, "n": n, "k": k, "m": 3, "c1": c1, "c2": c2,
            "solver": solver}


def check_circuit(circ, k, c, m=3):
    """Independent check (no extcore code): circ has k inputs, gates
    [a, b, f] with a, b earlier nodes and f four bits, m outputs
    [node, neg]; True iff it outputs c + popcount (m bits, LSB first) on
    every one of the 2**k rows."""
    gates = circ["gates"]
    for idx, g in enumerate(gates):
        node = k + idx
        if len(g) != 3:
            return False
        a, b, f = g
        if not (0 <= a < node and 0 <= b < node):
            return False
        if len(f) != 4 or any(x not in (0, 1) for x in f):
            return False
    outs = circ["outs"]
    if len(outs) != m:
        return False
    last = k + len(gates)
    for node, neg in outs:
        if not (0 <= node < last) or neg not in (0, 1):
            return False
    for row in range(2 ** k):
        v = [(row >> i) & 1 for i in range(k)]
        for a, b, f in gates:
            v.append(f[v[a] * 2 + v[b]])
        want = c + sum((row >> i) & 1 for i in range(k))
        for t, (node, neg) in enumerate(outs):
            if (v[node] ^ neg) != ((want >> t) & 1):
                return False
    return True


def netlist(circ):
    """Readable text form of a lifted circuit."""
    names = {(0, 0, 0, 1): "AND", (0, 1, 1, 0): "XOR", (0, 1, 1, 1): "OR"}
    k = circ["n"]
    lines = ["inputs x0..x%d" % (k - 1)]

    def nm(s):
        return "x%d" % s if s < k else "g%d" % (s - k)

    for i, (a, b, f) in enumerate(circ["gates"]):
        lines.append("g%d = %s(%s, %s)" % (i, names.get(tuple(f), "f" + "".join(map(str, f))),
                                          nm(a), nm(b)))
    for t, (node, neg) in enumerate(circ["outs"]):
        lines.append("out%d = %s%s" % (t, "NOT " if neg else "", nm(node)))
    return "\n".join(lines) + "\n"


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
                out["lifted_ok"] = bool(ec.computes_offset(up, spec["n"] + 1, spec["c1"]))
                out["independent_ok"] = bool(check_circuit(
                    {"gates": up["gates"], "outs": up["outs"]}, spec["n"] + 1,
                    spec["c1"], spec["m"]))
            return out
    raise RuntimeError("no PySAT solver available: %r" % (last,))


def status_of(res):
    if res.get("sat") is True:
        ok = res.get("phases_ok") and res.get("lifted_ok") and res.get("independent_ok")
        return "sat_verified" if ok else "sat_BAD"
    if res.get("sat") is False:
        return "unsat_in_family"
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
        base = {"step": spec.get("label", label), "spec": spec, "limit": limit}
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
            base["status"] = status_of(base)
        results.append(base)
    return results


def best_gates(runs, label):
    """Fewest lifted gates among verified models of one step, or None."""
    g = [r["lifted_gates"] for r in runs.get(label, []) if r.get("status") == "sat_verified"]
    return min(g) if g else None


def verdicts(runs):
    """Frozen verdict rules of PLAN-SUM6-UB-2026-12-07.md."""
    every = [r for rs in runs.values() for r in rs]
    out = {}
    if any(r.get("status") == "sat_BAD" for r in every):
        out["bug"] = "BUG_UNVERIFIED_CIRCUIT"
    a3 = best_gates(runs, "A3")
    if a3 is None:
        out["control"] = "CONTROL_NOT_SAT"
    elif a3 < 11:
        out["control"] = "CONTRADICTS_SUM5_EQ_11"
    else:
        out["control"] = "CONTROL_OK"
    u1 = best_gates(runs, "U1")
    if u1 is None:
        out["f51"] = "F51_NOT_FOUND"
    elif u1 <= 11:
        out["f51"] = "CONFLICT_F51_LE_11"
    else:
        out["f51"] = "F51_LE_12"
    s = [x for x in (best_gates(runs, "U2"), best_gates(runs, "U3")) if x is not None]
    if not s:
        out["sum6"] = "SUM6_NOT_IMPROVED"
    elif min(s) <= 13:
        out["sum6"] = "CONFLICT_SUM6_LE_13"
    elif min(s) == 14:
        out["sum6"] = "SUM6_LE_14"
    else:
        out["sum6"] = "SUM6_LE_15"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--first-limit", type=int, default=7200)
    ap.add_argument("--main-limit", type=int, default=21600)
    ap.add_argument("--solvers", default="cadical195,glucose4")
    args = ap.parse_args(argv)
    if args.one:
        print(json.dumps(solve_one(json.loads(args.one))))
        return 0
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-sum6ub.json")
    st = {"job": "sum6-ub-v1",
          "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "runs": {}}
    solvers = [x for x in args.solvers.split(",") if x]

    def save():
        with open(path, "w") as fh:
            json.dump(st, fh, indent=1)

    def go(specs, limit):
        rs = run_many("batch", specs, limit)
        for r in rs:
            st["runs"].setdefault(r["step"], []).append(r)
            short = dict((a, b) for a, b in r.items() if a not in ("cprime", "lifted"))
            print(json.dumps(short), flush=True)
            if r.get("status") == "sat_verified":
                tag = "%s-%s" % (r["step"], r.get("solver", "x"))
                with open(os.path.join(args.out_dir, "circuit-%s.json" % tag), "w") as fh:
                    json.dump({"step": r["step"], "spec": r["spec"], "cprime": r["cprime"],
                               "lifted": r["lifted"]}, fh, indent=1)
                with open(os.path.join(args.out_dir, "circuit-%s.txt" % tag), "w") as fh:
                    fh.write(netlist(r["lifted"]))
        save()

    save()
    go([make_spec("A3", solvers[0])] + [make_spec("U1", s) for s in solvers],
       args.first_limit)
    go([make_spec("U2", s) for s in solvers] + [make_spec("U3", s) for s in solvers],
       args.main_limit)
    st["verdicts"] = verdicts(st["runs"])
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    v = st["verdicts"]
    print("VERDICT %s" % " ".join("%s=%s" % (a, v[a]) for a in sorted(v)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
