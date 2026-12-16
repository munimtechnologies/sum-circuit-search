# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job cncdeep-v1: split the timed-out sub-cubes of the cube-and-conquer
pilot 4 levels deeper and solve every child.

Plan and frozen predictions: PLAN-CNCDEEP-2026-12-16.md. Pilot:
GRADE-CNCPILOT-2026-12-16.md (verdict A=HARD, B=DEEPER, controls OK).

  controls  four pilot sub-cubes with known answers (V4 c29 SAT, V4 c28
            UNSAT, K3-h07-s0 c12 SAT, K3-h07-s0 c3 UNSAT), each re-split and
            every child solved (120 s cap).
  B         all 17 sub-cubes of CaseBX(5,12,3) cube (h=0, slot=0) that
            timed out at 300 s in the pilot: each re-split by march_cu at
            depth --depth, every child solved (300 s cap). Frozen verdict.
  A         exploratory: a seeded sample of --a-sample of the 25 timed-out
            sub-cubes of U2* cube f00-m000, same procedure.

Encoders, checkers and the pilot's own code are fetched by fetch_code.py
(tags v0.2.20 and v0.2.22 of github.com/munimtechnologies/sum-circuit-search).
Each child adds the parent's and its own cube literals as unit clauses to the
family's released encoding; every model is lifted and checked on every row
by the family's two independent checkers. A found circuit proves an upper
bound by itself. UNSAT children are CaDiCaL answers without proof files:
nothing here claims a family is empty.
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
import cncpilot as cp  # noqa: E402
import cncdeep as cd  # noqa: E402
import job_cncpilot as jp  # noqa: E402

CODE_FILES = ("cncdeep.py", "job_cncdeep.py", "test_cncdeep.py", "parents.json",
              "fetch_deep.py") + tuple(f for f in jp.CODE_FILES
                                       if f not in ("fetch_code.py", "test_cncpilot.py"))
CHILD = os.path.join(HERE, "job_cncpilot.py")


def load_parents(path=None):
    with open(path or os.path.join(HERE, "parents.json")) as fh:
        return json.load(fh)


def specs_by_label():
    out = {}
    for s, _ in jp.control_specs():
        out[s["label"]] = s
    for s in jp.target_specs():
        out[s["label"]] = s
    return out


def built(spec):
    """(nv, clauses, sha256 of the DIMACS text) exactly as the pilot hashed it."""
    e, clauses = jp.build(spec)
    text = cp.dimacs_text(e.nv, clauses)
    return e.nv, clauses, hashlib.sha256(text.encode()).hexdigest()


def parent_label(instance, cube):
    return "%s-c%05d" % (instance, cube)


def child_specs(spec, plabel, parent, cubes):
    out = []
    for j, c in enumerate(cubes):
        s = dict(spec)
        s["label"] = "%s-d%02d" % (plabel, j)
        s["cnc"] = [int(x) for x in parent] + [int(x) for x in c]
        out.append(s)
    return out


def split_parent(clauses, nv, parent, depth, march, march_limit, work_dir, plabel):
    """Split one parent sub-cube: march_cu on the instance plus the parent's
    literals as unit clauses, at a static depth; the simple splitter if
    march_cu is missing or gives no cubes. Returns (record, cubes)."""
    os.makedirs(work_dir, exist_ok=True)
    units = [[int(x)] for x in parent]
    cnf = os.path.join(work_dir, plabel + ".cnf")
    with open(cnf, "w") as fh:
        fh.write(cp.dimacs_text(nv, list(clauses) + units))
    rec = {"label": plabel}
    cubes = []
    if os.path.isfile(march) and os.access(march, os.X_OK):
        r, cubes = jp.run_march(march, cnf, cnf + ".icnf", depth, march_limit)
        r["stdout_tail"] = r.get("stdout_tail", "")[-600:]
        rec["march"] = r
        if r["status"] == "ok" and any(cubes):  # not only empty cubes
            rec["cuber"] = "march_cu"
    else:
        rec["march"] = {"status": "march_cu missing", "path": march}
    if rec.get("cuber") != "march_cu":
        cubes = cp.simple_cubes(list(clauses) + units, depth)
        rec["cuber"] = "simple"
    for f in (cnf, cnf + ".icnf"):
        if os.path.exists(f):
            os.remove(f)
    rec["depth"] = depth
    rec["n_children"] = len(cubes)
    rec["march_seconds"] = rec["march"].get("seconds", 0.0) if rec["cuber"] == "march_cu" else 0.0
    return rec, cubes


def check_parents(clauses, nv, parents, depth, march, march_limit, work_dir, label):
    """Re-run the pilot's march_cu split of the whole instance and compare
    the copied parent literals with it (a transcription check only)."""
    if not (os.path.isfile(march) and os.access(march, os.X_OK)):
        return {"status": "skipped (no march_cu)"}
    cnf = os.path.join(work_dir, label + "-full.cnf")
    os.makedirs(work_dir, exist_ok=True)
    with open(cnf, "w") as fh:
        fh.write(cp.dimacs_text(nv, clauses))
    r, cubes = jp.run_march(march, cnf, cnf + ".icnf", depth, march_limit)
    for f in (cnf, cnf + ".icnf"):
        if os.path.exists(f):
            os.remove(f)
    if r["status"] != "ok":
        return {"status": "march " + r["status"]}
    same = [p["cube"] for p in parents
            if p["cube"] < len(cubes) and cubes[p["cube"]] == [int(x) for x in p["cnc"]]]
    return {"status": "ok", "n_cubes": len(cubes), "parents": len(parents),
            "matching": len(same), "mismatched": [p["cube"] for p in parents
                                                  if p["cube"] not in same]}


def run_pool(specs, limit, workers, work_dir, on_result, deadline, poll=0.5):
    """Each spec in a child process (job_cncpilot.py --one), at most
    `workers` at a time, killed after `limit` seconds. No child starts after
    `deadline` (unix time); those are reported as not_run."""
    os.makedirs(work_dir, exist_ok=True)
    pending = list(specs)
    running = []
    done = {}
    while pending or running:
        while pending and len(running) < workers:
            spec = pending.pop(0)
            if time.time() >= deadline:
                res = {"step": spec["label"], "limit": limit, "seconds": 0.0,
                       "cnc": spec.get("cnc"), "status": cd.NOT_RUN}
                done[spec["label"]] = res
                on_result(res, spec)
                continue
            base = os.path.join(work_dir, spec["label"])
            with open(base + ".spec.json", "w") as fh:
                json.dump(spec, fh)
            fo = open(base + ".out", "w")
            fe = open(base + ".err", "w")
            p = subprocess.Popen([sys.executable, CHILD, "--one", base + ".spec.json"],
                                 stdout=fo, stderr=fe)
            running.append((spec, p, time.time(), fo, fe, base))
        if not running:
            continue
        time.sleep(poll)
        still = []
        for item in running:
            spec, p, t0, fo, fe, base = item
            rc = p.poll()
            if rc is None and time.time() - t0 <= limit:
                still.append(item)
                continue
            if rc is None:
                p.kill()
                p.wait()
            fo.close()
            fe.close()
            res = {"step": spec["label"], "limit": limit,
                   "seconds": round(time.time() - t0, 1), "cnc": spec.get("cnc")}
            if rc is None:
                res["status"] = "timeout"
            else:
                res.update(jp.read_child(base, rc))
            done[spec["label"]] = res
            on_result(res, spec)
        running = still
    return [done[s["label"]] for s in specs]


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
    ap.add_argument("--work-dir", default="/tmp/cncdeep-work")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--depth", type=int, default=4)
    ap.add_argument("--march-limit", type=int, default=600)
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--control-limit", type=int, default=120)
    ap.add_argument("--a-sample", type=int, default=6)
    ap.add_argument("--seed", type=int, default=20261216)
    ap.add_argument("--budget-minutes", type=float, default=300.0)
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--march", default=jp.MARCH)
    ap.add_argument("--targets", default="B,A")
    args = ap.parse_args(argv)
    t_start = time.time()
    deadline = t_start + 60.0 * args.budget_minutes
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-cncdeep.json")
    work = args.work_dir
    P = load_parents()
    specs = specs_by_label()
    st = {"job": "cncdeep-v1", "code_sha256": code_hashes(), "machine": jp.machine(),
          "args": vars(args), "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "instances": {}, "controls": [], "targets": {}}
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    print("MACHINE %s" % json.dumps(st["machine"]), flush=True)

    def save():
        with open(path + ".tmp", "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(path + ".tmp", path)

    def get(label):
        nv, cl, h = built(specs[label])
        want = P["instances"][label]
        ok = (h == want["cnf_sha256"] and nv == want["vars"] and len(cl) == want["clauses"])
        st["instances"][label] = {"vars": nv, "clauses": len(cl), "cnf_sha256": h,
                                  "matches_pilot": ok}
        print("INSTANCE %s %s" % (label, json.dumps(st["instances"][label])), flush=True)
        save()
        return nv, cl, ok

    def on_result(res, spec):
        print(json.dumps(cd.strip(res)), flush=True)
        if res.get("status") in cp.FOUND + ("sat_BAD",) and res.get("lifted"):
            base = os.path.join(args.out_dir, "circuit-%s" % res["step"])
            with open(base + ".json", "w") as fh:
                json.dump({"step": res["step"], "spec": spec, "result": res}, fh, indent=1)
            with open(base + ".txt", "w") as fh:
                fh.write(jp.netlist(spec, res["lifted"]))

    save()
    # ---- controls -------------------------------------------------------
    states = {}
    order = []
    for c in P["controls"]:
        if c["instance"] not in order:
            order.append(c["instance"])
    for inst in order:
        nv, cl, ok = get(inst)
        for c in [x for x in P["controls"] if x["instance"] == inst]:
            plabel = parent_label(inst, c["cube"])
            if not ok:
                states[plabel] = "FAILED"
                st["controls"].append({"label": plabel, "want": c["want"], "state": "MISMATCH",
                                       "control": "FAILED"})
                save()
                continue
            rec, cubes = split_parent(cl, nv, c["cnc"], args.depth, args.march,
                                      args.march_limit, work, plabel)
            print("SPLIT %s %s" % (plabel, json.dumps(
                dict((a, b) for a, b in rec.items() if a != "march"))), flush=True)
            kids = child_specs(specs[inst], plabel, c["cnc"], cubes)
            rs = [cd.strip(r) for r in run_pool(kids, args.control_limit, args.workers, work,
                                                on_result, deadline + 3600.0)]
            ps = cd.parent_state(rs)
            states[plabel] = cd.control_state(ps, c["want"])
            st["controls"].append({"label": plabel, "want": c["want"], "split": rec,
                                   "state": ps, "control": states[plabel], "children": rs})
            print("CONTROL %s want=%s state=%s -> %s" % (plabel, c["want"], ps, states[plabel]),
                  flush=True)
            save()
        del cl
    st["control"] = cp.control_verdict(states)
    print("CONTROLS %s %s" % (st["control"], json.dumps(states, sort_keys=True)), flush=True)
    save()

    # ---- targets --------------------------------------------------------
    wanted = [x.strip() for x in args.targets.split(",") if x.strip()]
    for key in wanted:
        info = P[key]
        inst = info["instance"]
        parents = list(info["parents"])
        if key == "A":
            idx = cp.sample_indices(len(parents), args.a_sample, args.seed)
            parents = [parents[i] for i in idx]
        entry = {"pilot": dict((a, b) for a, b in info.items() if a != "parents"),
                 "chosen": [p["cube"] for p in parents],
                 "exploratory": key == "A", "parents": [], "live": []}
        st["targets"][inst] = entry
        print("PARENTS %s %s" % (inst, json.dumps(entry["chosen"])), flush=True)
        nv, cl, ok = get(inst)
        if not ok:
            entry["summary"] = {"verdict": "CNF_MISMATCH"}
            print("SUMMARY %s %s" % (inst, json.dumps(entry["summary"])), flush=True)
            save()
            continue
        if not args.no_check:
            entry["parent_check"] = check_parents(cl, nv, parents,
                                                  P["instances"][inst]["pilot_depth"],
                                                  args.march, 1500, work, inst)
            print("PARENT_CHECK %s %s" % (inst, json.dumps(entry["parent_check"])), flush=True)
        splits = []
        kids_all = []
        for p in parents:
            plabel = parent_label(inst, p["cube"])
            rec, cubes = split_parent(cl, nv, p["cnc"], args.depth, args.march,
                                      args.march_limit, work, plabel)
            print("SPLIT %s %s" % (plabel, json.dumps(
                dict((a, b) for a, b in rec.items() if a != "march"))), flush=True)
            kids = child_specs(specs[inst], plabel, p["cnc"], cubes)
            splits.append((plabel, p, rec, kids))
            kids_all.extend(kids)
            entry["parents"].append({"label": plabel, "cube": p["cube"], "split": rec})
            save()
        del cl

        def on_target(res, spec, entry=entry):
            on_result(res, spec)
            entry["live"].append(cd.strip(res))
            save()

        results = run_pool(kids_all, args.limit, args.workers, work, on_target, deadline)
        by = dict((r["step"], cd.strip(r)) for r in results)
        pstates, costs = [], []
        entry["parents"] = []
        for plabel, p, rec, kids in splits:
            rs = [by[k["label"]] for k in kids]
            ps = cd.parent_state(rs)
            cost = round(cd.parent_cost(rs, args.limit) + float(rec.get("march_seconds") or 0.0), 2)
            pstates.append(ps)
            costs.append(cost)
            entry["parents"].append({"label": plabel, "cube": p["cube"], "split": rec,
                                     "state": ps, "cost_seconds": cost, "children": rs})
            n_ans = sum(1 for r in rs if r.get("status") in cp.ANSWERED)
            print("PARENT %s %s" % (plabel, json.dumps(
                {"state": ps, "children": len(rs), "answered": n_ans,
                 "cost_seconds": cost, "cuber": rec["cuber"]})), flush=True)
        del entry["live"]
        entry["summary"] = cd.deep_summary(pstates, costs, info)
        print("SUMMARY %s %s" % (inst, json.dumps(entry["summary"], sort_keys=True)), flush=True)
        save()

    v = {"control": st["control"]}
    for inst, t in sorted(st["targets"].items()):
        key = inst.split("-")[0] + ("_explore" if t.get("exploratory") else "")
        s = t.get("summary", {})
        v[key] = s.get("verdict", "NONE")
        if "closed" in s:
            v["closed_" + key] = "%d/%d" % (s["closed"], s["parents"])
    v["budget_stop"] = any(r.get("status") == cd.NOT_RUN
                           for t in st["targets"].values() for p in t.get("parents", [])
                           for r in p.get("children", []))
    st["verdicts"] = v
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st["wall_seconds"] = round(time.time() - t_start, 1)
    save()
    print("VERDICT %s" % " ".join("%s=%s" % (a, v[a]) for a in sorted(v)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
