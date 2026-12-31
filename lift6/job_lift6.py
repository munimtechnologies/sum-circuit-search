# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job lift6-v1 (PLAN-LIFT6-2026-12-31.md): test the hand steps of the proof
that size(SUM_6) >= 14 (Lemma 6 + Section 6) on every 11-gate SUM_5 circuit
the search finds, one offset below the proof (c = 0 instead of c = 1).

Steps: check the fetched code against its pins; run the unit tests; search for
11-gate SUM_5 circuits with enc2 (several batches, each a subprocess with a
time limit); for every circuit, measure the claims of Lemma 1(b), Fact A,
Lemma 4 and Lemma 6 Steps 1-3, and at every input of fan-out 2 build (C', Phi)
by Step 4, normalise it by Section 6 and check every clause of
Ext2(4, 9, 3, 0, 1); run two controls that must fail; write results-lift6.json.
Standard library only (PySAT is used by the search subprocess)."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

PINS = {   # SHA-256 of the files at tag v0.2.22, as recorded by cert14-v1
    "brute.py": "5ccf1f202264ae46df7bead0c64484bb3d56e79d59ac44a7ad403ee087285a81",
    "enc2.py": "52357e7c3b1bb9f47379d8d8cf43673eaef737e55fa0a89df7ac7481212a0105",
    "enc_ext2.py": "26a19d08a565c84f633129ccc0752068c31a1b4a4a7f7983f0ba0c0de9f498e0",
}
BATCHES = [  # (label, first_type or -1, max_models, minutes)
    ("free", -1, 200, 30),
    ("first_AND", 0, 40, 7),
    ("first_A_NB", 1, 40, 7),
    ("first_NA_B", 2, 40, 7),
    ("first_XOR", 3, 40, 7),
    ("first_OR", 4, 40, 7),
]


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def verdict(pins_ok, tests_ok, n_circuits, controls_ok, facts_fail, lifts_fail):
    """Frozen order: TOOLS_FAILED > NO_CIRCUITS > CONTROL_FAILED > GAP_FOUND >
    LIFT_CONFIRMED."""
    if not (pins_ok and tests_ok):
        return "TOOLS_FAILED"
    if n_circuits == 0:
        return "NO_CIRCUITS"
    if not controls_ok:
        return "CONTROL_FAILED"
    if facts_fail or lifts_fail:
        return "GAP_FOUND"
    return "LIFT_CONFIRMED"


def run_batch(b, work, py):
    label, ft, mx, minutes = b
    out = os.path.join(work, "models-%s.jsonl" % label)
    if os.path.exists(out):
        os.remove(out)
    cmd = [py, os.path.join(HERE, "search_lift6.py"), "--out", out, "--label", label,
           "--max-models", str(mx), "--first-type", str(ft)]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, timeout=minutes * 60)
        status, tail = "exit_%d" % p.returncode, (p.stdout[-600:] + p.stderr[-600:])
    except subprocess.TimeoutExpired as exc:
        status = "time_limit"
        so = exc.stdout or ""
        tail = so[-600:] if isinstance(so, str) else so.decode("utf-8", "replace")[-600:]
    found = 0
    if os.path.exists(out):
        with open(out) as fh:
            found = sum(1 for line in fh if line.strip())
    print("BATCH label=%s status=%s found=%d seconds=%.0f" %
          (label, status, found, time.time() - t0), flush=True)
    return {"label": label, "first_type": ft, "max_models": mx, "minutes": minutes,
            "status": status, "found": found, "seconds": round(time.time() - t0, 1),
            "tail": tail[-400:]}


def load_models(work):
    seen, circs = set(), []
    for b in BATCHES:
        path = os.path.join(work, "models-%s.jsonl" % b[0])
        if not os.path.exists(path):
            continue
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    c = json.loads(line)
                except ValueError:
                    continue          # a line cut by the time limit
                k = json.dumps([c["gates"], c["outs"]])
                if k in seen:
                    continue
                seen.add(k)
                circs.append(c)
    return circs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/out")
    ap.add_argument("--work-dir", default="/tmp/lift6")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--quick", action="store_true", help="tiny batches, for a smoke run")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    os.makedirs(a.work_dir, exist_ok=True)
    res = {"job": "lift6-v1", "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "what": "Lemma 6 + Section 6 of PROOF-SUM6-GE14-2026-12-31.md tested on real 11-gate "
                   "SUM_5 circuits (offset c = 0). Made with AI agents working in MV2's name "
                   "(MV2, Munim, Inc.)."}

    # 1. pins
    got = dict((f, sha(os.path.join(HERE, f)) if os.path.exists(os.path.join(HERE, f)) else None)
               for f in PINS)
    pins_ok = all(got[f] == PINS[f] for f in PINS)
    res["pins"] = {"wanted": PINS, "got": got, "ok": pins_ok}
    res["code_sha256"] = dict((f, sha(os.path.join(HERE, f))) for f in sorted(os.listdir(HERE))
                              if f.endswith((".py", ".md", ".json")) and
                              os.path.isfile(os.path.join(HERE, f)))
    print("PIN ok=%s" % pins_ok, flush=True)

    # 2. unit tests
    t = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_lift6"], cwd=HERE,
                       capture_output=True, text=True)
    tests_ok = t.returncode == 0
    res["tests"] = {"ok": tests_ok, "returncode": t.returncode, "tail": t.stderr[-3000:]}
    print("TESTS ok=%s" % tests_ok, flush=True)

    import enc_ext2 as e2
    import lift6 as L

    # 3. search
    batches = BATCHES
    if a.quick:
        batches = [(lbl, ft, 3, 3) for (lbl, ft, _m, _t) in BATCHES[:2]]
    if pins_ok and tests_ok:
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            res["batches"] = list(ex.map(lambda b: run_batch(b, a.work_dir, sys.executable),
                                         batches))
    else:
        res["batches"] = []
    circs = load_models(a.work_dir)
    print("CIRCUITS distinct=%d" % len(circs), flush=True)

    # 4. checks
    E = e2.Ext2(4, 9, 3, 0, 1)
    per, facts_fail, lifts_fail = [], [], []
    n_lifts = n_lifts_ok = n_raw_bad = 0
    classes = {}
    first_ok_dec = None
    for idx, c in enumerate(circs):
        rec = {"i": idx, "batch": c.get("batch"), "text": L.fmt(c)}
        rec["size_ok"] = len(c["gates"]) == 11
        rec["computes_sum5"] = L.computes(c, 0)
        f = L.lemma_facts(c)
        rec["facts"] = {"fanout": f["fanout"], "fanout_in_1_2": f["fanout_in_1_2"],
                        "has_fanout2": f["has_fanout2"], "all_used": f["all_used"],
                        "outputs_are_gates": f["outputs_are_gates"],
                        "readers_xor": dict((str(k), v) for k, v in f["readers_xor"].items()),
                        "step3": dict((str(k), v) for k, v in f["step3"].items())}
        bad = [k for k in ("fanout_in_1_2", "has_fanout2", "all_used", "outputs_are_gates")
               if not f[k]]
        bad += ["readers_xor@%d" % x for x, v in f["readers_xor"].items() if not v]
        bad += ["step3@%d" % x for x, v in f["step3"].items() if not v]
        if not (rec["size_ok"] and rec["computes_sum5"]):
            bad.append("not_an_11_gate_sum5_circuit")
        rec["facts_failed"] = bad
        if bad:
            facts_fail.append({"i": idx, "failed": bad, "text": rec["text"]})
        rec["lifts"] = []
        for x in f["fanout2_inputs"]:
            n_lifts += 1
            lr = {"x": x}
            try:
                dec = L.lift(c, x)
                lr["phases_raw"] = e2.phases_ok(dec, 0, 1)
                raw_bad = E.unsatisfied(E.assignment(dec))
                lr["raw_unsatisfied"] = len(raw_bad)
                if raw_bad:
                    n_raw_bad += 1
                nd, swaps = L.normalise(dec)
                lr["swaps"] = swaps
                lr["phases"] = e2.phases_ok(nd, 0, 1)
                lr["first_pair"] = L.first_pair_ok(nd)
                lr["colex"] = L.colex_ok(nd)
                lr["sources"] = e2.sources(nd)
                ub = E.unsatisfied(E.assignment(nd))
                lr["unsatisfied"] = len(ub)
                lr["unsatisfied_first"] = ub[:5]
                lr["ok"] = (not ub) and lr["phases"] and len(nd["gates"]) == 9
                if lr["ok"] and first_ok_dec is None:
                    first_ok_dec = nd
            except L.LiftError as exc:
                lr["ok"] = False
                lr["error"] = str(exc)
            if lr["ok"]:
                n_lifts_ok += 1
            else:
                lifts_fail.append({"i": idx, "x": x, "detail": lr, "text": rec["text"]})
            rec["lifts"].append(lr)
        try:
            k = json.dumps(L.canon(c))
            classes.setdefault(k, []).append(idx)
        except Exception as exc:  # canon is only for counting
            rec["canon_error"] = repr(exc)
        per.append(rec)
    print("CHECKS circuits=%d lifts=%d lifts_ok=%d facts_fail=%d lifts_fail=%d raw_bad=%d "
          "classes=%d" % (len(circs), n_lifts, n_lifts_ok, len(facts_fail), len(lifts_fail),
                          n_raw_bad, len(classes)), flush=True)

    # 5. controls (must be rejected)
    controls = {"available": first_ok_dec is not None}
    if first_ok_dec is not None:
        E0 = e2.Ext2(4, 9, 3, 0, 0)
        E1 = e2.Ext2(4, 9, 3, 0, 1, max_sources=1)
        controls["wrong_targets_unsatisfied"] = len(E0.unsatisfied(E0.assignment(first_ok_dec)))
        controls["one_source_unsatisfied"] = len(E1.unsatisfied(E1.assignment(first_ok_dec)))
        controls["ok"] = (controls["wrong_targets_unsatisfied"] > 0 and
                          controls["one_source_unsatisfied"] > 0)
        controls["dec"] = first_ok_dec
    else:
        controls["ok"] = not circs     # nothing to control without a lift
    print("CONTROLS ok=%s" % controls["ok"], flush=True)

    v = verdict(pins_ok, tests_ok, len(circs), controls["ok"], facts_fail, lifts_fail)
    fan2 = [len(r["lifts"]) for r in per]
    res["summary"] = {
        "verdict": v, "circuits": len(circs), "classes": len(classes), "lifts": n_lifts,
        "lifts_ok": n_lifts_ok, "facts_failed": len(facts_fail), "lifts_failed": len(lifts_fail),
        "lifts_needing_reorder": sum(1 for r in per for l in r["lifts"] if l.get("swaps")),
        "raw_lifts_violating_ext2": n_raw_bad,
        "fanout2_inputs_histogram": dict((str(k), fan2.count(k)) for k in sorted(set(fan2))),
        "controls_ok": controls["ok"], "pins_ok": pins_ok, "tests_ok": tests_ok,
        "ext2": {"vars": E.nv, "clauses": len(E.clauses), "args": [4, 9, 3, 0, 1]},
    }
    res["controls"] = controls
    res["facts_failures"] = facts_fail[:50]
    res["lift_failures"] = lifts_fail[:50]
    res["class_sizes"] = sorted((len(v_) for v_ in classes.values()), reverse=True)
    res["class_representatives"] = [per[v_[0]]["text"] for v_ in classes.values()][:200]
    res["circuits"] = per
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(a.out_dir, "results-lift6.json"), "w") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
    print("SUMMARY " + json.dumps(res["summary"], sort_keys=True), flush=True)
    print("VERDICT verdict=%s circuits=%d classes=%d lifts=%d lifts_ok=%d" %
          (v, len(circs), len(classes), n_lifts, n_lifts_ok), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
