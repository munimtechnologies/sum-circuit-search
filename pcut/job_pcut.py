# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job pcut-v1: do the rules P1-P5 of Corollary P12 close the open parts of
the search for a 14-gate circuit that counts six bits?

Plan and frozen predictions: PLAN-PCUT-2026-12-29.md (repo top level).

A paired re-run of cncdeep-v1 (GRADE-CNCDEEP-2026-12-23.md) with one change:
the clauses of pcut.PCut (P1-P5 on the lifted 14-gate circuit) are added to
the family's released encoding. Same parents, same procedure: march_cu
splits each parent sub-cube --depth levels deeper (on the instance with the
P clauses), every child is solved with a --limit second cap.

  controls  the four cncdeep-v1 controls WITHOUT P (P is a statement about
            14-gate SUM_6 circuits; the controls are smaller instances): the
            pipeline must still find the two SAT controls and close the two
            UNSAT ones.
  B         all 17 parents of CaseBX(5,12,3) cube (h=0, slot=0) that cncdeep-v1
            re-split (9 closed, 8 open there). Frozen verdict.
  A         the 6 parents of U2* cube f00-m000 that cncdeep-v1 sampled (1
            closed, 5 open there). Exploratory.

Every model is lifted and checked on every row by the family's two checkers
and by indep_check.check_sum (no shared code). A verified circuit would show
size(SUM_6) <= 14 by itself. UNSAT answers are CaDiCaL answers without proof
files: nothing here claims a family is empty.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cncdeep as cd  # noqa: E402
import cncpilot as cp  # noqa: E402
import indep_check as ic  # noqa: E402
import job_cncdeep as jd  # noqa: E402
import job_cncpilot as jp  # noqa: E402
import pcut  # noqa: E402

jd.CHILD = os.path.join(HERE, "pcut_child.py")  # children add the P clauses

PLAN_NAME = "PLAN-PCUT-2026-12-29.md"
PLAN_URL = ("https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/"
            "main/" + PLAN_NAME)
CODE_FILES = ("job_pcut.py", "pcut.py", "pcut_child.py", "indep_check.py",
              "test_pcut.py", "fetch_pcut.py", PLAN_NAME, "cncdeep.py", "job_cncdeep.py",
              "parents.json", "cncpilot.py", "job_cncpilot.py", "extcore.py", "u2star.py",
              "u2star2.py", "job_u2star.py", "job_u2star2.py", "casebcore.py",
              "casebcube.py", "job_caseb.py", "job_casebcube.py", "job_sum6ub.py",
              "build_march.py")
A_CUBES = (68, 210, 281, 289, 298, 335)  # cncdeep-v1's seeded sample (seed 20261216)
# cncdeep-v1 without P (GRADE-CNCDEEP-2026-12-23.md): state and cost in CPU s
BASE_B = {123: ("CLOSED", 578.74), 152: ("CLOSED", 361.66), 264: ("CLOSED", 692.47),
          274: ("CLOSED", 219.64), 289: ("CLOSED", 766.53), 290: ("CLOSED", 445.63),
          336: ("CLOSED", 192.62), 337: ("CLOSED", 333.19), 364: ("CLOSED", 838.50),
          46: ("OPEN", 2366.78), 111: ("OPEN", 2401.38), 421: ("OPEN", 1103.47),
          459: ("OPEN", 675.84), 650: ("OPEN", 2136.76), 670: ("OPEN", 3455.76),
          730: ("OPEN", 1486.83), 824: ("OPEN", 1142.03)}
BASE_A = {68: "OPEN", 210: "OPEN", 281: "OPEN", 289: "OPEN", 298: "CLOSED", 335: "OPEN"}


def sha_text(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def plan_status(wait_minutes, poll_seconds=300):
    """Hash of the local plan and whether main holds the same text. Polls
    main up to wait_minutes (the plan is committed after MV2 approves it)."""
    with open(os.path.join(HERE, PLAN_NAME), "rb") as fh:
        local = sha_text(fh.read())
    t_end = time.time() + 60.0 * wait_minutes
    last = None
    while True:
        try:
            with urllib.request.urlopen(PLAN_URL + "?t=%d" % int(time.time()),
                                        timeout=30) as r:
                remote = sha_text(r.read())
            last = remote
            if remote == local:
                return {"local_sha256": local, "public": True, "remote_sha256": remote,
                        "checked": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        except Exception as exc:  # not there yet (404) or no network
            last = "error: %r" % (exc,)
        if time.time() >= t_end:
            return {"local_sha256": local, "public": False, "remote": last,
                    "checked": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        print("PLAN_WAIT %s" % last, flush=True)
        time.sleep(poll_seconds)


def b_verdict(states, costs, budget_stop):
    closed = sum(1 for s in states.values() if s == "CLOSED")
    lost = sorted(c for c, s in states.items() if s != "CLOSED" and BASE_B[c][0] == "CLOSED")
    base_total = round(sum(v[1] for v in BASE_B.values()), 2)
    total = round(sum(costs.values()), 2)
    out = {"closed": closed, "parents": len(states), "baseline_closed": 9,
           "closed_by_p_only": sorted(c for c, s in states.items()
                                      if s == "CLOSED" and BASE_B[c][0] != "CLOSED"),
           "closed_without_p_only": lost, "cost_seconds": total,
           "baseline_cost_seconds": base_total,
           "cost_ratio": round(total / base_total, 4) if base_total else None}
    if any(s == "BUG" for s in states.values()):
        v = "BUG"
    elif any(s == "FOUND" for s in states.values()):
        v = "FOUND"
    elif budget_stop or len(states) < len(BASE_B) or any(
            s in ("UNFINISHED", "ERROR", "EMPTY") for s in states.values()):
        v = "INCOMPLETE"
    elif closed == len(BASE_B):
        v = "PCUT_CLOSES_ALL"
    elif closed >= 13:
        v = "PCUT_STRONG"
    elif closed >= 10:
        v = "PCUT_HELPS"
    else:
        v = "PCUT_NO_GAIN"
    out["verdict"] = v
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
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--work-dir", default="/tmp/pcut-work")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--depth", type=int, default=4)
    ap.add_argument("--march-limit", type=int, default=600)
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--control-limit", type=int, default=120)
    ap.add_argument("--budget-minutes", type=float, default=300.0)
    ap.add_argument("--plan-wait-minutes", type=float, default=120.0)
    ap.add_argument("--march", default=jp.MARCH)
    ap.add_argument("--targets", default="B,A")
    ap.add_argument("--skip-controls", action="store_true")
    args = ap.parse_args(argv)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-pcut.json")
    work = args.work_dir
    st = {"job": "pcut-v1", "code_sha256": code_hashes(), "machine": jp.machine(),
          "args": vars(args), "instances": {}, "controls": [], "targets": {}}
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    print("MACHINE %s" % json.dumps(st["machine"]), flush=True)

    def save():
        with open(path + ".tmp", "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(path + ".tmp", path)

    st["plan"] = plan_status(args.plan_wait_minutes)
    print("PLAN %s" % json.dumps(st["plan"], sort_keys=True), flush=True)
    t_start = time.time()
    deadline = t_start + 60.0 * args.budget_minutes
    st["started"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    P = jd.load_parents()
    specs = jd.specs_by_label()
    flags = {"sat_bad": [], "indep_fail": [], "p_violation": [], "found": []}

    def on_result(res, spec):
        print(json.dumps(cd.strip(res)), flush=True)
        up = res.get("lifted")
        if res.get("status") == "sat_BAD":
            flags["sat_bad"].append(res["step"])
        if up:
            if not res.get("indep_sum_ok"):
                flags["indep_fail"].append(res["step"])
            if spec.get("pcut") and res.get("indep_p_violations"):
                flags["p_violation"].append(res["step"])
            if spec.get("pcut") and res.get("status") in cp.FOUND and res.get("indep_sum_ok"):
                flags["found"].append(res["step"])
            base = os.path.join(args.out_dir, "circuit-%s" % res["step"])
            with open(base + ".json", "w") as fh:
                json.dump({"step": res["step"], "spec": spec, "result": res}, fh, indent=1)
            with open(base + ".txt", "w") as fh:
                fh.write(ic.netlist(up["gates"], up["outs"], up["n"]))

    def get(label, with_p):
        e, cl = jp.build(specs[label])
        text = cp.dimacs_text(e.nv, cl)
        h = hashlib.sha256(text.encode()).hexdigest()
        del text
        want = P["instances"][label]
        ok = h == want["cnf_sha256"] and e.nv == want["vars"] and len(cl) == want["clauses"]
        rec = {"vars": e.nv, "clauses": len(cl), "cnf_sha256": h, "matches_cncdeep": ok}
        nv = e.nv
        if with_p:
            fam = "cb" if specs[label]["family"] == "cb" else "ext"
            pc = pcut.PCut(e, fam)
            ptext = "\n".join(" ".join(map(str, c)) for c in pc.clauses)
            rec.update({"p_aux_vars": pc.nv - e.nv, "p_clauses": len(pc.clauses),
                        "p_sha256": hashlib.sha256(ptext.encode()).hexdigest()})
            cl = list(cl) + pc.clauses
            nv = pc.nv
        st["instances"][label] = rec
        print("INSTANCE %s %s" % (label, json.dumps(rec, sort_keys=True)), flush=True)
        save()
        return nv, cl, ok

    save()
    # ---- controls (no P) ----------------------------------------------------
    states = {}
    if not args.skip_controls:
        order = []
        for c in P["controls"]:
            if c["instance"] not in order:
                order.append(c["instance"])
        for inst in order:
            nv, cl, ok = get(inst, False)
            for c in [x for x in P["controls"] if x["instance"] == inst]:
                plabel = jd.parent_label(inst, c["cube"])
                if not ok:
                    states[plabel] = "FAILED"
                    st["controls"].append({"label": plabel, "want": c["want"],
                                           "state": "MISMATCH", "control": "FAILED"})
                    save()
                    continue
                rec, cubes = jd.split_parent(cl, nv, c["cnc"], args.depth, args.march,
                                             args.march_limit, work, plabel)
                print("SPLIT %s %s" % (plabel, json.dumps(
                    dict((a, b) for a, b in rec.items() if a != "march"))), flush=True)
                kids = jd.child_specs(dict(specs[inst], pcut=False), plabel, c["cnc"], cubes)
                rs = [cd.strip(r) for r in jd.run_pool(kids, args.control_limit, args.workers,
                                                        work, on_result, deadline + 3600.0)]
                ps = cd.parent_state(rs)
                states[plabel] = cd.control_state(ps, c["want"])
                st["controls"].append({"label": plabel, "want": c["want"], "split": rec,
                                       "state": ps, "control": states[plabel], "children": rs})
                print("CONTROL %s want=%s state=%s -> %s" % (plabel, c["want"], ps,
                                                             states[plabel]), flush=True)
                save()
            del cl
        st["control"] = cp.control_verdict(states)
    else:
        st["control"] = "SKIPPED"
    print("CONTROLS %s %s" % (st["control"], json.dumps(states, sort_keys=True)), flush=True)
    save()

    # ---- targets (with P) -----------------------------------------------------
    wanted = [x.strip() for x in args.targets.split(",") if x.strip()]
    for key in wanted:
        info = P[key]
        inst = info["instance"]
        parents = list(info["parents"])
        if key == "A":
            parents = [p for p in parents if p["cube"] in A_CUBES]
        entry = {"chosen": [p["cube"] for p in parents], "exploratory": key == "A",
                 "parents": [], "live": []}
        st["targets"][key] = entry
        print("PARENTS %s %s %s" % (key, inst, json.dumps(entry["chosen"])), flush=True)
        nv, cl, ok = get(inst, True)
        if not ok:
            entry["summary"] = {"verdict": "CNF_MISMATCH"}
            print("SUMMARY %s %s" % (key, json.dumps(entry["summary"])), flush=True)
            save()
            continue
        splits = []
        kids_all = []
        for p in parents:
            plabel = jd.parent_label(inst, p["cube"]) + "-P"
            rec, cubes = jd.split_parent(cl, nv, p["cnc"], args.depth, args.march,
                                         args.march_limit, work, plabel)
            print("SPLIT %s %s" % (plabel, json.dumps(
                dict((a, b) for a, b in rec.items() if a != "march"))), flush=True)
            kids = jd.child_specs(dict(specs[inst], pcut=True), plabel, p["cnc"], cubes)
            splits.append((plabel, p, rec, kids))
            kids_all.extend(kids)
            entry["parents"].append({"label": plabel, "cube": p["cube"], "split": rec})
            save()
        del cl

        def on_target(res, spec, entry=entry):
            on_result(res, spec)
            entry["live"].append(cd.strip(res))
            save()

        results = jd.run_pool(kids_all, args.limit, args.workers, work, on_target, deadline)
        by = dict((r["step"], cd.strip(r)) for r in results)
        entry["parents"] = []
        pst, pcost = {}, {}
        for plabel, p, rec, kids in splits:
            rs = [by[k["label"]] for k in kids]
            ps = cd.parent_state(rs)
            cost = round(cd.parent_cost(rs, args.limit) + float(rec.get("march_seconds") or 0.0), 2)
            pst[p["cube"]] = ps
            pcost[p["cube"]] = cost
            base = BASE_B.get(p["cube"]) if key == "B" else (BASE_A.get(p["cube"]), None)
            n_ans = sum(1 for r in rs if r.get("status") in cp.ANSWERED)
            entry["parents"].append({"label": plabel, "cube": p["cube"], "split": rec,
                                     "state": ps, "cost_seconds": cost, "answered": n_ans,
                                     "baseline_state": base[0], "baseline_cost": base[1],
                                     "children": rs})
            print("PARENT %s %s" % (plabel, json.dumps(
                {"state": ps, "children": len(rs), "answered": n_ans, "cost_seconds": cost,
                 "cuber": rec["cuber"], "baseline_state": base[0],
                 "baseline_cost": base[1]})), flush=True)
        del entry["live"]
        stop = any(r.get("status") == cd.NOT_RUN for r in results)
        if key == "B":
            entry["summary"] = b_verdict(pst, pcost, stop)
        else:
            closed = sum(1 for s in pst.values() if s == "CLOSED")
            entry["summary"] = {"closed": closed, "parents": len(pst), "baseline_closed": 1,
                                "cost_seconds": round(sum(pcost.values()), 2),
                                "budget_stop": stop,
                                "verdict": "FOUND" if "FOUND" in pst.values() else
                                ("BUG" if "BUG" in pst.values() else "EXPLORATORY")}
        print("SUMMARY %s %s" % (key, json.dumps(entry["summary"], sort_keys=True)), flush=True)
        save()

    v = {"control": st["control"], "plan_public": st["plan"]["public"]}
    if flags["sat_bad"] or flags["indep_fail"] or flags["p_violation"]:
        v["bug"] = "BUG"
    v["sum6"] = "SUM6_LE_14_FOUND" if flags["found"] else "NO_14_GATE_CIRCUIT_FOUND"
    for key, t in sorted(st["targets"].items()):
        s = t.get("summary", {})
        v[key] = s.get("verdict", "NONE")
        if "closed" in s:
            v["closed_" + key] = "%d/%d" % (s["closed"], s["parents"])
        if "cost_ratio" in s:
            v["cost_ratio_" + key] = s["cost_ratio"]
    st["flags"] = flags
    st["verdicts"] = v
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st["wall_seconds"] = round(time.time() - t_start, 1)
    save()
    print("VERDICT %s" % " ".join("%s=%s" % (a, v[a]) for a in sorted(v)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
