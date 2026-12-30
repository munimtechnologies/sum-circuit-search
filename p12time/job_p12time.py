# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job p12time-v1: paired timing of BASE against BASE + P12 on the 13
sub-cubes that cncdeep-v1 left open (8 of Case B cube h=0 slot=0, 5 of U2*
cube f00-m000).

Plan and frozen predictions: PLAN-P12TIME-2026-12-30.md (repo top level).

Both arms run in the same container, interleaved in one worker pool, with the
procedure of cncdeep-v1 and pcut-v1: march_cu splits each parent --depth
levels deeper on the arm's own instance, every child is solved by CaDiCaL
with a --limit second cap, a parent is CLOSED when every child is UNSAT.
The P12 arm adds p12clauses.P12Clauses (rules P1-P5 of Corollary P12,
written independently of pcut.py). Controls: the four cncdeep-v1 control
sub-cubes, run in both arms (rules in p12gain.control_state).

Every model is lifted and checked on every row by the family's two checkers
and by indep_check.check_sum. UNSAT answers are solver answers without proof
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
import p12clauses as pc  # noqa: E402
import p12gain as pg  # noqa: E402
import p12time as pt  # noqa: E402

jd.CHILD = os.path.join(HERE, "p12time_child.py")
# status names exactly as the released pipeline uses them
pg.FOUND = tuple(cp.FOUND)
pg.BAD = tuple(cp.BAD)
pt.ARM_STATUS["FOUND"] = pg.FOUND[0]
pt.ARM_STATUS["BUG"] = pg.BAD[0]

PLAN_NAME = "PLAN-P12TIME-2026-12-30.md"
PLAN_URL = ("https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/"
            "main/" + PLAN_NAME)
CODE_FILES = ("job_p12time.py", "p12time.py", "p12time_child.py", "p12clauses.py",
              "p12check.py", "p12gain.py", "test_p12.py", "test_p12time.py",
              "fetch_p12time.py", PLAN_NAME, "indep_check.py", "pcut.py", "cncdeep.py",
              "job_cncdeep.py", "parents.json", "cncpilot.py", "job_cncpilot.py",
              "extcore.py", "u2star.py", "u2star2.py", "job_u2star.py", "job_u2star2.py",
              "casebcore.py", "casebcube.py", "job_caseb.py", "job_casebcube.py",
              "job_sum6ub.py", "build_march.py")
WANT = {"B": pt.B_OPEN, "A": pt.A_OPEN}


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


def code_hashes():
    out = {}
    for name in CODE_FILES:
        try:
            with open(os.path.join(HERE, name), "rb") as fh:
                out[name] = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            out[name] = None
    return out


def interleave(a, b):
    out = []
    for i in range(max(len(a), len(b))):
        if i < len(a):
            out.append(a[i])
        if i < len(b):
            out.append(b[i])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--work-dir", default="/tmp/p12time-work")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--depth", type=int, default=4)
    ap.add_argument("--march-limit", type=int, default=600)
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--control-limit", type=int, default=120)
    ap.add_argument("--budget-minutes", type=float, default=360.0)
    ap.add_argument("--plan-wait-minutes", type=float, default=180.0)
    ap.add_argument("--march", default=jp.MARCH)
    ap.add_argument("--skip-controls", action="store_true")
    args = ap.parse_args(argv)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-p12time.json")
    work = args.work_dir
    st = {"job": "p12time-v1", "code_sha256": code_hashes(), "machine": jp.machine(),
          "args": vars(args), "instances": {}, "controls": [], "parents": []}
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
    flags = {"sat_bad": [], "indep_fail": [], "p12_model_violates_ext": [],
             "p12_model_violates_cb": [], "found": [], "found_violates_p": []}

    def on_result(res, spec):
        print(json.dumps(cd.strip(res)), flush=True)
        if res.get("status") in pg.BAD:
            flags["sat_bad"].append(res["step"])
        up = res.get("lifted")
        if not up:
            return
        if not res.get("indep_sum_ok"):
            flags["indep_fail"].append(res["step"])
        viol = res.get("p12_violations") or []
        if spec.get("arm") == "p12" and viol:
            key = "p12_model_violates_cb" if spec["family"] == "cb" else "p12_model_violates_ext"
            flags[key].append(res["step"])
        if spec.get("target") and res.get("status") in pg.FOUND and res.get("indep_sum_ok"):
            flags["found"].append(res["step"])
            if viol:
                flags["found_violates_p"].append(res["step"])
        base = os.path.join(args.out_dir, "circuit-%s" % res["step"])
        with open(base + ".json", "w") as fh:
            json.dump({"step": res["step"], "spec": spec, "result": res}, fh, indent=1)
        with open(base + ".txt", "w") as fh:
            fh.write(ic.netlist(up["gates"], up["outs"], up["n"]))

    def get(label, arm):
        e, cl = jp.build(specs[label])
        text = cp.dimacs_text(e.nv, cl)
        h = hashlib.sha256(text.encode()).hexdigest()
        del text
        want = P["instances"][label]
        ok = h == want["cnf_sha256"] and e.nv == want["vars"] and len(cl) == want["clauses"]
        rec = {"arm": arm, "vars": e.nv, "clauses": len(cl), "cnf_sha256": h,
               "matches_cncdeep": ok}
        nv = e.nv
        if arm == "p12":
            p = pc.P12Clauses(e)
            ptext = "\n".join(" ".join(map(str, c)) for c in p.clauses)
            rec.update({"p12": p.stats(), "p12_sha256": hashlib.sha256(ptext.encode()).hexdigest()})
            cl = list(cl) + p.clauses
            nv = p.nv
        st["instances"]["%s/%s" % (label, arm)] = rec
        print("INSTANCE %s %s %s" % (label, arm, json.dumps(rec, sort_keys=True)), flush=True)
        save()
        return nv, cl, ok

    def split(label, arm, nv, cl, cnc, plabel, target):
        rec, cubes = jd.split_parent(cl, nv, cnc, args.depth, args.march,
                                     args.march_limit, work, plabel)
        print("SPLIT %s %s" % (plabel, json.dumps(
            dict((a, b) for a, b in rec.items() if a != "march"))), flush=True)
        kids = jd.child_specs(dict(specs[label], arm=arm, target=target), plabel, cnc, cubes)
        return rec, kids

    # ---- controls (both arms) -------------------------------------------------
    cstates = {}
    if not args.skip_controls:
        order = []
        for c in P["controls"]:
            if c["instance"] not in order:
                order.append(c["instance"])
        for inst in order:
            built = dict((arm, get(inst, arm)) for arm in ("base", "p12"))
            ok = built["base"][2]
            for c in [x for x in P["controls"] if x["instance"] == inst]:
                lab = jd.parent_label(inst, c["cube"])
                if not ok:
                    cstates[lab] = "FAILED"
                    st["controls"].append({"label": lab, "want": c["want"],
                                           "state": "MISMATCH", "control": "FAILED"})
                    save()
                    continue
                arms = {}
                for arm in ("base", "p12"):
                    nv, cl, _ = built[arm]
                    arms[arm] = split(inst, arm, nv, cl, c["cnc"],
                                      "%s-%s" % (lab, arm.upper()), False)
                kids = interleave(arms["base"][1], arms["p12"][1])
                rs = jd.run_pool(kids, args.control_limit, args.workers, work, on_result,
                                 deadline + 3600.0)
                by = dict((r["step"], cd.strip(r)) for r in rs)
                rec = {"label": lab, "want": c["want"]}
                pars = {}
                for arm in ("base", "p12"):
                    sub = [by[k["label"]] for k in arms[arm][1]]
                    ps = cd.parent_state(sub)
                    pars[arm] = pt.control_parent(sub, ps)
                    rec[arm] = {"state": ps, "split": arms[arm][0], "children": sub,
                                "record": pars[arm]}
                cstates[lab] = pg.control_state(pars["base"], pars["p12"], c["want"])
                rec["control"] = cstates[lab]
                st["controls"].append(rec)
                print("CONTROL %s want=%s base=%s p12=%s -> %s" % (
                    lab, c["want"], rec["base"]["state"], rec["p12"]["state"], cstates[lab]),
                    flush=True)
                save()
            del built
        st["control"] = pg.control_verdict(cstates)
    else:
        st["control"] = "SKIPPED"
    print("CONTROLS %s %s" % (st["control"], json.dumps(cstates, sort_keys=True)), flush=True)
    save()

    # ---- the 13 open parents, both arms, one pool ------------------------------
    plan = []   # (key, inst, cube, {arm: (rec, kids)})
    kids_all = []
    mismatch = []
    for key in ("B", "A"):
        info = P[key]
        inst = info["instance"]
        parents = [p for p in info["parents"] if p["cube"] in WANT[key]]
        print("PARENTS %s %s %s" % (key, inst, json.dumps([p["cube"] for p in parents])),
              flush=True)
        built = dict((arm, get(inst, arm)) for arm in ("base", "p12"))
        if not built["base"][2]:
            mismatch.append(key)
            print("SUMMARY %s %s" % (key, json.dumps({"verdict": "CNF_MISMATCH"})), flush=True)
            continue
        for p in parents:
            lab = jd.parent_label(inst, p["cube"])
            arms = {}
            for arm in ("base", "p12"):
                nv, cl, _ = built[arm]
                arms[arm] = split(inst, arm, nv, cl, p["cnc"], "%s-%s" % (lab, arm.upper()), True)
            plan.append((key, inst, p["cube"], arms))
            kids_all.extend(interleave(arms["base"][1], arms["p12"][1]))
            save()
        del built
    results = jd.run_pool(kids_all, args.limit, args.workers, work, on_result, deadline)
    by = dict((r["step"], cd.strip(r)) for r in results)
    rows = []
    for key, inst, cube, arms in plan:
        row = {"key": key, "cube": cube}
        prec = {"label": jd.parent_label(inst, cube), "key": key, "cube": cube}
        for arm in ("base", "p12"):
            rec, kids = arms[arm]
            sub = [by[k["label"]] for k in kids]
            ps = cd.parent_state(sub)
            cost = round(cd.parent_cost(sub, args.limit) + float(rec.get("march_seconds") or 0.0), 2)
            n_ans = sum(1 for r in sub if r.get("status") in cp.ANSWERED)
            row[arm + "_state"] = ps
            row[arm + "_cost"] = cost
            prec[arm] = {"state": ps, "cost_seconds": cost, "answered": n_ans,
                         "split": rec, "children": sub}
            print("PARENT %s-%s %s" % (prec["label"], arm.upper(), json.dumps(
                {"state": ps, "children": len(sub), "answered": n_ans, "cost_seconds": cost,
                 "cuber": rec.get("cuber")})), flush=True)
        rows.append(row)
        st["parents"].append(prec)
    save()
    bug = bool(flags["sat_bad"] or flags["indep_fail"] or flags["p12_model_violates_ext"])
    summ = pt.time_summary(rows, bug)
    if mismatch:
        summ["verdict"] = "CNF_MISMATCH"
        summ["mismatch"] = mismatch
    summ["agreement"] = pt.agreement(rows)
    st["summary"] = summ
    print("SUMMARY ALL %s" % json.dumps(summ, sort_keys=True), flush=True)
    budget_stop = any(r.get("status") == cd.NOT_RUN for r in results)
    v = {"control": st["control"], "plan_public": st["plan"]["public"],
         "verdict": summ["verdict"], "closed_base": "%d/%d" % (summ["closed_base"], summ["pairs"]),
         "closed_p12": "%d/%d" % (summ["closed_p12"], summ["pairs"]),
         "geomean_ratio": summ["geomean_ratio"], "budget_stop": budget_stop,
         "sum6": "SUM6_LE_14_FOUND" if flags["found"] else "NO_14_GATE_CIRCUIT_FOUND"}
    if bug:
        v["bug"] = "BUG"
    if flags["found_violates_p"]:
        v["corollary_p12"] = "COUNTEREXAMPLE_FOUND"
    st["flags"] = flags
    st["verdicts"] = v
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st["wall_seconds"] = round(time.time() - t_start, 1)
    save()
    print("FLAGS %s" % json.dumps(flags, sort_keys=True), flush=True)
    print("VERDICT %s" % " ".join("%s=%s" % (a, v[a]) for a in sorted(v)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
