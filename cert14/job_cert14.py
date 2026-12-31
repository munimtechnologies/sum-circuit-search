# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Job cert14-v1: one sealed public run of the two machine steps behind
size(SUM_6) >= 14, with each formula's CNF hash, proof hash and cake_lpr
output in one results file (out/results-cert14.json).

Plan and frozen predictions: PLAN-CERT14-2026-12-31.md. Steps:
  tests    unittest test_cert14 test_enc_ext2 (recorded; they do not stop the job)
  tools    CaDiCaL rel-2.1.3 and cake_lpr (pinned commit) through the released
           job_cert.build_tools, GitHub tarballs of the same versions if that
           fails; controls: a pigeonhole proof must be verified and an empty
           proof rejected (job_cert.controls)
  build    M2, M1, M1b rebuilt from the public encoders (cert14.build), written
           as DIMACS, hashed and compared with the original runs' SHA-256
  solve    CaDiCaL writes an LRAT proof (binary if the controls accepted it);
           the proof's size and SHA-256 are recorded
  check    cake_lpr on (CNF, proof); only the line "s VERIFIED UNSAT" counts;
           its stdout/stderr and exit code are recorded
  binding  M2's proof is also checked against M2 with its last clause removed;
           cake_lpr is expected to reject it
A timeout is never UNSAT. Proofs and big CNFs are deleted after checking; the
M2 and M1b CNFs and the gzipped M1 CNF are kept in out/instances.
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
import cert14 as c4  # noqa: E402

OWN_FILES = ("cert14.py", "job_cert14.py", "test_cert14.py", "fetch_cert14.py", "retry.py",
             "PLAN-CERT14-2026-12-31.md")
FETCHED = ("brute.py", "enc2.py", "stagecore.py", "job_cert.py", "enc_ext2.py",
           "test_enc_ext2.py", "job_f51cert.py", "extcore.py")


def sha(path):
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def run_tests():
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_cert14", "test_enc_ext2"],
                           cwd=HERE, capture_output=True, text=True, timeout=1800)
        return {"ok": p.returncode == 0, "returncode": p.returncode,
                "tail": (p.stdout + p.stderr)[-6000:]}
    except Exception as exc:          # report, never hide
        return {"ok": False, "error": repr(exc)}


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


def run_checker(cake, cnf, proof, limit, heap_mb, stack_mb):
    """cake_lpr on (cnf, proof). Same call as job_cert.run_checker, with longer
    output tails kept."""
    cmd = [cake, "--CML_HEAP_SIZE=%d" % heap_mb, "--CML_STACK_SIZE=%d" % stack_mb, cnf, proof]
    shown = ["cake_lpr", cmd[1], cmd[2], os.path.basename(cnf), os.path.basename(proof)]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return {"check": "timeout", "check_seconds": round(time.time() - t0, 1),
                "check_command": " ".join(shown)}
    ok = any(l.strip() == "s VERIFIED UNSAT" for l in p.stdout.splitlines())
    return {"check": "verified" if ok else "rejected", "check_returncode": p.returncode,
            "check_seconds": round(time.time() - t0, 1), "check_command": " ".join(shown),
            "check_stdout": p.stdout[-3000:], "check_stderr": p.stderr[-3000:]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--tools-dir", default="/data/tools")
    ap.add_argument("--work-dir", default="/tmp/cert14")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--budget-minutes", type=float, default=215)
    ap.add_argument("--proof-cap-gb", type=float, default=8)
    ap.add_argument("--cake-heap-mb", type=int, default=3500)
    ap.add_argument("--cake-stack-mb", type=int, default=200)
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)

    t_start = time.time()
    deadline = t_start + 60.0 * args.budget_minutes
    inst_dir = os.path.join(args.out_dir, "instances")
    os.makedirs(inst_dir, exist_ok=True)
    os.makedirs(args.work_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-cert14.json")
    lock = threading.RLock()
    fetched = {}
    try:
        with open(os.path.join(HERE, "fetched.json")) as fh:
            fetched = json.load(fh)
    except Exception as exc:          # report, never hide
        fetched = {"error": repr(exc)}
    st = {"job": "cert14-v1",
          "what": "One sealed public run of the two machine steps (M1, M2) of the proof that "
                  "size(SUM_6) >= 14 (PROOF-SUM6-GE14-2026-12-31.md, Section 4). Made with AI agents "
                  "working in MV2's name (MV2, Munim, Inc.).",
          "args": vars(args), "started": now(),
          "code_sha256": dict((f, sha(os.path.join(HERE, f))) for f in OWN_FILES + FETCHED),
          "fetched": fetched,
          "machine": {"cpus": os.cpu_count(), "python": platform.python_version(),
                      "platform": platform.platform()},
          "tools": {}, "records": {}}
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    print("PLAN sha256=%s" % st["code_sha256"].get("PLAN-CERT14-2026-12-31.md"), flush=True)

    def save():
        with lock:
            with open(path + ".tmp", "w") as fh:
                json.dump(st, fh, indent=1, sort_keys=True)
            os.replace(path + ".tmp", path)

    save()
    st["tests"] = run_tests()
    print("TESTS %s" % ("OK" if st["tests"]["ok"] else "FAILED"), flush=True)
    print(st["tests"].get("tail", st["tests"].get("error", ""))[-3000:], flush=True)
    save()

    # ---- tools ---------------------------------------------------------------
    import job_cert as jc
    jc.PROOF_CAP = int(args.proof_cap_gb * 1024 ** 3)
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
        st["cadical_binary_sha256"] = sha(cad)
        st["cake_lpr_binary_sha256"] = sha(cake)
        extra = jc.probe_extra(cad, args.work_dir)
        st["solver_extra_flags"] = extra
        st["tool_controls"] = jc.controls(cad, cake, extra, args.work_dir)
        binary = st["tool_controls"].get("binary") is not False
        tools_ok = bool(st["tool_controls"].get("php_verified")) and \
            st["tool_controls"].get("empty_proof_rejected") is True
    st["tools_ok"], st["binary_lrat"] = tools_ok, binary
    print("TOOLS %s" % json.dumps({"cadical": bool(cad), "cake_lpr": bool(cake), "tools_ok": tools_ok,
                                   "binary_lrat": binary, "extra": extra,
                                   "cadical_sha256": st.get("cadical_binary_sha256"),
                                   "cake_sha256": st.get("cake_lpr_binary_sha256")}), flush=True)
    save()
    if not tools_ok:
        st["summary"] = {"verdict": "TOOLS_FAILED"}
        st["finished"] = now()
        save()
        print("VERDICT verdict=TOOLS_FAILED", flush=True)
        sys.stdout.flush()
        os._exit(0)

    # ---- build and pin -------------------------------------------------------
    wanted = [x for x in args.only.split(",") if x]
    labels = [lb for lb in c4.ITEMS if not wanted or lb in wanted]
    built = {}
    for lb in labels:
        rec = {"label": lb, "statement": c4.STATEMENTS[lb],
               "sources": dict((f, st["code_sha256"].get(f)) for f in c4.SOURCES[lb]),
               "original_run": c4.PINS[lb]["old_run"]}
        try:
            nv, cl, params = c4.build(lb)
            text = c4.dimacs(nv, cl)
            cnf = os.path.join(args.work_dir, lb + ".cnf")
            with open(cnf, "w") as fh:
                fh.write(text)
            h = hashlib.sha256(text.encode()).hexdigest()
            rec.update({"params": params, "vars": nv, "clauses": len(cl), "cnf_bytes": len(text),
                        "cnf_sha256": h, "pinned_cnf_sha256": c4.PINS[lb]["cnf_sha256"],
                        "pin": c4.pin_check(lb, nv, len(cl), h)})
            if lb == "M1":
                kept = os.path.join(inst_dir, lb + ".cnf.gz")
                with gzip.open(kept, "wt") as fh:
                    fh.write(text)
            else:
                kept = os.path.join(inst_dir, lb + ".cnf")
                with open(kept, "w") as fh:
                    fh.write(text)
            rec["kept_cnf"] = "instances/" + os.path.basename(kept)
            built[lb] = (nv, cl, cnf)
            del text
        except Exception as exc:      # report, never hide
            rec["status"] = "build_error"
            rec["error"] = repr(exc)[-1500:]
        st["records"][lb] = rec
        print("PIN %s" % json.dumps({"label": lb, "vars": rec.get("vars"),
                                     "clauses": rec.get("clauses"),
                                     "cnf_sha256": rec.get("cnf_sha256"),
                                     "pin": rec.get("pin")}, sort_keys=True), flush=True)
        save()

    # ---- solve, check, bind --------------------------------------------------
    check_sem = threading.Semaphore(1)        # one cake_lpr at a time (memory)
    work = args.work_dir

    def check_cap(solve_seconds):
        left = deadline + 900 - time.time()
        return int(max(300, min(max(1800, 4 * int(solve_seconds)), left)))

    def solve(lb):
        nv, cl, cnf = built[lb]
        rec = {}
        lim = int(min(c4.LIMITS[lb], deadline - time.time() - 900))
        if lim < 120:
            return {"status": "skipped_budget"}
        proof = os.path.join(work, lb + ".lrat")
        log = os.path.join(work, lb + ".log")
        rec.update({"limit": lim, "solver": "CaDiCaL " + jc.CADICAL_TAG,
                    "solver_flags": ["--lrat=true", "--binary=%s" % ("true" if binary else "false")]
                    + list(extra), "started": now()})
        r = jc.run_solver(cad, extra, cnf, proof, lim, log, binary)
        rec.update(dict((a, b) for a, b in r.items() if a != "model"))
        try:
            with open(log) as fh:
                txt = fh.read()
            rec["solver_log_head"] = txt[:600]
            rec["solver_log_tail"] = txt[-900:]
        except OSError:
            pass
        if r["solver_status"] == "sat":
            rec["status"] = "sat_unexpected"
            rec["model_size"] = len(r.get("model") or [])
        elif r["solver_status"] == "unsat":
            rec["proof_sha256"] = sha(proof)
            rec["old_proof_sha256"] = c4.PINS[lb]["old_proof_sha256"]
            rec["proof_same_as_original_run"] = rec["proof_sha256"] == c4.PINS[lb]["old_proof_sha256"]
            with check_sem:
                c = run_checker(cake, cnf, proof, check_cap(r["solve_seconds"]),
                                args.cake_heap_mb, args.cake_stack_mb)
                rec.update(c)
                rec["status"] = {"verified": "unsat_certified", "rejected": "unsat_check_rejected",
                                 "timeout": "unsat_check_timeout"}.get(c.get("check"), "error")
                if lb == "M2":
                    bcnf = os.path.join(work, "M2-minus-last-clause.cnf")
                    btext = c4.binding_cnf(nv, cl)
                    with open(bcnf, "w") as fh:
                        fh.write(btext)
                    b = run_checker(cake, bcnf, proof, 1800, args.cake_heap_mb, args.cake_stack_mb)
                    b["cnf_sha256"] = hashlib.sha256(btext.encode()).hexdigest()
                    b["clauses"] = len(cl) - 1
                    b["expected"] = "rejected"
                    b["as_expected"] = b.get("check") == "rejected"
                    rec["binding_control"] = b
                    os.remove(bcnf)
        else:
            rec["status"] = r["solver_status"]
        rec["finished"] = now()
        for p in (proof, cnf, log):
            if os.path.exists(p):
                os.remove(p)
        return rec

    def solve_safe(lb):
        try:
            return lb, solve(lb)
        except Exception as exc:      # report, never hide
            return lb, {"status": "error", "error": repr(exc)[-1500:]}

    pool = ThreadPoolExecutor(max_workers=max(1, args.workers))
    futs = [pool.submit(solve_safe, lb) for lb in labels if lb in built]
    for f in as_completed(futs):
        lb, r = f.result()
        with lock:
            st["records"][lb].update(r)
            short = dict((a, b) for a, b in st["records"][lb].items()
                         if a not in ("solver_log_head", "solver_log_tail", "params", "statement"))
            print("ITEM %s" % json.dumps(short, sort_keys=True), flush=True)
            save()

    # ---- verdict ---------------------------------------------------------------
    recs = st["records"]
    v = c4.verdict(tools_ok, recs)
    bind = (recs.get("M2") or {}).get("binding_control") or {}
    st["summary"] = {
        "verdict": v, "tools_ok": tools_ok, "tests_ok": st["tests"].get("ok"),
        "status": dict((lb, r.get("status")) for lb, r in recs.items()),
        "pin_ok": dict((lb, (r.get("pin") or {}).get("ok")) for lb, r in recs.items()),
        "cnf_sha256": dict((lb, r.get("cnf_sha256")) for lb, r in recs.items()),
        "proof_sha256": dict((lb, r.get("proof_sha256")) for lb, r in recs.items()),
        "proof_bytes": dict((lb, r.get("proof_bytes")) for lb, r in recs.items()),
        "cake_lpr_stdout": dict((lb, (r.get("check_stdout") or "").strip()[-200:])
                                for lb, r in recs.items()),
        "proof_same_as_original_run": dict((lb, r.get("proof_same_as_original_run"))
                                           for lb, r in recs.items()),
        "binding_control_rejected": bind.get("as_expected"),
        "solve_seconds": dict((lb, r.get("solve_seconds")) for lb, r in recs.items()),
        "check_seconds": dict((lb, r.get("check_seconds")) for lb, r in recs.items()),
        "minutes": round((time.time() - t_start) / 60.0, 1)}
    st["finished"] = now()
    save()
    print("SUMMARY %s" % json.dumps(st["summary"], sort_keys=True), flush=True)
    print("VERDICT verdict=%s M1=%s M2=%s M1b=%s pins=%s binding_rejected=%s tests=%s" % (
        v, st["summary"]["status"].get("M1"), st["summary"]["status"].get("M2"),
        st["summary"]["status"].get("M1b"),
        all(bool(x) for x in st["summary"]["pin_ok"].values()),
        bind.get("as_expected"), st["tests"].get("ok")), flush=True)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
