# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Certified exact circuit sizes for small bit-counting functions (job circuit-cert-v1).

See CERT-PLAN.md. For every instance "F(k, c) with at most s gates" (F(k, c) =
c + number of ones among k bits, in binary; F(k, 0) = SUM_k) the job:
1. writes the CNF twice, with stagecore.encode_relation (all_used=False) and
   with the independent enc2.encode, as DIMACS, and records its SHA-256;
2. solves each with CaDiCaL (pinned release, built from source) writing a
   binary LRAT proof;
3. UNSAT: checks the proof with cake_lpr, a proof checker verified in CakeML/HOL4
   (pinned commit); only the line "s VERIFIED UNSAT" counts;
   SAT: decodes the circuit and checks it on every row with brute.check_circuit;
4. deletes the proof (size and SHA-256 are kept).
Tiny instances are also decided by exhaustive search (brute.py), without any
solver. Controls: a pigeonhole formula must verify, and an empty proof must be
rejected.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import brute  # noqa: E402

CADICAL_URL = "https://github.com/arminbiere/cadical.git"
CADICAL_TAG = "rel-2.1.3"
CAKE_URL = "https://github.com/tanyongkiam/cake_lpr.git"
CAKE_COMMIT = "033aad53d1733bd4b8ca41cf6f1b5fb5d84f8de2"

SMALL = 1200      # seconds per solver call, small instances
LONG = 4500       # seconds per solver call, the two 5-input 10-gate instances

# (kind, s, expect, encoders, limit). expect: "unsat"/"sat" = known value,
# "open" = not published as far as we found (see CERT-PLAN.md).
ITEMS = [
    ("sum2", 1, "unsat", ("stagecore", "enc2"), SMALL),
    ("sum2", 2, "sat", ("stagecore", "enc2"), SMALL),
    ("sum3", 4, "unsat", ("stagecore", "enc2"), SMALL),
    ("sum3", 5, "sat", ("stagecore", "enc2"), SMALL),
    ("f32", 4, "unsat", ("stagecore", "enc2"), SMALL),
    ("f32", 5, "sat", ("stagecore", "enc2"), SMALL),
    ("sum4", 8, "unsat", ("stagecore", "enc2"), SMALL),
    ("f41", 8, "open", ("stagecore", "enc2"), SMALL),
    ("f42", 8, "open", ("stagecore", "enc2"), SMALL),
    ("sum4", 9, "sat", ("stagecore", "enc2"), SMALL),
    ("f41", 9, "sat", ("stagecore", "enc2"), SMALL),
    ("sum5", 11, "sat", ("stagecore", "enc2"), SMALL),
    ("sum5", 10, "unsat", ("stagecore",), LONG),
    ("f51", 10, "open", ("stagecore",), LONG),
]
KNOWN_SMALL = [("sum2", 1), ("sum2", 2), ("sum3", 4), ("sum3", 5), ("f32", 4), ("f32", 5),
               ("sum4", 8), ("sum4", 9), ("f41", 9)]
BRUTE = [("sum2", 1), ("sum2", 2), ("sum3", 4), ("sum3", 5), ("f32", 4), ("f32", 5)]
EXPORT = [("f51", 11)]          # CNF written and hashed, not solved here

PROOF_CAP = 3 * 1024 ** 3       # bytes of binary LRAT before the solver is stopped
CAKE_HEAP_MB = 1100
CAKE_STACK_MB = 200


# ------------------------------------------------------------------ helpers
def parse_kind(kind):
    if kind.startswith("sum"):
        return int(kind[3:]), 0
    if kind.startswith("f") and len(kind) == 3:
        return int(kind[1]), int(kind[2])
    raise ValueError(kind)


def relation(kind):
    k, c = parse_kind(kind)
    m = max(1, (k + c).bit_length())
    return brute.offset_relation(k, c, m)


def dimacs(nvars, clauses, comments=()):
    head = ["c " + c for c in comments] + ["p cnf %d %d" % (nvars, len(clauses))]
    body = [" ".join(str(l) for l in c) + " 0" for c in clauses]
    return "\n".join(head + body) + "\n"


def parse_solver_output(text):
    status = None
    model = []
    for line in text.splitlines():
        if line.startswith("s "):
            word = line[2:].strip()
            status = {"SATISFIABLE": "sat", "UNSATISFIABLE": "unsat"}.get(word, "unknown")
        elif line.startswith("v "):
            for tok in line[2:].split():
                x = int(tok)
                if x != 0:
                    model.append(x)
    return status, model


def php_clauses(pigeons, holes):
    """Pigeonhole formula (UNSAT when pigeons > holes); var(i, h) = i*holes+h+1."""
    var = lambda i, h: i * holes + h + 1
    cl = [[var(i, h) for h in range(holes)] for i in range(pigeons)]
    for h in range(holes):
        for i in range(pigeons):
            for i2 in range(i + 1, pigeons):
                cl.append([-var(i, h), -var(i2, h)])
    return pigeons * holes, cl


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def summarize(records, brute_recs, controls):
    """Grades the frozen checks in CERT-PLAN.md from the run records."""
    by = {}
    for r in records:
        by.setdefault((r["kind"], r["s"]), []).append(r)
    out = {}
    out["controls_ok"] = bool(controls.get("php_verified")) and controls.get("empty_proof_rejected") is True
    conflicts = []
    for key, rs in sorted(by.items()):
        st = set(r["status"] for r in rs)
        if "sat_verified" in st and any(x.startswith("unsat") for x in st):
            conflicts.append("%s@%d" % key)
        if "sat_BAD" in st:
            conflicts.append("%s@%d bad circuit" % key)
    out["encoder_conflicts"] = conflicts
    known_ok = True
    for kind, s in KNOWN_SMALL:
        rs = by.get((kind, s), [])
        expect = [it[2] for it in ITEMS if (it[0], it[1]) == (kind, s)][0]
        want = "unsat_certified" if expect == "unsat" else "sat_verified"
        if len(rs) != 2 or any(r["status"] != want for r in rs):
            known_ok = False
    out["known_small_values_certified"] = known_ok
    bad_brute = [b for b in brute_recs if not b.get("agrees")]
    out["brute_agrees"] = bool(brute_recs) and not bad_brute

    def certified_unsat(kind, s):
        rs = by.get((kind, s), [])
        return len(rs) == 2 and all(r["status"] == "unsat_certified" for r in rs)

    def sat_found(kind, s):
        return any(r["status"] == "sat_verified" for r in by.get((kind, s), []))

    side = {}
    for kind in ("f41", "f42"):
        if sat_found(kind, 8):
            out["size_" + kind] = "AT_MOST_8"
            side[kind] = "le8"
        elif certified_unsat(kind, 8):
            out["size_" + kind] = ("EQUALS_9_CERTIFIED" if sat_found(kind, 9)
                                   else "AT_LEAST_9_CERTIFIED")
            side[kind] = "ge9"
        else:
            out["size_" + kind] = "UNDECIDED"
    out["duality_agrees"] = (len(side) < 2) or side["f41"] == side["f42"]
    for kind, s in (("sum5", 10), ("f51", 10)):
        rs = by.get((kind, s), [])
        out["%s_%d" % (kind, s)] = rs[0]["status"] if rs else "not_run"
    # K1: F(4,1) >= 9 implies F(5,1) >= 11 (Lemma 0'), so f51@10 must not be SAT.
    out["k1_consistent"] = not (out["size_f41"].endswith("CERTIFIED") and sat_found("f51", 10))
    return out


# -------------------------------------------------------------------- tools
def sh(cmd, cwd=None, timeout=2400):
    try:
        p = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True,
                           text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr)[-3000:]
    except Exception as exc:          # report, never hide
        return -1, repr(exc)


def writable(path):
    try:
        os.makedirs(path, exist_ok=True)
        probe = os.path.join(path, ".probe")
        with open(probe, "w") as fh:
            fh.write("x")
        os.remove(probe)
        return True
    except OSError:
        return False


def build_tools(tools_dir, log):
    cad_dir = os.path.join(tools_dir, "cadical-" + CADICAL_TAG)
    cad = os.path.join(cad_dir, "build", "cadical")
    if not os.path.exists(cad):
        shutil.rmtree(cad_dir, ignore_errors=True)
        log["cadical_clone"] = sh(["git", "clone", "--depth", "1", "--branch", CADICAL_TAG,
                                   CADICAL_URL, cad_dir])
        log["cadical_build"] = sh("./configure && make -j1", cwd=cad_dir)
    log["cadical_version"] = sh([cad, "--version"]) if os.path.exists(cad) else "missing"
    cake_dir = os.path.join(tools_dir, "cake_lpr-" + CAKE_COMMIT[:7])
    cake = os.path.join(cake_dir, "cake_lpr")
    if not os.path.exists(cake):
        shutil.rmtree(cake_dir, ignore_errors=True)
        log["cake_clone"] = sh(["git", "clone", CAKE_URL, cake_dir])
        log["cake_checkout"] = sh(["git", "checkout", CAKE_COMMIT], cwd=cake_dir)
        log["cake_sha256_check"] = sh("sha256sum -c cake_lpr.sha256", cwd=cake_dir)
        log["cake_build"] = sh("make", cwd=cake_dir)
    log["cake_head"] = sh(["git", "rev-parse", "HEAD"], cwd=cake_dir)
    return (cad if os.path.exists(cad) else None), (cake if os.path.exists(cake) else None)


def run_solver(cad, extra, cnf, proof, limit, log_path, binary=True):
    if os.path.exists(proof):
        os.remove(proof)
    t0 = time.time()
    reason = None
    flags = ["--lrat=true", "--binary=%s" % ("true" if binary else "false")]
    with open(log_path, "w") as fh:
        p = subprocess.Popen([cad] + flags + extra + [cnf, proof],
                             stdout=fh, stderr=subprocess.STDOUT)
        while p.poll() is None:
            time.sleep(0.5)
            if time.time() - t0 > limit:
                reason = "timeout"
            elif os.path.exists(proof) and os.path.getsize(proof) > PROOF_CAP:
                reason = "proof_too_big"
            if reason:
                p.kill()
                p.wait()
                break
    with open(log_path) as fh:
        text = fh.read()
    status, model = parse_solver_output(text)
    return {"solver_status": reason or status or "error", "returncode": p.returncode,
            "solve_seconds": round(time.time() - t0, 1),
            "proof_bytes": os.path.getsize(proof) if os.path.exists(proof) else 0,
            "model": model if (status == "sat" and not reason) else None,
            "log_tail": "" if status in ("sat", "unsat") and not reason else text[-1500:]}


def run_checker(cake, cnf, proof, limit):
    t0 = time.time()
    try:
        p = subprocess.run([cake, "--CML_HEAP_SIZE=%d" % CAKE_HEAP_MB,
                            "--CML_STACK_SIZE=%d" % CAKE_STACK_MB, cnf, proof],
                           capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return {"check": "timeout", "check_seconds": round(time.time() - t0, 1)}
    ok = any(l.strip() == "s VERIFIED UNSAT" for l in p.stdout.splitlines())
    return {"check": "verified" if ok else "rejected", "check_returncode": p.returncode,
            "check_seconds": round(time.time() - t0, 1),
            "check_stdout_tail": p.stdout[-300:], "check_stderr_tail": p.stderr[-600:]}


def controls(cad, cake, extra, work):
    res = {}
    nv, cl = php_clauses(3, 2)
    cnf = os.path.join(work, "php32.cnf")
    with open(cnf, "w") as fh:
        fh.write(dimacs(nv, cl))
    proof = os.path.join(work, "php32.lrat")
    res["binary"] = None
    for binary in (True, False):     # binary LRAT first, plain-text LRAT as fallback
        r = run_solver(cad, extra, cnf, proof, 120, os.path.join(work, "php32.log"), binary)
        c = (run_checker(cake, cnf, proof, 300) if r["solver_status"] == "unsat"
             else {"check": "not_run"})
        res["php_%s" % ("binary" if binary else "ascii")] = {"solver": r["solver_status"],
                                                              "check": c}
        if c.get("check") == "verified":
            res["binary"] = binary
            break
    res["php_verified"] = res["binary"] is not None
    empty = os.path.join(work, "empty.lrat")
    open(empty, "wb").close()
    e = run_checker(cake, cnf, empty, 300)
    res["empty_proof_check"] = e
    res["empty_proof_rejected"] = e.get("check") == "rejected"
    return res


def probe_extra(cad, work):
    """Turn factoring off when this CaDiCaL has it (keeps the LRAT plain)."""
    nv, cl = php_clauses(3, 2)
    cnf = os.path.join(work, "probe.cnf")
    with open(cnf, "w") as fh:
        fh.write(dimacs(nv, cl))
    rc, _out = sh([cad, "--factor=false", "-q", cnf], timeout=60)
    return ["--factor=false"] if rc == 20 else []


# ---------------------------------------------------------------- instances
def build_cnf(kind, s, enc_name):
    n, m, rows = relation(kind)
    if enc_name == "stagecore":
        import stagecore as sc
        e = sc.encode_relation(n, m, rows, s, all_used=False)
        return n, m, rows, e.nvars, e.clauses, (lambda model: sc.decode(e, model))
    import enc2
    F = enc2.encode(n, m, rows, s)
    return n, m, rows, F.nvars, F.clauses, (lambda model: enc2.decode(F, model))


def run_item(kind, s, expect, enc_name, limit, cad, cake, extra, work, cnf_out, binary=True):
    n, m, rows, nvars, clauses, dec = build_cnf(kind, s, enc_name)
    tag = "%s_%d_%s" % (kind, s, enc_name)
    cnf = os.path.join(work, tag + ".cnf")
    with open(cnf, "w") as fh:     # no comment lines: the files go to both tools as they are
        fh.write(dimacs(nvars, clauses))
    rec = {"kind": kind, "s": s, "expect": expect, "encoder": enc_name, "vars": nvars,
           "clauses": len(clauses), "cnf_sha256": sha256_file(cnf), "limit": limit}
    if os.path.getsize(cnf) < 1500000:
        shutil.copy(cnf, os.path.join(cnf_out, tag + ".cnf"))
    proof = os.path.join(work, tag + ".lrat")
    r = run_solver(cad, extra, cnf, proof, limit, os.path.join(work, tag + ".log"), binary)
    rec.update({k: v for k, v in r.items() if k != "model"})
    rec["binary_proof"] = binary
    if r["solver_status"] == "sat":
        circ = dec(r["model"])
        ok = brute.check_circuit(n, m, rows, circ)
        rec["circuit"] = circ
        rec["status"] = "sat_verified" if ok else "sat_BAD"
    elif r["solver_status"] == "unsat":
        rec["proof_sha256"] = sha256_file(proof)
        c = run_checker(cake, cnf, proof, max(600, 3 * int(r["solve_seconds"])))
        rec.update(c)
        rec["status"] = {"verified": "unsat_certified", "rejected": "unsat_check_rejected",
                         "timeout": "unsat_check_timeout"}[c["check"]]
    else:
        rec["status"] = r["solver_status"]
    for p in (proof, cnf):
        if os.path.exists(p):
            os.remove(p)
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--tools-dir", default="/data/tools")
    ap.add_argument("--work-dir", default="/tmp/cert")
    ap.add_argument("--budget-minutes", type=float, default=380)
    args = ap.parse_args(argv)
    t_start = time.time()
    deadline = t_start + 60 * args.budget_minutes
    os.makedirs(args.out_dir, exist_ok=True)
    cnf_out = os.path.join(args.out_dir, "cnf")
    os.makedirs(cnf_out, exist_ok=True)
    os.makedirs(args.work_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "results-cert.json")
    res = {"cadical_tag": CADICAL_TAG, "cake_commit": CAKE_COMMIT, "tools": {},
           "records": [], "brute": [], "exports": []}

    def save():
        with open(path, "w") as fh:
            json.dump(res, fh, indent=1)

    tools_dir = args.tools_dir if writable(args.tools_dir) else "/tmp/tools"
    res["tools_dir"] = tools_dir
    cad, cake = build_tools(tools_dir, res["tools"])
    save()
    if not cad or not cake:
        res["verdict"] = "TOOLS_FAILED"
        save()
        print("VERDICT TOOLS_FAILED")
        return 0
    extra = probe_extra(cad, args.work_dir)
    res["solver_extra_flags"] = extra
    res["controls"] = controls(cad, cake, extra, args.work_dir)
    binary = res["controls"]["binary"] is not False   # None (controls failed): keep binary
    save()

    for kind, s in BRUTE:            # solver-free check of the tiny cases
        n, m, rows = relation(kind)
        t0 = time.time()
        b = brute.search(n, m, rows, s)
        expect = dict(((k, ss), e) for k, ss, e, _x, _l in ITEMS)[(kind, s)]
        b.update({"kind": kind, "s": s, "seconds": round(time.time() - t0, 1)})
        b["agrees"] = b["complete"] and (b["found"] == (expect == "sat"))
        if b["found"]:
            b["circuit_ok"] = brute.check_circuit(n, m, rows, b["circuit"])
            b["agrees"] = b["agrees"] and b["circuit_ok"]
        res["brute"].append(b)
        print(json.dumps({k: v for k, v in b.items() if k != "circuit"}), flush=True)
        save()

    for kind, s, expect, encs, limit in ITEMS:
        for enc_name in encs:
            if time.time() + limit + 600 > deadline:
                rec = {"kind": kind, "s": s, "expect": expect, "encoder": enc_name,
                       "status": "skipped_budget"}
            else:
                try:
                    rec = run_item(kind, s, expect, enc_name, limit, cad, cake, extra,
                                   args.work_dir, cnf_out, binary)
                except Exception as exc:      # report, never hide
                    rec = {"kind": kind, "s": s, "expect": expect, "encoder": enc_name,
                           "status": "error", "error": repr(exc)[-1500:]}
            res["records"].append(rec)
            print(json.dumps({k: v for k, v in rec.items() if k != "circuit"}), flush=True)
            save()

    for kind, s in EXPORT:
        n, m, rows, nvars, clauses, _dec = build_cnf(kind, s, "stagecore")
        tag = "%s_%d_stagecore" % (kind, s)
        p = os.path.join(cnf_out, tag + ".cnf")
        with open(p, "w") as fh:
            fh.write(dimacs(nvars, clauses, [
                "%s: is there a B2 circuit with at most %d gates? encoder stagecore" % (kind, s),
                "UNSAT here proves size(SUM_6) >= 14 (THEORY-SUM6-ADDENDUM.md). Open as of 2026-12-02.",
                "github.com/munimtechnologies/sum-circuit-search (Apache-2.0), MV2, Munim, Inc."]))
        res["exports"].append({"kind": kind, "s": s, "vars": nvars, "clauses": len(clauses),
                               "bytes": os.path.getsize(p), "cnf_sha256": sha256_file(p)})
        save()

    res["summary"] = summarize(res["records"], res["brute"], res.get("controls", {}))
    res["minutes"] = round((time.time() - t_start) / 60, 1)
    save()
    print("SUMMARY " + json.dumps(res["summary"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
