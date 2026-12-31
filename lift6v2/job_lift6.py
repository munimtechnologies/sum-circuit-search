# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job lift6-v2 (PLAN-LIFT6V2-2026-12-31.md): test the hand steps of the proof
that size(SUM_6) >= 14 (Lemma 6 + Section 6) on real 11-gate SUM_5 circuits,
one offset below the proof (c = 0 instead of c = 1).

lift6-v1 ran cleanly but its unrestricted SAT search found no circuit in 30
minutes (verdict NO_CIRCUITS). v2 changes only where the circuits come from:
  seed     the classic 11-gate SUM_5 circuit (seeds_lift6.SEED), checked on all rows;
  renamed  its 119 other input renamings (exercise Section 6's renaming and
           reordering on different labellings);
  pP       enc2 + PySAT completions with the seed's first P gates fixed
           (P = 8, 7, 6, 5, 4, 3), every model blocked, so circuits differ.
The checks (lift6.py, unchanged from v1) and the verdict order are as in v1.
Unlike v1, a failed unit test does not stop the run (the verdict is still
TOOLS_FAILED), so a failure can be diagnosed from the output.
Standard library only (PySAT is used by the search subprocess)."""
import argparse
import hashlib
import itertools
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
BATCHES = [  # (label, prefix, max_models, minutes)
    ("p8", 8, 100, 5),
    ("p7", 7, 150, 8),
    ("p6", 6, 150, 10),
    ("p5", 5, 150, 12),
    ("p4", 4, 150, 15),
    ("p3", 3, 150, 15),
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


def run_batch(b, work, py, seed_path):
    label, prefix, mx, minutes = b
    out = os.path.join(work, "models-%s.jsonl" % label)
    if os.path.exists(out):
        os.remove(out)
    cmd = [py, os.path.join(HERE, "search_lift6.py"), "--out", out, "--label", label,
           "--max-models", str(mx), "--seed", seed_path, "--prefix", str(prefix)]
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
    exhausted = "exhausted=True" in tail
    print("BATCH label=%s prefix=%d status=%s found=%d exhausted=%s seconds=%.0f" %
          (label, prefix, status, found, exhausted, time.time() - t0), flush=True)
    return {"label": label, "prefix": prefix, "max_models": mx, "minutes": minutes,
            "status": status, "found": found, "exhausted": exhausted,
            "seconds": round(time.time() - t0, 1), "tail": tail[-400:]}


def load_models(work, batches):
    out = []
    for b in batches:
        path = os.path.join(work, "models-%s.jsonl" % b[0])
        if not os.path.exists(path):
            continue
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue          # a line cut by the time limit
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/out")
    ap.add_argument("--work-dir", default="/tmp/lift6")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--quick", action="store_true", help="tiny batches, for a smoke run")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    os.makedirs(a.work_dir, exist_ok=True)
    res = {"job": "lift6-v2", "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "what": "Lemma 6 + Section 6 of PROOF-SUM6-GE14-2026-12-31.md tested on real 11-gate "
                   "SUM_5 circuits (offset c = 0): a seed circuit, its input renamings, and SAT "
                   "completions of its prefixes. Made with AI agents working in MV2's name "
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

    # 2. unit tests (recorded; they do not stop the run)
    t = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_lift6"], cwd=HERE,
                       capture_output=True, text=True)
    tests_ok = t.returncode == 0
    res["tests"] = {"ok": tests_ok, "returncode": t.returncode, "tail": t.stderr[-4000:]}
    print("TESTS ok=%s" % tests_ok, flush=True)
    if not pins_ok:
        res["summary"] = {"verdict": "TOOLS_FAILED", "pins_ok": False, "tests_ok": tests_ok}
        with open(os.path.join(a.out_dir, "results-lift6.json"), "w") as fh:
            json.dump(res, fh, indent=1, sort_keys=True)
        print("VERDICT verdict=TOOLS_FAILED (pins)", flush=True)
        return 0

    import enc_ext2 as e2
    import lift6 as L
    import seeds_lift6 as S

    # 3. circuits: seed, renamings, SAT completions of seed prefixes
    seed = S.SEED
    res["seed"] = {"text": L.fmt(seed), "computes_sum5": L.computes(seed, 0),
                   "gates": len(seed["gates"])}
    print("SEED computes_sum5=%s gates=%d" % (res["seed"]["computes_sum5"], len(seed["gates"])),
          flush=True)
    seed_path = os.path.join(a.work_dir, "seed.json")
    with open(seed_path, "w") as fh:
        json.dump(seed, fh)
    cands = [dict(seed, batch="seed")]
    for perm in itertools.permutations(range(seed["n"])):
        if list(perm) == list(range(seed["n"])):
            continue
        c = S.rename_inputs(seed, list(perm))
        c["batch"] = "renamed"
        cands.append(c)
    batches = BATCHES
    if a.quick:
        batches = [(lbl, p, 3, 2) for (lbl, p, _m, _t) in BATCHES[:2]]
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        res["batches"] = list(ex.map(lambda b: run_batch(b, a.work_dir, sys.executable,
                                                         seed_path), batches))
    cands += load_models(a.work_dir, batches)
    seen, circs = set(), []
    for c in cands:
        k = json.dumps([c["gates"], c["outs"]])
        if k in seen:
            continue
        seen.add(k)
        circs.append(c)
    by_batch = {}
    for c in circs:
        by_batch[c.get("batch")] = by_batch.get(c.get("batch"), 0) + 1
    print("CIRCUITS distinct=%d by_batch=%s" % (len(circs), json.dumps(by_batch, sort_keys=True)),
          flush=True)

    # 4. checks (as in v1)
    E = e2.Ext2(4, 9, 3, 0, 1)
    per, facts_fail, lifts_fail = [], [], []
    n_lifts = n_lifts_ok = n_raw_bad = 0
    classes, classes_sat = {}, {}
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
            if c.get("batch") not in ("seed", "renamed"):
                classes_sat.setdefault(k, []).append(idx)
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
    sat_n = sum(n_ for b_, n_ in by_batch.items() if b_ not in ("seed", "renamed"))
    res["summary"] = {
        "verdict": v, "circuits": len(circs), "circuits_by_batch": by_batch,
        "sat_circuits": sat_n, "classes": len(classes), "classes_sat": len(classes_sat),
        "lifts": n_lifts, "lifts_ok": n_lifts_ok, "facts_failed": len(facts_fail),
        "lifts_failed": len(lifts_fail),
        "lifts_needing_reorder": sum(1 for r in per for l in r["lifts"] if l.get("swaps")),
        "max_swaps": max([l.get("swaps", 0) for r in per for l in r["lifts"]] or [0]),
        "raw_lifts_violating_ext2": n_raw_bad,
        "fanout2_inputs_histogram": dict((str(k), fan2.count(k)) for k in sorted(set(fan2))),
        "seed_ok": res["seed"]["computes_sum5"],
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
    print("VERDICT verdict=%s circuits=%d sat_circuits=%d classes=%d lifts=%d lifts_ok=%d" %
          (v, len(circs), sat_n, len(classes), n_lifts, n_lifts_ok), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
