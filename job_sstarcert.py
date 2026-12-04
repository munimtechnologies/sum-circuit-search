# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Certify the potential behind "mu* = 7" for layered s* circuits (job sstar-cert-v1).

See PLAN-SSTARCERT-2026-12-04.md and GRADE-SSTAR-2026-12-04.md. Search 4 found,
for the 9 classes of 2-wire carry codes, the fewest gates cost(C -> C') of one
layer of a circuit for s* = (0,0,0,0,1,1,2,2,...). The potential

    phi(A0) = phi(A1) = phi(A2) = 0,  phi(J0) = phi(J1) = phi(J2) = 1,
    phi(U0) = phi(U1) = phi(U2) = 2

satisfies cost(C -> C') >= 7 + phi(C') - phi(C) on all 81 pairs, which proves
mu* >= 7. That rests on 81 UNSAT answers from one solver run. This job asks,
for every pair, "is there a layer C -> C' with at most s = 6 + phi(C') - phi(C)
gates?" and, for each UNSAT answer, checks a binary LRAT proof with cake_lpr
(verified in CakeML/HOL4). Two CNF encoders: stagecore.encode_relation
(all_used=False, "at most s") and the independent enc2.encode.

Order: (1) tool controls, (2) SAT controls: the 9 hand-built layers'
exact sizes must be satisfiable and decode to correct layers, (3) the 81
stagecore UNSAT instances, smallest s first, (4) the 81 enc2 instances.

Code it imports (stagecore.py, enc2.py, job_cert.py, brute.py) is downloaded
unchanged from the repository at a pinned commit by fetch_pinned.py.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import job_cert as jc   # noqa: E402  (build_tools, run_solver, run_checker, controls, ...)
import stagecore as sc  # noqa: E402
import enc2             # noqa: E402

PHI = {"A0": 0, "A1": 0, "A2": 0, "J0": 1, "J1": 1, "J2": 1, "U0": 2, "U1": 2, "U2": 2}

# Search 4's table (sstar-stage-search-v1, results.json "matrix"), rows and
# columns in the order of stagecore.carry_codes(2). A number is the exact
# minimum; ">=8" means no circuit of size <= 7 and the size-8 step timed out.
ORDER = ["J0", "A1", "A0", "J1", "J2", "U0", "U1", "A2", "U2"]
SEARCH4 = [
    [8, 6, 8, 7, 8, 8, 8, 8, 8],
    [">=8", 7, ">=8", 8, 9, 9, 9, 9, 9],
    [9, 7, ">=8", 8, 9, 9, 9, 9, 9],
    [8, 6, 8, 7, 8, 8, 8, 8, 8],
    [8, 6, 8, 7, 8, 8, 8, 8, 8],
    [7, 5, 7, 6, 7, 7, 7, 7, 7],
    [7, 6, 7, 6, 7, 7, 8, 7, 7],
    [9, 7, 9, 8, 9, 9, 9, 9, 9],
    [7, 5, 7, 6, 7, 7, 7, 7, 7],
]

# The 9 hand-built layers of THEORY-SSTAR.md (verified by sstar-hand-layers-v1):
# exact size 7 + phi(out) - phi(in) on {A1, J1, U0}. SAT expected at that size.
HAND = ["A1", "J1", "U0"]

STAGECORE_LIMIT = 2400   # seconds per solver call
ENC2_LIMIT = 1200
SAT_LIMIT = 600


def search4_lower(label_from, label_to):
    v = SEARCH4[ORDER.index(label_from)][ORDER.index(label_to)]
    return int(v[2:]) if isinstance(v, str) else v


def classes():
    """[(label, table)] for the 9 classes of 2-wire carry codes."""
    cl, total = sc.carry_codes(2)
    out = [(sc.label(t), tuple(t)) for t in cl]
    return out, total


def items():
    """The 81 instances: layer C -> C' with at most s = 6 + phi(C') - phi(C)
    gates (UNSAT expected), sorted by s, then by search-4 order."""
    cl, _total = classes()
    res = []
    for lr, tr in cl:
        for lc, tc in cl:
            res.append({"from": lr, "to": lc, "cin": list(tr), "cout": list(tc),
                        "s": 6 + PHI[lc] - PHI[lr]})
    res.sort(key=lambda it: (it["s"], ORDER.index(it["from"]), ORDER.index(it["to"])))
    return res


def sat_controls():
    cl, _total = classes()
    tab = dict(cl)
    res = []
    for a in HAND:
        for b in HAND:
            res.append({"from": a, "to": b, "cin": list(tab[a]), "cout": list(tab[b]),
                        "s": 7 + PHI[b] - PHI[a]})
    return res


def relation(it):
    return sc.stage_relation((2, tuple(it["cin"])), (2, tuple(it["cout"])), 1)


def build_cnf(it, enc_name):
    n, m, rows = relation(it)
    s = it["s"]
    if enc_name == "stagecore":
        e = sc.encode_relation(n, m, rows, s, all_used=False)
        return n, m, rows, e.nvars, e.clauses, (lambda model: sc.decode(e, model))
    F = enc2.encode(n, m, rows, s)
    return n, m, rows, F.nvars, F.clauses, (lambda model: enc2.decode(F, model))


def run_one(it, expect, enc_name, limit, cad, cake, extra, work, cnf_out, binary=True):
    n, m, rows, nvars, clauses, dec = build_cnf(it, enc_name)
    tag = "%s_%s_%d_%s" % (it["from"], it["to"], it["s"], enc_name)
    cnf = os.path.join(work, tag + ".cnf")
    with open(cnf, "w") as fh:
        fh.write(jc.dimacs(nvars, clauses))
    rec = {"from": it["from"], "to": it["to"], "s": it["s"], "expect": expect,
           "encoder": enc_name, "rows": len(rows), "vars": nvars, "clauses": len(clauses),
           "cnf_sha256": jc.sha256_file(cnf), "limit": limit}
    if os.path.getsize(cnf) < 1500000:
        with open(cnf) as src, open(os.path.join(cnf_out, tag + ".cnf"), "w") as dst:
            dst.write(src.read())
    proof = os.path.join(work, tag + ".lrat")
    r = jc.run_solver(cad, extra, cnf, proof, limit, os.path.join(work, tag + ".log"), binary)
    rec.update({k: v for k, v in r.items() if k != "model"})
    rec["binary_proof"] = binary
    if r["solver_status"] == "sat":
        circ = dec(r["model"])
        ok = sc.check_relation(n, m, rows, circ)
        rec["circuit"] = circ
        rec["status"] = "sat_verified" if ok else "sat_BAD"
    elif r["solver_status"] == "unsat":
        rec["proof_sha256"] = jc.sha256_file(proof)
        c = jc.run_checker(cake, cnf, proof, max(600, 3 * int(r["solve_seconds"])))
        rec.update(c)
        rec["status"] = {"verified": "unsat_certified", "rejected": "unsat_check_rejected",
                         "timeout": "unsat_check_timeout"}[c["check"]]
    else:
        rec["status"] = r["solver_status"]
    for p in (proof, cnf):
        if os.path.exists(p):
            os.remove(p)
    return rec


def summarize(records, sat_recs, controls):
    out = {"controls_ok": bool(controls.get("php_verified"))
           and controls.get("empty_proof_rejected") is True}
    out["sat_controls_verified"] = sum(1 for r in sat_recs if r.get("status") == "sat_verified")
    out["sat_controls_total"] = len(sat_recs)
    by = {}
    for r in records:
        by.setdefault((r["from"], r["to"]), {})[r["encoder"]] = r.get("status")
    pairs = [(it["from"], it["to"], it["s"]) for it in items()]
    cert_sc = [p for p in pairs if by.get(p[:2], {}).get("stagecore") == "unsat_certified"]
    cert_e2 = [p for p in pairs if by.get(p[:2], {}).get("enc2") == "unsat_certified"]
    either = [p for p in pairs if "unsat_certified" in by.get(p[:2], {}).values()]
    both = [p for p in pairs if by.get(p[:2], {}).get("stagecore") == "unsat_certified"
            and by.get(p[:2], {}).get("enc2") == "unsat_certified"]
    out["certified_stagecore"] = len(cert_sc)
    out["certified_enc2"] = len(cert_e2)
    out["certified_either"] = len(either)
    out["certified_both"] = len(both)
    out["sat_found"] = sorted("%s->%s@%d" % (r["from"], r["to"], r["s"]) for r in records
                              if r.get("status") in ("sat_verified", "sat_BAD"))
    out["check_rejected"] = sorted("%s->%s@%d %s" % (r["from"], r["to"], r["s"], r["encoder"])
                                   for r in records if r.get("status") == "unsat_check_rejected")
    out["uncertified"] = sorted("%s->%s@%d" % p for p in pairs if p not in either)
    out["potential_certified"] = len(either) == len(pairs) == 81 and not out["sat_found"]
    # Karp on certified lower bounds only (s + 1 where certified, 0 elsewhere).
    lb = {(p[0], p[1]): (p[2] + 1 if p in either else 0) for p in pairs}
    w = [[lb[(a, b)] for b in ORDER] for a in ORDER]
    mu = sc.min_mean_cycle(w)
    out["mu_star_certified_lower_bound"] = str(mu)
    by_s = {}
    for p in pairs:
        d = by_s.setdefault(str(p[2]), {"pairs": 0, "certified_either": 0})
        d["pairs"] += 1
        d["certified_either"] += 1 if p in either else 0
    out["by_s"] = by_s
    big = [r.get("proof_bytes", 0) for r in records
           if r["encoder"] == "stagecore" and r.get("status") == "unsat_certified"]
    out["largest_certified_stagecore_proof_bytes"] = max(big) if big else 0
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--tools-dir", default="/data/tools")
    ap.add_argument("--work-dir", default="/tmp/sstarcert")
    ap.add_argument("--budget-minutes", type=float, default=600)
    args = ap.parse_args(argv)
    t_start = time.time()
    deadline = t_start + 60 * args.budget_minutes
    os.makedirs(args.out_dir, exist_ok=True)
    cnf_out = os.path.join(args.out_dir, "cnf")
    os.makedirs(cnf_out, exist_ok=True)
    os.makedirs(args.work_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-sstarcert.json")
    cl, total = classes()
    res = {"cadical_tag": jc.CADICAL_TAG, "cake_commit": jc.CAKE_COMMIT, "phi": PHI,
           "classes": [{"label": l, "table": list(t)} for l, t in cl], "tables_total": total,
           "tools": {}, "sat_controls": [], "records": []}

    def save():
        with open(path, "w") as fh:
            json.dump(res, fh, indent=1)

    tools_dir = args.tools_dir if jc.writable(args.tools_dir) else "/tmp/tools"
    res["tools_dir"] = tools_dir
    cad, cake = jc.build_tools(tools_dir, res["tools"])
    save()
    if not cad or not cake:
        res["verdict"] = "TOOLS_FAILED"
        save()
        print("VERDICT TOOLS_FAILED")
        return 0
    extra = jc.probe_extra(cad, args.work_dir)
    res["solver_extra_flags"] = extra
    res["controls"] = jc.controls(cad, cake, extra, args.work_dir)
    binary = res["controls"]["binary"] is not False
    save()

    def limit_for(base):
        remaining = deadline - time.time()
        if remaining < 300:
            return None
        return int(min(base, max(60, (remaining - 300) / 4)))

    def attempt(it, expect, enc_name, base):
        lim = limit_for(base)
        if lim is None:
            return {"from": it["from"], "to": it["to"], "s": it["s"], "expect": expect,
                    "encoder": enc_name, "status": "skipped_budget"}
        try:
            return run_one(it, expect, enc_name, lim, cad, cake, extra, args.work_dir,
                           cnf_out, binary)
        except Exception as exc:          # report, never hide
            return {"from": it["from"], "to": it["to"], "s": it["s"], "expect": expect,
                    "encoder": enc_name, "status": "error", "error": repr(exc)[-1500:]}

    for it in sat_controls():
        rec = attempt(it, "sat", "stagecore", SAT_LIMIT)
        res["sat_controls"].append(rec)
        print(json.dumps({k: v for k, v in rec.items() if k != "circuit"}), flush=True)
        save()
    for enc_name, base in (("stagecore", STAGECORE_LIMIT), ("enc2", ENC2_LIMIT)):
        for it in items():
            rec = attempt(it, "unsat", enc_name, base)
            res["records"].append(rec)
            print(json.dumps({k: v for k, v in rec.items() if k != "circuit"}), flush=True)
            save()

    res["summary"] = summarize(res["records"], res["sat_controls"], res.get("controls", {}))
    res["minutes"] = round((time.time() - t_start) / 60, 1)
    save()
    print("SUMMARY " + json.dumps(res["summary"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
