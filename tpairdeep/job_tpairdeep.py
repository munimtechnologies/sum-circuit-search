# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job tpairdeep-v1: close or open the two TB cubes that tpair-v1 left
unanswered (TB-00, TB-01), and so decide whether size(T) = 12 for
T(y; x0..x3) = 2y + x0 + x1 + x2 + x3.

Plan and frozen predictions: PLAN-TPAIRDEEP-2026-12-23.md. Rules: tdeep.py.

  long      TB-00 and TB-01 whole, one CaDiCaL run each (--long-limit),
            in a background pool of --long-workers.
  controls  K4 (SAT, 36 s whole in tpair-v1) and TB-09 (UNSAT, 66 s), each
            split by march_cu at --depth, every child solved.
  level 1   TB-00 and TB-01 split by march_cu at --depth, every child solved
            (--limit).
  level 2   every level-1 child that timed out is split again at --redepth,
            every grandchild solved (--relimit).

Every model is lifted to a circuit for T and checked on all 32 rows by two
evaluators (tpair.describe). UNSAT answers are CaDiCaL answers without proof
files. Encoder and checkers: released files, fetched by fetch_tdeep.py.
"""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tdeep as td  # noqa: E402

CODE_FILES = ("tdeep.py", "job_tpairdeep.py", "test_tpairdeep.py", "fetch_tdeep.py",
              "extcore.py", "tpair.py", "job_tpair.py", "cncpilot.py", "job_cncpilot.py",
              "build_march.py")


def mods():
    """The fetched modules (imported late so the pure tests need none)."""
    import cncpilot as cp
    import job_cncpilot as jp
    import job_tpair as jt
    import tpair as tp
    return cp, jp, jt, tp


def solve_child(spec):
    """job_tpair.solve_one with the literals of spec['cnc'] added as unit
    clauses after the family's clauses (and after the TB cube's units)."""
    cp, jp, jt, tp = mods()
    orig = jt.build
    extra = [[int(x)] for x in (spec.get("cnc") or [])]
    timing = {}

    def build2(s):
        t = time.time()
        e, cl = orig(s)
        cl = list(cl) + extra
        timing["build"] = time.time() - t
        return e, cl

    jt.build = build2
    try:
        t0 = time.time()
        out = jt.solve_one(spec)
        total = time.time() - t0
    finally:
        jt.build = orig
    out["build_seconds"] = round(timing.get("build", 0.0), 2)
    out["solve_seconds"] = round(total - timing.get("build", 0.0), 2)
    out["status"] = tp.status_of(out)
    return out


def split(nv, clauses, prefix, depth, march, march_limit, work_dir, label):
    """Split (instance + prefix units): march_cu at a static depth, or the
    simple splitter if march_cu is missing or gives no non-empty cube."""
    cp, jp, jt, tp = mods()
    os.makedirs(work_dir, exist_ok=True)
    cl = list(clauses) + [[int(x)] for x in prefix]
    cnf = os.path.join(work_dir, label + ".cnf")
    with open(cnf, "w") as fh:
        fh.write(cp.dimacs_text(nv, cl))
    rec = {"label": label, "depth": depth}
    cubes = []
    if os.path.isfile(march) and os.access(march, os.X_OK):
        r, cubes = jp.run_march(march, cnf, cnf + ".icnf", depth, march_limit)
        r["stdout_tail"] = r.get("stdout_tail", "")[-600:]
        rec["march"] = r
        if r["status"] == "ok" and any(cubes):
            rec["cuber"] = "march_cu"
    else:
        rec["march"] = {"status": "march_cu missing", "path": march}
    if rec.get("cuber") != "march_cu":
        cubes = cp.simple_cubes(cl, depth)
        rec["cuber"] = "simple"
    for f in (cnf, cnf + ".icnf"):
        if os.path.exists(f):
            os.remove(f)
    rec["n_children"] = len(cubes)
    rec["march_seconds"] = rec["march"].get("seconds", 0.0) if rec["cuber"] == "march_cu" else 0.0
    return rec, cubes


def run_pool(specs, workers, work_dir, on_result, deadline=None, poll=0.5):
    """Each spec in a child process of this file, at most `workers` at a
    time, killed after spec['limit'] seconds. No child starts after
    `deadline` (unix time); those are reported as not_run. Results in spec
    order."""
    cp, jp, jt, tp = mods()
    os.makedirs(work_dir, exist_ok=True)
    pending = list(specs)
    running = []
    done = {}
    while pending or running:
        while pending and len(running) < workers:
            spec = pending.pop(0)
            if deadline is not None and time.time() >= deadline:
                res = {"step": spec["label"], "limit": spec["limit"], "seconds": 0.0,
                       "cnc": spec.get("cnc"), "status": td.NOT_RUN}
                done[spec["label"]] = res
                on_result(res, spec)
                continue
            base = os.path.join(work_dir, spec["label"])
            with open(base + ".spec.json", "w") as fh:
                json.dump(spec, fh)
            fo = open(base + ".out", "w")
            fe = open(base + ".err", "w")
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--one",
                                  base + ".spec.json"], stdout=fo, stderr=fe)
            running.append((spec, p, time.time(), fo, fe, base))
        if not running:
            continue
        time.sleep(poll)
        still = []
        for item in running:
            spec, p, t0, fo, fe, base = item
            rc = p.poll()
            if rc is None and time.time() - t0 <= spec["limit"]:
                still.append(item)
                continue
            if rc is None:
                p.kill()
                p.wait()
            fo.close()
            fe.close()
            res = {"step": spec["label"], "limit": spec["limit"],
                   "seconds": round(time.time() - t0, 1), "cnc": spec.get("cnc")}
            if rc is None:
                res["status"] = "timeout"
            else:
                res.update(jt.read_child(base, rc))
            done[spec["label"]] = res
            on_result(res, spec)
        running = still
    return [done[s["label"]] for s in specs]


def sha(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return None


def run_tests():
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_tpairdeep"],
                           cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, timeout=1800)
        return {"ok": p.returncode == 0, "returncode": p.returncode, "tail": p.stdout[-4000:]}
    except Exception as exc:
        return {"ok": False, "returncode": None, "tail": repr(exc)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--work-dir", default="/tmp/tpairdeep-work")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--long-workers", type=int, default=2)
    ap.add_argument("--depth", type=int, default=8)
    ap.add_argument("--redepth", type=int, default=4)
    ap.add_argument("--limit", type=int, default=600)
    ap.add_argument("--relimit", type=int, default=900)
    ap.add_argument("--control-limit", type=int, default=300)
    ap.add_argument("--long-limit", type=int, default=18000)
    ap.add_argument("--march-limit", type=int, default=600)
    ap.add_argument("--budget-minutes", type=float, default=320.0)
    ap.add_argument("--solver", default="cadical195")
    ap.add_argument("--no-long", action="store_true")
    ap.add_argument("--no-tests", action="store_true")
    args = ap.parse_args(argv)
    if args.one:
        with open(args.one) as fh:
            spec = json.load(fh)
        print(json.dumps(solve_child(spec)))
        return 0

    cp, jp, jt, tp = mods()
    import fetch_tdeep as ft
    t_start = time.time()
    deadline = t_start + 60.0 * args.budget_minutes
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-tpairdeep.json")
    work = args.work_dir
    lock = threading.RLock()
    st = {"job": "tpairdeep-v1", "args": vars(args),
          "code_sha256": dict((f, sha(os.path.join(HERE, f))) for f in CODE_FILES),
          "machine": {"cpus": os.cpu_count(), "python": platform.python_version(),
                      "platform": platform.platform()},
          "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "instances": {}, "controls": {}, "targets": {}, "long": {}}
    st["code_match"] = dict((f, st["code_sha256"].get(f) == ft.FILES[f][1]) for f in ft.FILES)
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    print("CODE_MATCH %s" % json.dumps(st["code_match"], sort_keys=True), flush=True)
    print("MACHINE %s" % json.dumps(st["machine"]), flush=True)

    def save():
        with lock:
            with open(path + ".tmp", "w") as fh:
                json.dump(st, fh, indent=1)
            os.replace(path + ".tmp", path)

    written = {"K4": 0}

    def on_result(res, spec):
        with lock:
            print(json.dumps(td.strip(res)), flush=True)
            if res.get("status") == "sat_verified" and res["step"].startswith("K4"):
                written["K4"] += 1
                if written["K4"] > 2:      # keep two control circuits, not hundreds
                    return
            if res.get("status") in ("sat_verified", "sat_BAD") and res.get("lifted"):
                base = os.path.join(args.out_dir, "circuit-%s" % res["step"])
                with open(base + ".json", "w") as fh:
                    json.dump({"step": res["step"], "spec": spec, "cprime": res.get("cprime"),
                               "lifted": res["lifted"], "status": res["status"]}, fh, indent=1)
                with open(base + ".txt", "w") as fh:
                    fh.write(tp.netlist(res["lifted"]))

    save()
    if args.no_tests:
        st["tests"] = {"ok": True, "skipped": True}
    else:
        st["tests"] = run_tests()
    print("TESTS %s" % ("OK" if st["tests"]["ok"] else "FAILED"), flush=True)
    print(st["tests"].get("tail", "")[-1500:], flush=True)
    save()

    # ---- instances ------------------------------------------------------
    specs = {}
    for s in td.TARGETS + (td.CONTROL_UNSAT_CUBE,):
        specs[td.tb_label(s)] = tp.make_spec(td.tb_label(s), 4, 10, 3, 0, 2, 1, args.limit,
                                             cube=s, solver=args.solver)
    specs["K4"] = tp.make_spec("K4", 4, 10, 3, 0, 2, 2, args.control_limit, expect="sat",
                               solver=args.solver)
    built = {}
    instances_ok = True
    for lb in sorted(specs):
        e, cl = jt.build(specs[lb])
        want = td.EXPECTED["K4" if lb == "K4" else "TB"]
        ok = (e.nv, len(cl)) == want
        instances_ok = instances_ok and ok
        built[lb] = (e.nv, cl)
        st["instances"][lb] = {"vars": e.nv, "clauses": len(cl), "expected": list(want),
                               "matches_tpair_v1": ok}
        print("INSTANCE %s %s" % (lb, json.dumps(st["instances"][lb])), flush=True)
    save()

    # ---- long route (background) ----------------------------------------
    long_specs = []
    for s in td.TARGETS:
        sp = dict(specs[td.tb_label(s)])
        sp["label"] = td.tb_label(s) + "-long"
        sp["limit"] = args.long_limit
        long_specs.append(sp)

    def on_long(res, spec):
        on_result(res, spec)
        with lock:
            st["long"][spec["label"]] = td.strip(res)
        save()

    th = None
    if not args.no_long:
        th = threading.Thread(target=run_pool, args=(long_specs, args.long_workers,
                                                     os.path.join(work, "long"), on_long))
        th.start()
        print("LONG started %s limit=%d" % (json.dumps([s["label"] for s in long_specs]),
                                            args.long_limit), flush=True)

    # ---- controls -------------------------------------------------------
    ctrl = (("K4", "sat"), (td.tb_label(td.CONTROL_UNSAT_CUBE), "unsat"))
    ckids = []
    csplit = {}
    for lb, want in ctrl:
        nv, cl = built[lb]
        rec, cubes = split(nv, cl, [], args.depth, jp.MARCH, args.march_limit, work, lb)
        print("SPLIT %s %s" % (lb, json.dumps(dict((a, b) for a, b in rec.items()
                                                    if a != "march"))), flush=True)
        kids = td.child_specs(specs[lb], lb, [], cubes, args.control_limit)
        csplit[lb] = (rec, kids)
        ckids.extend(kids)
    cres = run_pool(ckids, args.workers, os.path.join(work, "ctrl"),
                    on_result, deadline + 3600.0)
    by = dict((r["step"], td.strip(r)) for r in cres)
    cstates = {}
    for lb, want in ctrl:
        rec, kids = csplit[lb]
        rs = [by[k["label"]] for k in kids]
        cstates[lb] = td.control_state(want, rs)
        with lock:
            st["controls"][lb] = {"want": want, "split": rec, "state": cstates[lb],
                                  "children": rs}
        print("CONTROL %s want=%s -> %s (%d children, %d answered)" % (
            lb, want, cstates[lb], len(rs),
            sum(1 for r in rs if r.get("status") in td.ANSWERED)), flush=True)
    with lock:
        st["control"] = td.control_verdict(cstates, instances_ok)
    print("CONTROLS %s %s" % (st["control"], json.dumps(cstates, sort_keys=True)), flush=True)
    save()

    # ---- level 1 --------------------------------------------------------
    l1 = {}
    kids_all = []
    for s in td.TARGETS:
        lb = td.tb_label(s)
        nv, cl = built[lb]
        rec, cubes = split(nv, cl, [], args.depth, jp.MARCH, args.march_limit, work, lb)
        print("SPLIT %s %s" % (lb, json.dumps(dict((a, b) for a, b in rec.items()
                                                    if a != "march"))), flush=True)
        kids = td.child_specs(specs[lb], lb, [], cubes, args.limit)
        l1[lb] = (rec, kids)
        kids_all.extend(kids)
        with lock:
            st["targets"][lb] = {"split": rec, "level1": [], "level2": {}}
        save()
    r1 = run_pool(kids_all, args.workers, os.path.join(work, "l1"), on_result, deadline)
    by1 = dict((r["step"], td.strip(r)) for r in r1)
    with lock:
        for lb, (rec, kids) in l1.items():
            st["targets"][lb]["level1"] = [by1[k["label"]] for k in kids]
    save()

    # ---- level 2 --------------------------------------------------------
    gkids = []
    gmap = {}
    for s in td.TARGETS:
        lb = td.tb_label(s)
        nv, cl = built[lb]
        for k in l1[lb][1]:
            r = by1[k["label"]]
            if r.get("status") != "timeout":
                continue
            rec, cubes = split(nv, cl, k["cnc"], args.redepth, jp.MARCH, args.march_limit,
                               work, k["label"])
            print("RESPLIT %s %s" % (k["label"], json.dumps(dict(
                (a, b) for a, b in rec.items() if a != "march"))), flush=True)
            g = td.child_specs(specs[lb], k["label"], k["cnc"], cubes, args.relimit)
            gmap[k["label"]] = (lb, rec, g)
            gkids.extend(g)
    r2 = run_pool(gkids, args.workers, os.path.join(work, "l2"), on_result, deadline)
    by2 = dict((r["step"], td.strip(r)) for r in r2)
    with lock:
        for clb, (lb, rec, g) in gmap.items():
            st["targets"][lb]["level2"][clb] = {"split": rec,
                                                "children": [by2[x["label"]] for x in g]}
    save()

    # ---- wait for the long route, then verdicts -------------------------
    if th is not None:
        th.join()
    states = {}
    found_gates = []
    for s in td.TARGETS:
        lb = td.tb_label(s)
        t = st["targets"][lb]
        lv2 = dict((c, v["children"]) for c, v in t["level2"].items())
        lres = st["long"].get(lb + "-long")
        states[lb] = td.cube_state(t["level1"], lv2, lres)
        t["routes"] = td.routes(t["level1"], lv2, lres)
        t["state"] = states[lb]
        every = list(t["level1"]) + [x for v in lv2.values() for x in v] + ([lres] if lres else [])
        for r in every:
            if r.get("status") == "sat_verified" and r.get("lifted_gates") is not None:
                found_gates.append(r["lifted_gates"])
        n1 = len(t["level1"])
        a1 = sum(1 for r in t["level1"] if r.get("status") in td.ANSWERED)
        n2 = sum(len(v) for v in lv2.values())
        a2 = sum(1 for v in lv2.values() for r in v if r.get("status") in td.ANSWERED)
        cpu = sum(float(r.get("seconds") or 0.0) for v in lv2.values() for r in v) + sum(
            float(r.get("seconds") or 0.0) for r in t["level1"])
        t["counts"] = {"level1": n1, "level1_answered": a1, "level2": n2,
                       "level2_answered": a2, "cnc_child_seconds": round(cpu, 1),
                       "long": (lres or {}).get("status"),
                       "long_seconds": (lres or {}).get("seconds")}
        print("CUBE %s %s" % (lb, json.dumps({"state": states[lb], "routes": t["routes"],
                                               "counts": t["counts"]}, sort_keys=True)),
              flush=True)
    every_t = [r for t in st["targets"].values() for r in t["level1"]] + [
        r for t in st["targets"].values() for v in t["level2"].values() for r in v["children"]]
    v = {"control": st["control"], "tests": "TESTS_OK" if st["tests"]["ok"] else "TESTS_FAILED",
         "t": td.t_verdict(states, found_gates, st["control"], st["tests"]["ok"]),
         "TB-00": states.get("TB-00"), "TB-01": states.get("TB-01"),
         "budget_stop": any(r.get("status") == td.NOT_RUN for r in every_t),
         "code_all_match": all(st["code_match"].values()),
         "found_gates": min(found_gates) if found_gates else None}
    st["verdicts"] = v
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st["wall_seconds"] = round(time.time() - t_start, 1)
    save()
    print("VERDICT %s" % " ".join("%s=%s" % (a, v[a]) for a in sorted(v)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
