# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job caseb-v1: is there a 14-gate SUM_6 circuit of the "Case B" shape?

Plan and frozen predictions: PLAN-CASEB-2026-12-10.md. Theory:
THEORY-SUM6-CASEB-2026-12-10.md. A 14-gate circuit for SUM_6 (the binary
count of six bits) has an input x read by exactly two gates; either both are
XOR-type (Case A, the family of job sum6-ub) or one is AND-type (Case B).
casebcore.CaseB(n, k, m) encodes the Case B family: a model lifts to a
circuit of at most k + 2 gates for the count of n + 1 bits.

Every model found is lifted and checked on every row twice: by
casebcore.computes_offset and by check_circuit below, which shares no code
with casebcore. A found circuit proves an UPPER bound by itself. "UNSAT"
says only that the encoded family is empty; turning that into a statement
about all circuits needs the hand lemmas of the theory file.

Steps (each solve runs in a child process killed at its time limit):
  T1  CaseB(2,2,2)   control, must be UNSAT (SUM_3 needs 5 gates).
  T2  CaseB(2,3,2)   control, must be SAT: the full adder.
  T3  CaseB(3,6,3)   control, must be UNSAT (SUM_4 needs 9 gates).
  T4  CaseB(4,10,3)  control, must be SAT: a 12-gate SUM_5 (two full adders
                     and a half adder) has this shape.
  T5  CaseB(4,9,3)   control, must be UNSAT (SUM_5 needs 11 gates and a
                     model would contain a SUM_4 circuit of 8 gates).
  M   CaseB(5,12,3) with leaf_xor and leaf_fanout = 2: the question
                     (two solvers).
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

FALLBACK = ("cadical195", "cadical153", "glucose4", "minisat22")
CODE_FILES = ("casebcore.py", "job_caseb.py", "test_casebcore.py", "test_caseb.py")

# label: (n, k, m, leaf restrictions, expected answer or None)
STEPS = {
    "T1": (2, 2, 2, False, "unsat"),
    "T2": (2, 3, 2, False, "sat"),
    "T3": (3, 6, 3, False, "unsat"),
    "T4": (4, 10, 3, False, "sat"),
    "T5": (4, 9, 3, False, "unsat"),
    "M": (5, 12, 3, True, None),
}
CONTROLS = ("T1", "T2", "T3", "T4", "T5")


def make_spec(label, solver):
    n, k, m, leaf, _ = STEPS[label]
    return {"label": label, "n": n, "k": k, "m": m, "c1": 1, "c2": 0,
            "leaf": leaf, "solver": solver}


def build(spec):
    return cb.CaseB(spec["n"], spec["k"], spec["m"], spec["c1"], spec["c2"],
                    leaf_xor=bool(spec["leaf"]),
                    leaf_fanout=2 if spec["leaf"] else None)


def check_circuit(circ, k, c, m=3):
    """Independent check (no casebcore code): circ has k inputs, gates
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
    names = {(0, 0, 0, 1): "AND", (0, 1, 1, 0): "XOR", (0, 1, 1, 1): "OR",
             (1, 0, 0, 1): "XNOR"}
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
    e = build(spec)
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
                up = cb.lift(dec)
                out["d"] = dec
                out["lifted"] = up
                out["lifted_gates"] = len(up["gates"])
                out["leaf"] = cb.leaf_report(dec)
                out["phases_ok"] = bool(cb.phases_ok(dec, spec["c1"], spec["c2"]))
                out["lifted_ok"] = bool(cb.computes_offset(up, spec["n"] + 1, spec["c2"]))
                out["independent_ok"] = bool(check_circuit(
                    {"gates": up["gates"], "outs": up["outs"]}, spec["n"] + 1,
                    spec["c2"], spec["m"]))
            return out
    raise RuntimeError("no PySAT solver available: %r" % (last,))


def status_of(res):
    if res.get("sat") is True:
        ok = res.get("phases_ok") and res.get("lifted_ok") and res.get("independent_ok")
        return "sat_verified" if ok else "sat_BAD"
    if res.get("sat") is False:
        return "unsat_in_family"
    return res.get("status", "error")


def run_many(specs, limit):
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
        base = {"step": spec["label"], "spec": spec, "limit": limit}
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


def control_state(label, rs):
    """OK, FAILED, BUG or INCONCLUSIVE for one control step."""
    expect = STEPS[label][4]
    sts = [r.get("status") for r in rs]
    if "sat_BAD" in sts:
        return "BUG"
    if expect == "sat":
        if "sat_verified" in sts:
            return "OK"
        if "unsat_in_family" in sts:
            return "FAILED"
        return "INCONCLUSIVE"
    if "sat_verified" in sts:
        return "FAILED"
    if "unsat_in_family" in sts:
        return "OK"
    return "INCONCLUSIVE"


def verdicts(runs):
    """Frozen verdict rules of PLAN-CASEB-2026-12-10.md."""
    every = [r for rs in runs.values() for r in rs]
    out = {}
    if any(r.get("status") == "sat_BAD" for r in every):
        out["bug"] = "BUG_UNVERIFIED_CIRCUIT"
    states = dict((c, control_state(c, runs.get(c, []))) for c in CONTROLS)
    bad = [c for c in CONTROLS if states[c] in ("FAILED", "BUG")]
    unknown = [c for c in CONTROLS if states[c] == "INCONCLUSIVE"]
    if bad:
        out["control"] = "CONTROL_FAILED_" + "_".join(bad)
    elif unknown:
        out["control"] = "CONTROL_INCONCLUSIVE_" + "_".join(unknown)
    else:
        out["control"] = "CONTROL_OK"
    sts = [r.get("status") for r in runs.get("M", [])]
    g = best_gates(runs, "M")
    if g is not None and "unsat_in_family" in sts:
        out["caseb"] = "CONFLICT_SOLVERS_DISAGREE"
    elif g is not None and g <= 13:
        out["caseb"] = "CONFLICT_SUM6_LE_13"
    elif g is not None:
        out["caseb"] = "SUM6_LE_14"
    elif "unsat_in_family" in sts:
        if out["control"] == "CONTROL_OK":
            out["caseb"] = "CASEB_EMPTY"
        else:
            out["caseb"] = "CASEB_EMPTY_BUT_CONTROLS_NOT_OK"
    else:
        out["caseb"] = "CASEB_OPEN"
    return out


def code_hashes():
    out = {}
    for name in CODE_FILES:
        path = os.path.join(HERE, name)
        try:
            with open(path, "rb") as fh:
                out[name] = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            out[name] = None
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--small-limit", type=int, default=900)
    ap.add_argument("--control-limit", type=int, default=6000)
    ap.add_argument("--main-limit", type=int, default=33000)
    ap.add_argument("--solvers", default="cadical195,glucose4")
    args = ap.parse_args(argv)
    if args.one:
        print(json.dumps(solve_one(json.loads(args.one))))
        return 0
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-caseb.json")
    st = {"job": "caseb-v1", "code_sha256": code_hashes(),
          "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "runs": {}}
    solvers = [x for x in args.solvers.split(",") if x]
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)

    def save():
        with open(path, "w") as fh:
            json.dump(st, fh, indent=1)

    def go(specs, limit):
        rs = run_many(specs, limit)
        for r in rs:
            st["runs"].setdefault(r["step"], []).append(r)
            short = dict((a, b) for a, b in r.items() if a not in ("d", "lifted"))
            print(json.dumps(short), flush=True)
            if r.get("status") == "sat_verified":
                tag = "%s-%s" % (r["step"], r.get("solver", "x"))
                with open(os.path.join(args.out_dir, "circuit-%s.json" % tag), "w") as fh:
                    json.dump({"step": r["step"], "spec": r["spec"], "d": r["d"],
                               "lifted": r["lifted"]}, fh, indent=1)
                with open(os.path.join(args.out_dir, "circuit-%s.txt" % tag), "w") as fh:
                    fh.write(netlist(r["lifted"]))
        save()

    save()
    go([make_spec(x, solvers[0]) for x in ("T1", "T2", "T3")], args.small_limit)
    go([make_spec(x, solvers[0]) for x in ("T4", "T5")], args.control_limit)
    go([make_spec("M", s) for s in solvers], args.main_limit)
    st["verdicts"] = verdicts(st["runs"])
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    v = st["verdicts"]
    print("VERDICT %s" % " ".join("%s=%s" % (a, v[a]) for a in sorted(v)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
