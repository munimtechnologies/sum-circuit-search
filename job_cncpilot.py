# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job cncpilot-v1: a cube-and-conquer pilot on one open cube of each family
a 14-gate SUM_6 circuit must lie in.

Plan and frozen predictions: PLAN-CNCPILOT-2026-12-15.md.

  controls  V3 (U2*, (3,6,3), UNSAT), V4 (U2*, (4,9,3), SAT),
            K2-h03-s0 (Case B, (3,6,3), UNSAT), K3-h07-s0 (Case B, (4,10,3),
            SAT): each is split by march_cu at depth --control-depth and
            every sub-cube is solved.
  targets   A-f00-m000 = cube f00-m000 of U2Star2(5,12,3; 0->1) with the
            extras of u2star2 (job_u2star2.make_spec), and B-h00-s0 = cube
            (h=0, slot=0) of CaseBX(5,12,3) with leaf_xor, leaf_fanout 2 and
            the three extras (job_casebcube.make_spec). Each is split by
            march_cu (depths --depths, first one that finishes in time); a
            seeded uniform sample of --sample sub-cubes is solved with a
            --limit second cap each.

The encoders and checkers are the released files of
github.com/munimtechnologies/sum-circuit-search v0.2.20 (fetched by
fetch_code.py); this job only adds the sub-cube literals as unit clauses.
Every model is lifted and checked on every row by the family's two
independent checkers. A found circuit proves an upper bound by itself; UNSAT
sub-cubes only count work, nothing here claims a family is empty.
"""
import argparse
import gzip
import hashlib
import json
import os
import platform
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cncpilot as cp  # noqa: E402

CODE_FILES = ("cncpilot.py", "job_cncpilot.py", "test_cncpilot.py", "fetch_code.py",
              "build_march.py", "extcore.py", "job_sum6ub.py", "u2star.py",
              "job_u2star.py", "u2star2.py", "job_u2star2.py", "casebcore.py",
              "job_caseb.py", "casebcube.py", "job_casebcube.py")
MARCH = os.path.join(HERE, "CnC", "march_cu", "march_cu")


def family(name):
    """(job module, status function) of a family."""
    if name == "u2":
        import job_u2star as ju
        import job_u2star2 as mod
        return mod, ju.status_of
    if name == "cb":
        import job_casebcube as mod
        return mod, mod.status_of
    raise ValueError("unknown family %r" % (name,))


def u2_spec(label, n, k, m, cube=None):
    import job_u2star2 as j2
    s = j2.make_spec(label, n, k, m, cube)
    s["family"] = "u2"
    return s


def cb_spec(label, n, k, m, leaf, extra, h, slot):
    import job_casebcube as jx
    s = jx.make_spec(label, n, k, m, leaf, extra, h, slot)
    s["family"] = "cb"
    return s


def control_specs():
    return [(u2_spec("V3", 3, 6, 3), "unsat"),
            (u2_spec("V4", 4, 9, 3), "sat"),
            (cb_spec("K2-h03-s0", 3, 6, 3, False, False, 3, 0), "unsat"),
            (cb_spec("K3-h07-s0", 4, 10, 3, False, True, 7, 0), "sat")]


def target_specs():
    return [u2_spec("A-f00-m000", 5, 12, 3, (0, 0, 0, 0, 0)),
            cb_spec("B-h00-s0", 5, 12, 3, True, True, 0, 0)]


def build(spec):
    mod, _ = family(spec["family"])
    return mod.build(spec)


def solve_child(spec):
    """Solve one (sub-)cube: the family's own solve_one, with the literals of
    spec['cnc'] added as unit clauses."""
    mod, status_of = family(spec["family"])
    orig = mod.build
    extra = [[int(x)] for x in (spec.get("cnc") or [])]
    timing = {}

    def build2(s):
        t = time.time()
        e, cl = orig(s)
        cl = list(cl) + extra
        timing["build"] = time.time() - t
        return e, cl

    mod.build = build2
    try:
        t0 = time.time()
        out = mod.solve_one(spec)
        total = time.time() - t0
    finally:
        mod.build = orig
    out["build_seconds"] = round(timing.get("build", 0.0), 2)
    out["solve_seconds"] = round(total - timing.get("build", 0.0), 2)
    out["status"] = status_of(out)
    return out


def read_child(base, rc):
    try:
        with open(base + ".out") as fh:
            lines = [l for l in fh.read().splitlines() if l.startswith("{")]
    except OSError:
        lines = []
    if rc != 0 or not lines:
        err = ""
        try:
            with open(base + ".err") as fh:
                err = fh.read()[-2000:]
        except OSError:
            pass
        return {"status": "error", "returncode": rc, "stderr": err}
    return json.loads(lines[-1])


def run_pool(specs, limit, workers, work_dir, on_result, poll=1.0):
    """Each spec in a child process of this file, at most `workers` at a
    time, killed after `limit` seconds. Returns the results in spec order."""
    os.makedirs(work_dir, exist_ok=True)
    pending = list(specs)
    running = []
    done = {}
    while pending or running:
        while pending and len(running) < workers:
            spec = pending.pop(0)
            base = os.path.join(work_dir, spec["label"])
            with open(base + ".spec.json", "w") as fh:
                json.dump(spec, fh)
            fo = open(base + ".out", "w")
            fe = open(base + ".err", "w")
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--one",
                                  base + ".spec.json"], stdout=fo, stderr=fe)
            running.append((spec, p, time.time(), fo, fe, base))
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
                res.update(read_child(base, rc))
            done[spec["label"]] = res
            on_result(res, spec)
        running = still
    return [done[s["label"]] for s in specs]


def run_march(march, cnf_path, cubes_path, depth, limit):
    """march_cu at a static depth; (record, cubes)."""
    if os.path.exists(cubes_path):
        os.remove(cubes_path)
    t0 = time.time()
    try:
        p = subprocess.run([march, cnf_path, "-d", str(depth), "-o", cubes_path],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit)
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "depth": depth, "limit": limit,
                "seconds": round(time.time() - t0, 1)}, []
    text = p.stdout.decode("utf-8", "replace")
    info = cp.parse_march_stdout(text)
    cubes = []
    if os.path.exists(cubes_path):
        with open(cubes_path) as fh:
            cubes = cp.parse_cubes(fh.read())
    rec = {"status": "ok", "depth": depth, "limit": limit, "returncode": p.returncode,
           "seconds": round(time.time() - t0, 1), "march_status": info["status"],
           "n_cubes": len(cubes), "stdout_tail": text[-2500:]}
    if info["status"] == "SAT" and info["model"]:
        cubes = [info["model"]]
        rec["n_cubes"] = 1
        rec["note"] = "march_cu found a model; it is checked as the only cube"
    if not cubes:
        rec["status"] = "no_cubes"
    return rec, cubes


def make_cubes(spec, out_dir, depths, limits, simple_depth, march):
    """Write the instance, split it; (record, cubes)."""
    e, clauses = build(spec)
    inst = os.path.join(out_dir, "instances")
    os.makedirs(inst, exist_ok=True)
    text = cp.dimacs_text(e.nv, clauses)
    cnf = os.path.join(out_dir, "work", spec["label"] + ".cnf")
    os.makedirs(os.path.dirname(cnf), exist_ok=True)
    with open(cnf, "w") as fh:
        fh.write(text)
    with gzip.open(os.path.join(inst, spec["label"] + ".cnf.gz"), "wt") as fh:
        fh.write(text)
    rec = {"vars": e.nv, "clauses": len(clauses),
           "cnf_sha256": hashlib.sha256(text.encode()).hexdigest(), "attempts": []}
    del text
    if os.path.isfile(march) and os.access(march, os.X_OK):
        for d, lim in zip(depths, limits):
            r, cubes = run_march(march, cnf, cnf + ".icnf", d, lim)
            rec["attempts"].append(r)
            if r["status"] == "ok":
                rec["cuber"] = "march_cu"
                rec["depth"] = d
                return rec, cubes
    else:
        rec["attempts"].append({"status": "march_cu missing", "path": march})
    cubes = cp.simple_cubes(clauses, simple_depth)
    rec["cuber"] = "simple"
    rec["depth"] = simple_depth
    return rec, cubes


def sub_specs(spec, cubes, indices):
    out = []
    for i in indices:
        s = dict(spec)
        s["label"] = "%s-c%05d" % (spec["label"], i)
        s["cnc"] = list(cubes[i])
        out.append(s)
    return out


def netlist(spec, lifted):
    if spec["family"] == "u2":
        import job_sum6ub as js
        return js.netlist(lifted)
    import job_caseb as jc
    return jc.netlist(lifted)


def code_hashes():
    out = {}
    for name in CODE_FILES:
        try:
            with open(os.path.join(HERE, name), "rb") as fh:
                out[name] = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            out[name] = None
    return out


def machine():
    model = None
    try:
        with open("/proc/cpuinfo") as fh:
            for line in fh:
                if line.startswith("model name"):
                    model = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    return {"cpu_model": model, "cpus": os.cpu_count(), "python": platform.python_version()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--control-depth", type=int, default=5)
    ap.add_argument("--control-limit", type=int, default=120)
    ap.add_argument("--depths", default="10,8")
    ap.add_argument("--march-limits", default="1500,900")
    ap.add_argument("--simple-depth", type=int, default=8)
    ap.add_argument("--sample", type=int, default=40)
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261215)
    ap.add_argument("--march", default=MARCH)
    ap.add_argument("--targets", default="A,B")
    args = ap.parse_args(argv)
    if args.one:
        with open(args.one) as fh:
            spec = json.load(fh)
        print(json.dumps(solve_child(spec)))
        return 0
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-cncpilot.json")
    work = os.path.join(args.out_dir, "work")
    depths = [int(x) for x in args.depths.split(",")]
    limits = [int(x) for x in args.march_limits.split(",")]
    st = {"job": "cncpilot-v1", "code_sha256": code_hashes(), "machine": machine(),
          "args": vars(args), "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "controls": {}, "targets": {}}
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    print("MACHINE %s" % json.dumps(st["machine"]), flush=True)

    def save():
        with open(path + ".tmp", "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(path + ".tmp", path)

    def on_result(res, spec):
        short = dict((a, b) for a, b in res.items()
                     if a not in ("cprime", "d", "lifted", "stderr"))
        print(json.dumps(short), flush=True)
        if res.get("status") in cp.FOUND + ("sat_BAD",) and res.get("lifted"):
            base = os.path.join(args.out_dir, "circuit-%s" % res["step"])
            with open(base + ".json", "w") as fh:
                json.dump({"step": res["step"], "spec": spec, "result": res}, fh, indent=1)
            with open(base + ".txt", "w") as fh:
                fh.write(netlist(spec, res["lifted"]))

    save()
    states = {}
    for spec, want in control_specs():
        rec, cubes = make_cubes(spec, args.out_dir, [args.control_depth], [600],
                                args.control_depth, args.march)
        print("CUBES %s %s" % (spec["label"], json.dumps(
            dict((a, b) for a, b in rec.items() if a != "attempts"))), flush=True)
        subs = sub_specs(spec, cubes, range(len(cubes)))
        found = []

        def keep_one(res, s, found=found):
            # write at most one circuit file per control
            if res.get("status") in cp.FOUND and found:
                res = dict(res)
                res.pop("lifted", None)
            elif res.get("status") in cp.FOUND:
                found.append(res["step"])
            on_result(res, s)

        results = run_pool(subs, args.control_limit, args.workers, work, keep_one, poll=0.2)
        for r in results:
            r.pop("cprime", None)
            r.pop("d", None)
            r.pop("lifted", None)
        states[spec["label"]] = cp.control_state(results, want)
        st["controls"][spec["label"]] = {"want": want, "cubing": rec, "state": states[spec["label"]],
                                         "results": results}
        save()
    st["control"] = cp.control_verdict(states)
    print("CONTROLS %s %s" % (st["control"], json.dumps(states, sort_keys=True)), flush=True)
    save()

    wanted = set(args.targets.split(","))
    for spec in target_specs():
        if spec["label"][0] not in wanted:
            continue
        rec, cubes = make_cubes(spec, args.out_dir, depths, limits, args.simple_depth,
                                args.march)
        with open(os.path.join(args.out_dir, "cubes-%s.icnf" % spec["label"]), "w") as fh:
            fh.write(cp.cubes_text(cubes))
        print("CUBES %s %s" % (spec["label"], json.dumps(
            dict((a, b) for a, b in rec.items() if a != "attempts"))), flush=True)
        for a in rec["attempts"]:
            print("MARCH %s %s" % (spec["label"], json.dumps(
                dict((x, y) for x, y in a.items() if x != "stdout_tail"))), flush=True)
        idx = cp.sample_indices(len(cubes), args.sample, args.seed)
        entry = {"cubing": rec, "sample_indices": idx, "results": []}
        st["targets"][spec["label"]] = entry
        save()

        def on_target(res, s, entry=entry):
            on_result(res, s)
            entry["results"].append(dict((a, b) for a, b in res.items()
                                         if a not in ("cprime", "d", "lifted")))
            save()

        results = run_pool(sub_specs(spec, cubes, idx), args.limit, args.workers, work,
                           on_target)
        entry["summary"] = cp.summarize(results, len(cubes), args.limit)
        print("SUMMARY %s %s" % (spec["label"], json.dumps(entry["summary"], sort_keys=True)),
              flush=True)
        save()

    every = [r for c in st["controls"].values() for r in c["results"]] + \
            [r for t in st["targets"].values() for r in t["results"]]
    v = {"control": st["control"]}
    if any(r.get("status") == "sat_BAD" for r in every):
        v["bug"] = "BUG_UNVERIFIED_CIRCUIT"
    for label, t in sorted(st["targets"].items()):
        v[label.split("-")[0]] = t["summary"]["verdict"]
        v["cuber_" + label.split("-")[0]] = "%s@%s" % (t["cubing"]["cuber"], t["cubing"]["depth"])
    st["verdicts"] = v
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    print("VERDICT %s" % " ".join("%s=%s" % (a, v[a]) for a in sorted(v)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
