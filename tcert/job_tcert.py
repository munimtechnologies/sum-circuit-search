# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job tcert-v1: proof-check the solver answers behind size(T) = 12 for
T = 2y + x0 + x1 + x2 + x3. Plan and frozen predictions: PLAN-TCERT-2026-12-28.md.

  tools     CaDiCaL rel-2.1.3 and cake_lpr (pinned commit), built by the
            released job_cert.build_tools (git), or from GitHub tarballs of the
            same versions if git fails; tool controls: a pigeonhole proof must
            verify and an empty proof must be rejected (job_cert.controls).
  pins      the published encoder's TA / TB / K4 instance sizes must equal
            tpair-v1's; extcore.py, tpair.py and job_tpair.py must have the
            SHA-256 printed by tpair-v1 / tpairdeep-v1.
  cover     for both encoders: the formula holds every pairwise at-most-one
            clause over the 14 source flags, each TB cube's units are exactly
            "no source other than s", and the 14 cubes cover every assignment
            with at most one source (enumerated).
  controls  A-K3 UNSAT, A-K4 SAT (published encoder); B-K1 SAT, B-E2 UNSAT,
            B-E4 UNSAT, B-K4 SAT (second encoder). UNSAT means certified.
  targets   TA and TB-00 .. TB-13 under each encoder, whole, CaDiCaL with a
            binary LRAT proof, every proof checked by cake_lpr ("s VERIFIED
            UNSAT" is the only accepted answer). A SAT answer is decoded and
            checked by tpair.describe (extcore evaluation, independent
            re-evaluation, cube check) and enc_ext2.phases_ok.
A timeout is never UNSAT. Proofs and CNFs are deleted after checking; their
sizes and SHA-256 are kept. Results: out/results-tcert.json, stdout lines CODE,
CODE_MATCH, MACHINE, TESTS, HAND12, WMEMBER, TOOLS, PIN, COVER, ITEM, SUMMARY,
VERDICT.
"""
import argparse
import gzip
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import tcert as tc  # noqa: E402

CODE_FILES = ("tcert.py", "job_tcert.py", "test_tcert.py", "fetch_tcert.py", "extcore.py",
              "tpair.py", "job_tpair.py", "enc_ext2.py", "test_enc_ext2.py", "job_f51cert.py",
              "job_cert.py", "brute.py")
PINNED = {
    "extcore.py": "729de04e022f872966081a84cbacf8a161e4c39e883d28eca811a2e3ffc6482f",
    "tpair.py": "4917c4d14f35dbd89711a38d1c41ad3e875e20b28fb7c8f510fe7d69ff6fb6a3",
    "job_tpair.py": "6bdc6cb122e53586a8f026039ad8147ff89878c7025df03e38f6e5266055286a",
}
KEEP_CNF = ("-TA", "-TB-00", "-TB-01")     # target CNFs kept (gzip) in out/instances


def sha(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return None


def run_tests():
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_tcert", "test_enc_ext2"],
                           cwd=HERE, capture_output=True, text=True, timeout=1800)
        return {"ok": p.returncode == 0, "returncode": p.returncode,
                "tail": (p.stdout + p.stderr)[-5000:]}
    except Exception as exc:          # report, never hide
        return {"ok": False, "error": repr(exc)}


def build_item(it):
    """(spec, encoder object, clauses, source-flag variables) for an item."""
    import tpair as tp
    label, enc, (n, k, m, c1, c2, ms), cube, expect, kind, limit = it
    spec = tp.make_spec(label, n, k, m, c1, c2, ms, limit, cube=cube, expect=expect)
    if enc == "A":
        import job_tpair as jt
        e, cl = jt.build(spec)
        return spec, e, list(cl), list(e.M)
    import enc_ext2 as e2
    e = e2.Ext2(n, k, m, c1, c2, max_sources=ms)
    cl = list(e.clauses)
    if cube is not None:
        cl.extend(tc.ext2_cube_clauses(e, cube))
    return spec, e, cl, list(e.src)


def check_model(spec, e, model):
    import tpair as tp
    import enc_ext2 as e2
    dec = e.decode(model)
    info = tp.describe(dec, spec)
    info["ext2_phases_ok"] = bool(e2.phases_ok(dec, spec["c1"], spec["c2"]))
    ok = all(info.get(x) for x in ("phases_ok", "lifted_ok", "independent_ok", "cube_ok",
                                   "ext2_phases_ok"))
    return ok, info


def tarball_tools(jc, tools_dir, log):
    """Fallback when git fails: the same pinned versions from GitHub tarballs."""
    out = {}
    cad_dir = os.path.join(tools_dir, "cadical-" + jc.CADICAL_TAG)
    cad = os.path.join(cad_dir, "build", "cadical")
    cake_dir = os.path.join(tools_dir, "cake_lpr-" + jc.CAKE_COMMIT[:7])
    cake = os.path.join(cake_dir, "cake_lpr")
    todo = []
    if not os.path.exists(cad):
        todo.append(("cadical", "https://github.com/arminbiere/cadical/archive/refs/tags/%s.tar.gz"
                     % jc.CADICAL_TAG, cad_dir, "./configure && make -j2"))
    if not os.path.exists(cake):
        todo.append(("cake", "https://github.com/tanyongkiam/cake_lpr/archive/%s.tar.gz"
                     % jc.CAKE_COMMIT, cake_dir, "make"))
    for name, url, dest, cmd in todo:
        try:
            tmp = dest + ".tmp"
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.rmtree(dest, ignore_errors=True)
            os.makedirs(tmp)
            tgz = os.path.join(tmp, "src.tar.gz")
            urllib.request.urlretrieve(url, tgz)
            with tarfile.open(tgz) as tf:
                try:
                    tf.extractall(tmp, filter="data")
                except TypeError:
                    tf.extractall(tmp)
            tops = [d for d in os.listdir(tmp) if os.path.isdir(os.path.join(tmp, d))]
            os.rename(os.path.join(tmp, tops[0]), dest)
            shutil.rmtree(tmp, ignore_errors=True)
            out[name + "_build"] = jc.sh(cmd, cwd=dest)
        except Exception as exc:      # report, never hide
            out[name + "_error"] = repr(exc)[-1500:]
    log["tarball_fallback"] = out
    return (cad if os.path.exists(cad) else None), (cake if os.path.exists(cake) else None)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--tools-dir", default="/data/tools")
    ap.add_argument("--work-dir", default="/tmp/tcert")
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--budget-minutes", type=float, default=360)
    ap.add_argument("--proof-cap-gb", type=float, default=40)
    ap.add_argument("--cake-heap-mb", type=int, default=3000)
    ap.add_argument("--only", default="")
    ap.add_argument("--no-tests", action="store_true")
    args = ap.parse_args(argv)

    t_start = time.time()
    deadline = t_start + 60.0 * args.budget_minutes
    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(os.path.join(args.out_dir, "instances"), exist_ok=True)
    os.makedirs(args.work_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-tcert.json")
    lock = threading.RLock()
    st = {"job": "tcert-v1", "args": vars(args),
          "code_sha256": dict((f, sha(os.path.join(HERE, f))) for f in CODE_FILES),
          "machine": {"cpus": os.cpu_count(), "python": platform.python_version(),
                      "platform": platform.platform()},
          "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "tools": {}, "records": {}}
    st["code_match"] = dict((f, st["code_sha256"].get(f) == h) for f, h in PINNED.items())
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    print("CODE_MATCH %s" % json.dumps(st["code_match"], sort_keys=True), flush=True)
    print("MACHINE %s" % json.dumps(st["machine"]), flush=True)

    def save():
        with lock:
            with open(path + ".tmp", "w") as fh:
                json.dump(st, fh, indent=1)
            os.replace(path + ".tmp", path)

    save()
    st["tests"] = {"ok": True, "skipped": True} if args.no_tests else run_tests()
    print("TESTS %s" % ("OK" if st["tests"]["ok"] else "FAILED"), flush=True)
    print(st["tests"].get("tail", st["tests"].get("error", ""))[-2500:], flush=True)
    save()

    # ---- upper bound: two explicit 12-gate circuits for T -----------------
    st["hand12_ok"] = bool(len(tc.HAND12["gates"]) == 12 and tc.check_netlist(tc.HAND12))
    print("HAND12 %s" % json.dumps({"ok": st["hand12_ok"], "gates": len(tc.HAND12["gates"])}),
          flush=True)
    try:
        import extcore as ec
        import tpair as tp
        up = ec.lift(tp.W_MEMBER)
        st["w_member"] = {"lifted_gates": len(up["gates"]),
                          "check_lift": bool(tp.check_lift(up, 4, 0, 2, 3)),
                          "lift_ok": bool(tp.lift_ok(up, 4, 0, 2))}
    except Exception as exc:          # report, never hide
        st["w_member"] = {"error": repr(exc)[-1500:]}
    print("WMEMBER %s" % json.dumps(st["w_member"]), flush=True)
    save()

    # ---- tools -------------------------------------------------------------
    import job_cert as jc
    jc.PROOF_CAP = int(args.proof_cap_gb * 1024 ** 3)
    jc.CAKE_HEAP_MB = args.cake_heap_mb
    tools_dir = args.tools_dir if jc.writable(args.tools_dir) else "/tmp/tools"
    st["tools_dir"] = tools_dir
    st["cadical_tag"], st["cake_commit"] = jc.CADICAL_TAG, jc.CAKE_COMMIT
    try:
        cad, cake = jc.build_tools(tools_dir, st["tools"])
    except Exception as exc:          # report, then try the tarballs
        st["tools"]["build_tools_error"] = repr(exc)[-1500:]
        cad, cake = None, None
    if not cad or not cake:
        cad, cake = tarball_tools(jc, tools_dir, st["tools"])
    tools_ok = False
    binary = True
    extra = []
    if cad and cake:
        extra = jc.probe_extra(cad, args.work_dir)
        st["solver_extra_flags"] = extra
        st["tool_controls"] = jc.controls(cad, cake, extra, args.work_dir)
        binary = st["tool_controls"].get("binary") is not False
        tools_ok = bool(st["tool_controls"].get("php_verified")) and \
            st["tool_controls"].get("empty_proof_rejected") is True
    print("TOOLS %s" % json.dumps({"cadical": bool(cad), "cake_lpr": bool(cake),
                                   "tools_ok": tools_ok, "binary_lrat": binary,
                                   "extra": extra}), flush=True)
    save()
    if not tools_ok:
        st["summary"] = {"verdict": "TOOLS_FAILED"}
        save()
        print("VERDICT verdict=TOOLS_FAILED", flush=True)
        sys.stdout.flush()
        os._exit(0)

    # ---- pins and cover ------------------------------------------------------
    by_label = dict((it[0], it) for it in tc.items())
    pins = {}
    for key, lb in (("TA", "A-TA"), ("TB", "A-TB-00"), ("K4", "A-K4")):
        spec, e, cl, flags = build_item(by_label[lb])
        got = (e.nv, len(cl))
        pins[key] = {"got": list(got), "want": list(tc.A_EXPECT[key]),
                     "ok": got == tc.A_EXPECT[key]}
    st["pins"] = pins
    pins_ok = all(p["ok"] for p in pins.values()) and all(st["code_match"].values())
    print("PIN %s" % json.dumps({"pins": pins, "code_match": st["code_match"], "ok": pins_ok},
                                sort_keys=True), flush=True)
    n_checked, enum_ok = tc.cubes_cover(tc.TB_SIGNALS)
    cover = {}
    st["cover"] = {"enumerated_assignments": n_checked, "enumeration_ok": enum_ok}
    for enc in tc.ENCODERS:
        units_ok = True
        amo_ok = False
        nflags = []
        for s in range(tc.TB_SIGNALS):
            spec, e, cl, flags = build_item(by_label[tc.tb_label(enc, s)])
            nflags.append(len(flags))
            units_ok = units_ok and cl[-(len(flags) - 1):] == tc.cube_units(flags, s)
            if s == 0:
                amo_ok = tc.amo_present(cl, flags)
        cover[enc] = bool(enum_ok and units_ok and amo_ok and
                          all(x == tc.TB_SIGNALS for x in nflags))
        st["cover"][enc] = {"units_ok": units_ok, "amo_ok": amo_ok, "flags": sorted(set(nflags)),
                            "ok": cover[enc]}
    print("COVER %s" % json.dumps(st["cover"], sort_keys=True), flush=True)
    save()

    # ---- solve and check -------------------------------------------------------
    wanted = set(x for x in args.only.split(",") if x)
    todo = [it for it in tc.items() if not wanted or it[0] in wanted]
    check_sem = threading.Semaphore(1)        # one cake_lpr at a time (memory)
    work = args.work_dir

    def solve(it):
        label, enc, params, cube, expect, kind, limit = it
        rec = {"label": label, "encoder": enc, "params": list(params), "cube": cube,
               "expect": expect, "kind": kind}
        lim = min(limit, deadline - time.time() - 600)
        if lim < 300:
            rec["status"] = "skipped_budget"
            return rec
        spec, e, cl, flags = build_item(it)
        cnf = os.path.join(work, label + ".cnf")
        text = jc.dimacs(e.nv, cl)
        with open(cnf, "w") as fh:
            fh.write(text)
        rec.update({"vars": e.nv, "clauses": len(cl), "limit": int(lim),
                    "cnf_sha256": hashlib.sha256(text.encode()).hexdigest()})
        if kind == "target" and label.endswith(KEEP_CNF):
            with gzip.open(os.path.join(args.out_dir, "instances", label + ".cnf.gz"), "wt") as fh:
                fh.write(text)
        del text
        proof = os.path.join(work, label + ".lrat")
        log = os.path.join(work, label + ".log")
        r = jc.run_solver(cad, extra, cnf, proof, lim, log, binary)
        rec.update(dict((a, b) for a, b in r.items() if a != "model"))
        if r["solver_status"] == "sat":
            ok, info = check_model(spec, e, r["model"])
            rec["witness"] = info
            rec["status"] = "sat_verified" if ok else "sat_BAD"
        elif r["solver_status"] == "unsat":
            rec["proof_sha256"] = jc.sha256_file(proof)
            with check_sem:
                left = deadline + 600 - time.time()
                cap = max(60, int(min(max(1800, 4 * int(r["solve_seconds"])), left)))
                c = jc.run_checker(cake, cnf, proof, cap)
            rec.update(c)
            rec["status"] = {"verified": "unsat_certified", "rejected": "unsat_check_rejected",
                             "timeout": "unsat_check_timeout"}.get(c.get("check"), "error")
        else:
            rec["status"] = r["solver_status"]
        for p in (proof, cnf, log):
            if os.path.exists(p):
                os.remove(p)
        return rec

    def solve_safe(it):
        try:
            return solve(it)
        except Exception as exc:      # report, never hide
            return {"label": it[0], "encoder": it[1], "kind": it[5], "expect": it[4],
                    "status": "error", "error": repr(exc)[-1500:]}

    pool = ThreadPoolExecutor(max_workers=max(1, args.workers))
    futs = [pool.submit(solve_safe, it) for it in todo]
    for f in as_completed(futs):
        rec = f.result()
        with lock:
            if rec.get("status") in ("sat_verified", "sat_BAD") and rec.get("witness"):
                base = os.path.join(args.out_dir, "circuit-%s" % rec["label"])
                with open(base + ".json", "w") as fh:
                    json.dump(rec, fh, indent=1)
                try:
                    import tpair as tp
                    with open(base + ".txt", "w") as fh:
                        fh.write(tp.netlist(rec["witness"]["lifted"]))
                except Exception as exc:      # the JSON above keeps the circuit
                    rec["netlist_error"] = repr(exc)
            short = dict((a, b) for a, b in rec.items() if a not in ("witness", "log_tail"))
            if rec.get("witness"):
                short["lifted_gates"] = rec["witness"].get("lifted_gates")
                short["sources"] = rec["witness"].get("sources")
            st["records"][rec["label"]] = short
            print("ITEM %s" % json.dumps(short, sort_keys=True), flush=True)
            save()

    # ---- verdict ---------------------------------------------------------------
    statuses = dict((lb, r.get("status")) for lb, r in st["records"].items())
    controls = [(it[0], it[4]) for it in tc.items() if it[5] == "control"]
    control_states = dict((lb, statuses.get(lb)) for lb, _e in controls)
    controls_ok = all(tc.control_ok(exp, statuses.get(lb)) for lb, exp in controls)
    v = tc.verdict(tools_ok, pins_ok, controls_ok, cover, statuses, st["tests"]["ok"])

    def total(enc, key):
        return round(sum(st["records"].get(lb, {}).get(key) or 0
                         for lb in tc.target_labels(enc)), 1)

    proof_sizes = [r.get("proof_bytes") or 0 for r in st["records"].values()]
    st["summary"] = {
        "verdict": v, "tools_ok": tools_ok, "pins_ok": pins_ok, "controls_ok": controls_ok,
        "control_states": control_states, "cover": cover, "tests_ok": st["tests"]["ok"],
        "hand12_ok": st["hand12_ok"], "w_member": st["w_member"],
        "certified_A": tc.count_certified(statuses, "A"),
        "certified_B": tc.count_certified(statuses, "B"),
        "solve_seconds_A": total("A", "solve_seconds"),
        "solve_seconds_B": total("B", "solve_seconds"),
        "check_seconds_A": total("A", "check_seconds"),
        "check_seconds_B": total("B", "check_seconds"),
        "max_proof_bytes": max(proof_sizes) if proof_sizes else 0,
        "not_certified_targets": sorted(
            lb for enc in tc.ENCODERS for lb in tc.target_labels(enc)
            if statuses.get(lb) != "unsat_certified"),
        "skipped_budget": sorted(lb for lb, s in statuses.items() if s == "skipped_budget"),
        "minutes": round((time.time() - t_start) / 60.0, 1)}
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    print("SUMMARY %s" % json.dumps(st["summary"], sort_keys=True), flush=True)
    print("VERDICT verdict=%s A=%d/15 B=%d/15 controls=%s cover_A=%s cover_B=%s pins=%s "
          "tests=%s hand12=%s" % (v, st["summary"]["certified_A"], st["summary"]["certified_B"],
                                  "OK" if controls_ok else "FAILED", cover.get("A"),
                                  cover.get("B"), "OK" if pins_ok else "FAILED",
                                  "OK" if st["tests"]["ok"] else "FAILED", st["hand12_ok"]),
          flush=True)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
