# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job pcutfix-v1: can the regions that pcut-v1 left open be closed?

Plan and frozen predictions: PLAN-PCUTFIX-2026-12-30.md (repo top level).

pcut-v1 (graded in GRADE-PCUT-2026-12-30.md) closed 13 of 17 Case B parents
and 2 of 6 Case A parents. 46 child sub-cubes ("cubes") timed out at 300 s:
17 in Case B, 29 in Case A (open_cubes.json). For each cube:

  stage X  march_cu splits it 4 levels deeper under base + P (pcut-v1's
           clauses), and every grandchild is solved under base + P (300 s cap);
  stage E  every grandchild that timed out in stage X is solved again under
           base + P-E (pcut2.PCut2, class E: P1-P5 also for the four
           "x AND NOT y" gate types and Case B's bypass gate), same cap.

Case B first (frozen verdict), then Case A (exploratory), on one budget.

The job does nothing unless the plan is on main (MV2 approves every commit):
it polls up to --plan-wait-minutes, then fetches the P-E code from main, runs
the unit tests (test_lemma_p, test_pcut2, test_pcutfix_enc), and stops at the
first failure. Child results are cached under --cache-dir (a kept volume), so a
re-filed version resumes.

Every model is lifted and checked on every row by the family's two checkers
and by indep_check2.check_sum. UNSAT answers are CaDiCaL answers without proof
files: nothing here proves a family empty.
"""
import argparse
import hashlib
import importlib
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cncdeep as cd  # noqa: E402
import cncpilot as cp  # noqa: E402
import fixlogic as fl  # noqa: E402
import job_cncdeep as jd  # noqa: E402
import job_cncpilot as jp  # noqa: E402

jd.CHILD = os.path.join(HERE, "pcutfix_child.py")

PLAN_NAME = "PLAN-PCUTFIX-2026-12-30.md"
RAW_MAIN = "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/main/"
NEW_DIR = "pcutfix/"
NEW_FILES = ("pcut2.py", "indep_check2.py", "lemma_p_check.py", "test_lemma_p.py",
             "test_pcut2.py")
TESTS = ("test_lemma_p", "test_pcut2", "test_pcutfix_enc")
CODE_FILES = ("job_fix.py", "fixlogic.py", "pcutfix_child.py", "fetch_fix.py",
              "test_fixlogic.py", "test_pcutfix_enc.py", "open_cubes.json", PLAN_NAME,
              "pcut.py", "indep_check.py", "cncdeep.py", "job_cncdeep.py", "parents.json",
              "cncpilot.py", "job_cncpilot.py", "extcore.py", "u2star.py", "u2star2.py",
              "casebcore.py", "casebcube.py", "build_march.py") + NEW_FILES


def sha_text(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def fetch(url):
    with urllib.request.urlopen(url + "?t=%d" % int(time.time()), timeout=60) as r:
        return r.read()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def plan_status(wait_minutes, poll_seconds=300):
    with open(os.path.join(HERE, PLAN_NAME), "rb") as fh:
        local = sha_text(fh.read())
    t_end = time.time() + 60.0 * wait_minutes
    last = None
    while True:
        try:
            remote = sha_text(fetch(RAW_MAIN + PLAN_NAME))
            last = remote
            if remote == local:
                return {"local_sha256": local, "public": True, "remote_sha256": remote,
                        "checked": now()}
        except Exception as exc:  # not there yet (404) or no network
            last = "error: %r" % (exc,)
        if time.time() >= t_end:
            return {"local_sha256": local, "public": False, "remote": last, "checked": now()}
        print("PLAN_WAIT %s" % last, flush=True)
        time.sleep(poll_seconds)


def fetch_new(tries=10):
    out = {}
    for name in NEW_FILES:
        last = None
        for _ in range(tries):
            try:
                data = fetch(RAW_MAIN + NEW_DIR + name)
                with open(os.path.join(HERE, name), "wb") as fh:
                    fh.write(data)
                out[name] = hashlib.sha256(data).hexdigest()
                break
            except Exception as exc:
                last = repr(exc)
                time.sleep(60)
        else:
            out[name] = "FAILED %s" % last
    return out


def run_tests():
    p = subprocess.run([sys.executable, "-m", "unittest", "-v"] + list(TESTS), cwd=HERE,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(p.stdout, flush=True)
    return p.returncode, p.stdout[-4000:]


def code_hashes():
    out = {}
    for name in CODE_FILES:
        try:
            with open(os.path.join(HERE, name), "rb") as fh:
                out[name] = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            out[name] = None
    return out


def ptext_sha(clauses):
    return hashlib.sha256("\n".join(" ".join(map(str, c)) for c in clauses).encode()).hexdigest()


class Cache(object):
    """Finished child results and march_cu splits, one JSON file each."""

    def __init__(self, root):
        self.root = root
        os.makedirs(root, exist_ok=True)

    def _path(self, kind, label):
        return os.path.join(self.root, "%s-%s.json" % (kind, label))

    def get(self, kind, label, cnc, tag):
        try:
            with open(self._path(kind, label)) as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            return None
        if d.get("cnc") != [int(x) for x in cnc] or d.get("tag") != tag:
            return None
        return d.get("value")

    def put(self, kind, label, cnc, tag, value):
        p = self._path(kind, label)
        with open(p + ".tmp", "w") as fh:
            json.dump({"cnc": [int(x) for x in cnc], "tag": tag, "value": value}, fh)
        os.replace(p + ".tmp", p)


def run_cached(kids, limit, workers, work, on_result, deadline, cache):
    done, todo = {}, []
    for k in kids:
        v = cache.get("child", k["label"], k["cnc"], limit)
        if v is not None:
            v = dict(v, cached=True)
            done[k["label"]] = v
            on_result(v, k)
        else:
            todo.append(k)

    def on_new(res, spec):
        if res.get("status") != cd.NOT_RUN:
            cache.put("child", spec["label"], spec["cnc"], limit, cd.strip(res))
        on_result(res, spec)

    if todo:
        for r in jd.run_pool(todo, limit, workers, work, on_new, deadline):
            done[r["step"]] = r
    return [cd.strip(done[k["label"]]) for k in kids]


def split_cached(cl, nv, cnc, args, work, label, cache):
    v = cache.get("split", label, cnc, args.depth)
    if v is not None:
        return dict(v["rec"], cached=True), v["cubes"]
    rec, cubes = jd.split_parent(cl, nv, cnc, args.depth, args.march, args.march_limit,
                                 work, label)
    cubes = [[int(x) for x in c] for c in cubes]
    if rec.get("cuber") == "march_cu":
        cache.put("split", label, cnc, args.depth, {"rec": rec, "cubes": cubes})
    return rec, cubes


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--work-dir", default="/tmp/pcutfix-work")
    ap.add_argument("--cache-dir", default="/data/pcutfix")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--depth", type=int, default=4)
    ap.add_argument("--march-limit", type=int, default=600)
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--control-limit", type=int, default=120)
    ap.add_argument("--budget-minutes", type=float, default=720.0)
    ap.add_argument("--plan-wait-minutes", type=float, default=240.0)
    ap.add_argument("--march", default=jp.MARCH)
    ap.add_argument("--targets", default="B,A")
    args = ap.parse_args(argv)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-pcutfix.json")
    work = args.work_dir
    st = {"job": "pcutfix-v1", "machine": jp.machine(), "args": vars(args),
          "instances": {}, "controls": [], "targets": {}}
    print("MACHINE %s" % json.dumps(st["machine"]), flush=True)

    def save():
        with open(path + ".tmp", "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(path + ".tmp", path)

    def finish(v, rc):
        st["verdicts"] = v
        st["finished"] = now()
        save()
        print("VERDICT %s" % " ".join("%s=%s" % (a, v[a]) for a in sorted(v)), flush=True)
        return rc

    save()
    st["plan"] = plan_status(args.plan_wait_minutes)
    print("PLAN %s" % json.dumps(st["plan"], sort_keys=True), flush=True)
    if not st["plan"]["public"]:
        return finish({"status": "NOT_APPROVED", "plan_public": False}, 0)
    st["new_files"] = fetch_new()
    print("NEWFILES %s" % json.dumps(st["new_files"], sort_keys=True), flush=True)
    if any(str(v).startswith("FAILED") for v in st["new_files"].values()):
        return finish({"status": "FETCH_FAILED", "plan_public": True}, 1)
    st["code_sha256"] = code_hashes()
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    rc, tail = run_tests()
    st["tests"] = {"rc": rc, "tail": tail}
    print("TESTS rc=%d" % rc, flush=True)
    save()
    if rc != 0:
        return finish({"status": "TESTS_FAILED", "plan_public": True}, 1)
    pcut = importlib.import_module("pcut")
    pcut2 = importlib.import_module("pcut2")
    ic2 = importlib.import_module("indep_check2")

    t_start = time.time()
    deadline = t_start + 60.0 * args.budget_minutes
    st["started"] = now()
    P = jd.load_parents()
    specs = jd.specs_by_label()
    opens = fl.load_open_cubes(os.path.join(HERE, "open_cubes.json"))
    cache = Cache(args.cache_dir)
    flags = {"bug": [], "found": []}

    def on_result(res, spec):
        r = cd.strip(res)
        print(json.dumps(r), flush=True)
        kind = fl.classify(r, cp.FOUND)
        if kind == "bug":
            flags["bug"].append(r["step"])
        if kind == "found" and spec.get("pmode"):
            flags["found"].append(r["step"])
        up = res.get("lifted")
        if up:
            base = os.path.join(args.out_dir, "circuit-%s" % r["step"])
            with open(base + ".json", "w") as fh:
                json.dump({"step": r["step"], "spec": spec, "result": res}, fh, indent=1)
            with open(base + ".txt", "w") as fh:
                fh.write(ic2.netlist(up["gates"], up["outs"], up["n"]))

    def base_cnf(label):
        e, cl = jp.build(specs[label])
        h = hashlib.sha256(cp.dimacs_text(e.nv, cl).encode()).hexdigest()
        want = P["instances"][label]
        ok = h == want["cnf_sha256"] and e.nv == want["vars"] and len(cl) == want["clauses"]
        return e, cl, {"vars": e.nv, "clauses": len(cl), "cnf_sha256": h, "matches_cncdeep": ok}

    # ---- controls (no P), the two V4 controls of cncdeep-v1 -----------------
    cstates = {}
    e, cl, rec = base_cnf("V4")
    st["instances"]["V4"] = rec
    print("INSTANCE V4 %s" % json.dumps(rec, sort_keys=True), flush=True)
    for c in [x for x in P["controls"] if x["instance"] == "V4"]:
        plabel = jd.parent_label("V4", c["cube"]) + "-F"
        if not rec["matches_cncdeep"]:
            cstates[plabel] = "FAILED"
            continue
        srec, cubes = jd.split_parent(cl, e.nv, c["cnc"], args.depth, args.march,
                                      args.march_limit, work, plabel)
        kids = jd.child_specs(dict(specs["V4"], pmode=None), plabel, c["cnc"], cubes)
        rs = [cd.strip(r) for r in jd.run_pool(kids, args.control_limit, args.workers, work,
                                                on_result, deadline + 3600.0)]
        ps = cd.parent_state(rs)
        cstates[plabel] = cd.control_state(ps, c["want"])
        st["controls"].append({"label": plabel, "want": c["want"], "state": ps,
                               "control": cstates[plabel], "children": rs})
        print("CONTROL %s want=%s state=%s -> %s" % (plabel, c["want"], ps, cstates[plabel]),
              flush=True)
        save()
    del cl
    st["control"] = fl.control_verdict(cstates)
    print("CONTROLS %s %s" % (st["control"], json.dumps(cstates, sort_keys=True)), flush=True)
    save()

    # ---- targets ---------------------------------------------------------------
    recheck_all = True
    for key in [x.strip() for x in args.targets.split(",") if x.strip()]:
        inst = P[key]["instance"]
        fam = "cb" if specs[inst]["family"] == "cb" else "ext"
        entry = {"cubes": [], "parents": {}}
        st["targets"][key] = entry
        e, cl, rec = base_cnf(inst)
        xp = pcut.PCut(e, fam)
        ep = pcut2.PCut2(e, fam, cls="E")
        rec.update({"p_x_clauses": len(xp.clauses), "p_x_sha256": ptext_sha(xp.clauses),
                    "p_e_clauses": len(ep.clauses), "p_e_sha256": ptext_sha(ep.clauses),
                    "p_e_type_g": ep.n_type_g, "aux_x": xp.nv - e.nv, "aux_e": ep.nv - e.nv})
        rec["p_x_matches_pcut_v1"] = rec["p_x_sha256"] == fl.P_SHA[key]
        st["instances"][inst] = rec
        print("INSTANCE %s %s" % (inst, json.dumps(rec, sort_keys=True)), flush=True)
        if not (rec["matches_cncdeep"] and rec["p_x_matches_pcut_v1"] and xp.nv == ep.nv):
            entry["summary"] = {"verdict": "CNF_MISMATCH"}
            print("SUMMARY %s %s" % (key, json.dumps(entry["summary"])), flush=True)
            save()
            continue
        nv = xp.nv
        cl_x = list(cl) + xp.clauses
        del cl, ep
        mine = [c for c in opens if c["key"] == key]
        pinfo = dict((p["cube"], p) for p in P[key]["parents"])
        # transcription check: pcut-v1's split of each open parent, re-run
        for pc in sorted(set(c["parent"] for c in mine)):
            pcnc = [int(x) for x in pinfo[pc]["cnc"]]
            plabel = jd.parent_label(inst, pc) + "-P-recheck"
            r2, cubes2 = jd.split_parent(cl_x, nv, pcnc, args.depth, args.march,
                                         args.march_limit, work, plabel)
            tails = set(tuple(int(x) for x in cb) for cb in cubes2)
            ok = all(c["cnc"][:len(pcnc)] == pcnc and tuple(c["cnc"][len(pcnc):]) in tails
                     for c in mine if c["parent"] == pc)
            ok = ok and len(cubes2) == fl.PCUT_V1_OPEN_PARENTS[(key, pc)][0]
            recheck_all = recheck_all and ok
            entry["parents"][str(pc)] = {"recheck": ok, "recheck_children": len(cubes2)}
            print("RECHECK %s children=%d open_cubes_found=%s" % (plabel, len(cubes2), ok),
                  flush=True)
        # stage X
        splits, kids_x = {}, []
        for c in mine:
            lab = c["label"] + "-X"
            srec, cubes = split_cached(cl_x, nv, c["cnc"], args, work, lab, cache)
            print("SPLIT %s %s" % (lab, json.dumps(
                dict((a, b) for a, b in srec.items() if a != "march"))), flush=True)
            ks = jd.child_specs(dict(specs[inst], pmode="XOR"), lab, c["cnc"], cubes)
            splits[c["label"]] = (srec, ks)
            kids_x.extend(ks)
            save()
        del cl_x
        res_x = run_cached(kids_x, args.limit, args.workers, work, on_result, deadline, cache)
        bx = dict((r["step"], r) for r in res_x)
        # stage E
        kids_e = []
        for c in mine:
            for k in splits[c["label"]][1]:
                if fl.classify(bx[k["label"]], cp.FOUND) == "timeout":
                    s = dict(k)
                    s["pmode"] = "E"
                    s["label"] = k["label"] + "-E"
                    kids_e.append(s)
        print("STAGE_E %s grandchildren=%d" % (key, len(kids_e)), flush=True)
        res_e = run_cached(kids_e, args.limit, args.workers, work, on_result, deadline, cache)
        be = dict((r["step"], r) for r in res_e)
        stop = any(r.get("status") == cd.NOT_RUN for r in res_x + res_e)
        # states
        cube_states, by_parent, all_gc = {}, {}, []
        for c in mine:
            srec, ks = splits[c["label"]]
            gs, xs, es = [], [], []
            for k in ks:
                rx = bx[k["label"]]
                re_ = be.get(k["label"] + "-E")
                xs.append(rx)
                if re_ is not None:
                    es.append(re_)
                gs.append(fl.gc_state(fl.classify(rx, cp.FOUND),
                                      fl.classify(re_, cp.FOUND) if re_ else None))
            cs = fl.combine(gs)
            cube_states[c["label"]] = cs
            by_parent.setdefault(c["parent"], []).append(cs)
            all_gc.extend(gs)
            cost_x = round(cd.parent_cost(xs, args.limit) + float(srec.get("march_seconds") or 0), 2)
            cost_e = cd.parent_cost(es, args.limit)
            info = {"state": cs, "grandchildren": len(gs), "closed_x": gs.count("CLOSED_X"),
                    "closed_e": gs.count("CLOSED_E"), "open": gs.count("OPEN"),
                    "cost_x": cost_x, "cost_e": cost_e, "cuber": srec.get("cuber")}
            entry["cubes"].append(dict(info, label=c["label"], parent=c["parent"]))
            print("CUBE %s %s" % (c["label"], json.dumps(info)), flush=True)
        pstates = {}
        for pc, sts in sorted(by_parent.items()):
            pstates[pc] = fl.combine(sts)
            entry["parents"].setdefault(str(pc), {})["state"] = pstates[pc]
            print("PARENT %s %s" % (jd.parent_label(inst, pc), json.dumps(
                {"state": pstates[pc], "open_cubes": len(sts),
                 "closed": sum(1 for s in sts if s in fl.CLOSED)})), flush=True)
        entry["summary"] = fl.family_summary(key, cube_states, pstates, all_gc, stop)
        entry["summary"]["cost_x"] = round(sum(x["cost_x"] for x in entry["cubes"]), 2)
        entry["summary"]["cost_e"] = round(sum(x["cost_e"] for x in entry["cubes"]), 2)
        print("SUMMARY %s %s" % (key, json.dumps(entry["summary"], sort_keys=True)), flush=True)
        save()

    v = {"status": "RAN", "control": st["control"], "plan_public": True, "tests": "PASS",
         "recheck": "ok" if recheck_all else "unverified"}
    if flags["bug"]:
        v["bug"] = "BUG"
    v["sum6"] = "SUM6_LE_14_FOUND" if flags["found"] else "NO_14_GATE_CIRCUIT_FOUND"
    for key, t in sorted(st["targets"].items()):
        s = t.get("summary", {})
        v[key] = s.get("verdict", "NONE")
        if "closed" in s:
            v["cubes_" + key] = "%d/%d" % (s["closed"], s["cubes_expected"])
            v["parents_" + key] = "%d/%d" % (s["parents_closed_total"], s["parents_total"])
            v["rescued_by_E_" + key] = s["gc_closed_e"]
    st["flags"] = flags
    st["wall_seconds"] = round(time.time() - t_start, 1)
    return finish(v, 0)


if __name__ == "__main__":
    sys.exit(main())
