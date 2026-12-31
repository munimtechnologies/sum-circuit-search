# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job fix210-v1: settle U2* parent 210, the one pcut-v1 closure that
p12time-v2 did not replicate.

Plan and frozen predictions: PLAN-FIX210-2026-12-31.md (repo top level).
Rules and cube lists: fix210.py.

The solving code is the pre-registered p12time code (commit 9012ecbd, tag
v0.2.28, fetched and hash-checked by get_code.py and fetch_p12time.py): every
child runs p12time_child.py, which adds p12clauses.P12Clauses in the "p12" arm
and nothing in the "base" arm, solves with CaDiCaL 1.9.5 and lifts and checks
any model three times. Nothing here splits with march_cu: the cubes are fixed
in fix210.py.

UNSAT answers are solver answers without proof files.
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
import fix210 as fx  # noqa: E402
import cncdeep as cd  # noqa: E402
import cncpilot as cp  # noqa: E402
import job_cncdeep as jd  # noqa: E402
import job_cncpilot as jp  # noqa: E402

jd.CHILD = os.path.join(HERE, "p12time_child.py")

PLAN_NAME = "PLAN-FIX210-2026-12-31.md"
PLAN_URL = ("https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/"
            "main/" + PLAN_NAME)
CODE_FILES = ("job_fix210.py", "fix210.py", "test_fix210.py", PLAN_NAME, "get_code.py",
              "retry.py", "fetch_p12time.py", "p12time_child.py", "p12clauses.py",
              "p12check.py", "test_p12.py", "indep_check.py", "job_cncdeep.py", "cncdeep.py",
              "parents.json", "cncpilot.py", "job_cncpilot.py", "extcore.py", "u2star.py",
              "u2star2.py", "job_u2star.py", "job_u2star2.py", "job_sum6ub.py")
ARMS = ("base", "p12")


def sha_text(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def plan_status(wait_minutes, poll_seconds=300):
    """Hash of the local plan and whether main holds the same text."""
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


def statuses(results):
    return [r.get("status") for r in results]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--work-dir", default="/tmp/fix210-work")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--short-limit", type=int, default=300)
    ap.add_argument("--long-limit", type=int, default=3600)
    ap.add_argument("--plan-wait-minutes", type=float, default=120.0)
    args = ap.parse_args(argv)
    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(args.work_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-fix210.json")
    st = {"job": "fix210-v1", "code_sha256": code_hashes(), "machine": jp.machine(),
          "args": vars(args)}
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    print("MACHINE %s" % json.dumps(st["machine"]), flush=True)

    def save():
        with open(path + ".tmp", "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(path + ".tmp", path)

    def stop(verdict):
        st["verdicts"] = {"verdict": verdict}
        save()
        print("VERDICT verdict=%s" % verdict, flush=True)
        return 1

    covers = fx.check_covers()
    st["covers"] = covers
    print("COVERS %s" % json.dumps(covers, sort_keys=True), flush=True)
    if not all(c["complete"] and c["disjoint"] for c in covers.values()):
        return stop("COVER_FAIL")

    P = jd.load_parents()
    inst = P["A"]["instance"]
    par = [p for p in P["A"]["parents"] if p["cube"] == fx.PARENT_CUBE]
    parent_ok = bool(par) and [int(x) for x in par[0]["cnc"]] == list(fx.PARENT_CNC)
    specs = jd.specs_by_label()
    e, cl = jp.build(specs[inst])
    text = cp.dimacs_text(e.nv, cl)
    h = hashlib.sha256(text.encode()).hexdigest()
    del text
    want = P["instances"][inst]
    cnf_ok = h == want["cnf_sha256"] and e.nv == want["vars"] and len(cl) == want["clauses"]
    st["instance"] = {"label": inst, "vars": e.nv, "clauses": len(cl), "cnf_sha256": h,
                      "matches_cncdeep": cnf_ok, "parent_cnc_matches": parent_ok}
    print("INSTANCE %s" % json.dumps(st["instance"], sort_keys=True), flush=True)
    del e, cl
    if not parent_ok:
        return stop("PARENT_MISMATCH")
    if not cnf_ok:
        return stop("CNF_MISMATCH")

    st["plan"] = plan_status(args.plan_wait_minutes)
    print("PLAN %s" % json.dumps(st["plan"], sort_keys=True), flush=True)
    st["started"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()

    flags = {"bad": [], "found": [], "error": []}

    def on_result(res, spec):
        print(json.dumps(cd.strip(res), sort_keys=True), flush=True)
        s = res.get("status")
        if s in fx.BAD:
            flags["bad"].append(res["step"])
        elif s in fx.FOUND:
            flags["found"].append(res["step"])
        elif s not in (fx.UNSAT, fx.TIMEOUT):
            flags["error"].append(res["step"])
        if res.get("lifted"):
            with open(os.path.join(args.out_dir, "circuit-%s.json" % res["step"]), "w") as fh:
                json.dump({"step": res["step"], "spec": spec, "result": res}, fh, indent=1)

    def make(arm, tag, j, suffix):
        s = dict(specs[inst], arm=arm, target=True)
        s["label"] = "%s-c%05d-%s-%s%02d" % (inst, fx.PARENT_CUBE, arm.upper(), tag, j)
        s["cnc"] = [int(x) for x in fx.PARENT_CNC] + [int(x) for x in suffix]
        return s

    far = time.time() + 7 * 86400.0
    # stage 1: pcut-v1's four cubes of the hard branch, both arms, 300 s
    s1 = []
    for j, suf in enumerate(fx.PCUT_CUBES):
        for arm in ARMS:
            s1.append(make(arm, "pcut", j, suf))
    print("STAGE1_START %d children limit=%d" % (len(s1), args.short_limit), flush=True)
    r1 = jd.run_pool(s1, args.short_limit, args.workers, args.work_dir, on_result, far)
    # stage 2: each arm's own p12time-v2 timeouts, 3600 s
    s2 = [make("p12", "own", j, suf) for j, suf in enumerate(fx.P12_OPEN)]
    s2 += [make("base", "own", j, suf) for j, suf in enumerate(fx.BASE_OPEN)]
    print("STAGE2_START %d children limit=%d" % (len(s2), args.long_limit), flush=True)
    r2 = jd.run_pool(s2, args.long_limit, args.workers, args.work_dir, on_result, far)

    g1 = dict((a, [r for r, s in zip(r1, s1) if s["arm"] == a]) for a in ARMS)
    g2 = dict((a, [r for r, s in zip(r2, s2) if s["arm"] == a]) for a in ARMS)
    summ = fx.settle(dict((a, statuses(g1[a])) for a in ARMS),
                     dict((a, statuses(g2[a])) for a in ARMS))
    summ["cost_seconds"] = {
        "stage1_base": cd.parent_cost(g1["base"], args.short_limit),
        "stage1_p12": cd.parent_cost(g1["p12"], args.short_limit),
        "stage2_base": cd.parent_cost(g2["base"], args.long_limit),
        "stage2_p12": cd.parent_cost(g2["p12"], args.long_limit)}
    for a in ARMS:
        print("STAGE1 %s %s" % (a, json.dumps(statuses(g1[a]))), flush=True)
        print("STAGE2 %s %s" % (a, json.dumps(statuses(g2[a]))), flush=True)
    st["stage1"] = [cd.strip(r) for r in r1]
    st["stage2"] = [cd.strip(r) for r in r2]
    st["summary"] = summ
    st["flags"] = flags
    v = {"verdict": summ["verdict"], "base_closes_210": summ["base_closes_210"],
         "p12_closes_210": summ["p12_closes_210"], "plan_public": st["plan"]["public"],
         "sum6": "SUM6_LE_14_FOUND" if flags["found"] else "NO_14_GATE_CIRCUIT_FOUND"}
    st["verdicts"] = v
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    print("SUMMARY %s" % json.dumps(summ, sort_keys=True), flush=True)
    print("FLAGS %s" % json.dumps(flags, sort_keys=True), flush=True)
    print("VERDICT %s" % " ".join("%s=%s" % (k, v[k]) for k in sorted(v)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
