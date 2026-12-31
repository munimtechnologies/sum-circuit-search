# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""The formulas, hash pins and frozen verdict of job cert14-v1.

cert14-v1 re-runs, in one sealed public container, the two machine steps of
the proof that size(SUM_6) >= 14 (PROOF-SUM6-GE14-2026-12-31.md, Section 4):

  M1   enc2.encode(4, 3, offset_relation(4, 2, 3), 8): no circuit of at most 8
       gates computes F(4,2) = 2 + (count of 4 bits), so G(4,2) >= 9.
  M2   enc_ext2.Ext2(4, 9, 3, 1, 2), default options: the Lemma 6 / Section 6
       formula is unsatisfiable, so G(5,1) >= 12 and size(SUM_6) >= 14.
  M1b  stagecore.encode_relation(4, 3, rows, 8, all_used=False): the same
       statement as M1 under a second encoder (reported, not needed).

Each formula is rebuilt from the public encoder, written as DIMACS with no
comment lines (exactly as the original runs wrote it), hashed, and compared
with the SHA-256 the original certified run recorded (PINS). Standard library
only; the encoders are imported lazily.
"""

ITEMS = ("M2", "M1", "M1b")
REQUIRED = ("M1", "M2")

# Pins read twice from the public results files of the original runs:
#   M1, M1b: results/circuit-cert-v1/results-cert.json (records f42 s=8)
#   M2:      results/f51-cert-v1-2026-12-07.json (record m2_whole)
PINS = {
    "M1": {"vars": 1334, "clauses": 141404,
           "cnf_sha256": "46fc8570c43ee82c10b344ca7d2a8f1bc821886e0ecdcea8c166bc29a50d84da",
           "old_proof_sha256": "ba2df0c8579a94793d5288e3a1f8068d3b9077cd19b5f829f43f2b55aaee6723",
           "old_proof_bytes": 2238183796, "old_solve_seconds": 409.2,
           "old_run": "circuit-cert-v1 (2026-12-03)"},
    "M1b": {"vars": 618, "clauses": 6825,
            "cnf_sha256": "e486f580716ca9cc2b35392332149b567ac3a275ee16485755c2ac825ba66aa6",
            "old_proof_sha256": "f8c8e52b4e5840846dce689c8bfae632866f785a1e4d2690ab3381f71b3b0a5a",
            "old_proof_bytes": 225138676, "old_solve_seconds": 78.5,
            "old_run": "circuit-cert-v1 (2026-12-03)"},
    "M2": {"vars": 1111, "clauses": 23379,
           "cnf_sha256": "4cb1be9072bbf30798c34218612c4a7ffcd3fbec1b95ffbca9df61960e69466d",
           "old_proof_sha256": "98c5a73441133a1c52b234d66712c18a01a49863a5aac351f3b0f9465d55f1bb",
           "old_proof_bytes": 190297012, "old_solve_seconds": 2496.7,
           "old_run": "f51-cert-v1 (2026-12-07)"},
}

STATEMENTS = {
    "M1": "no circuit of at most 8 two-input gates computes F(4,2), so G(4,2) >= 9 "
          "(encoder enc2, no symmetry breaking)",
    "M1b": "same statement as M1 under the second encoder stagecore (all_used=False); "
           "not used by the proof",
    "M2": "Ext2(n=4, k=9, m=3, c1=1, c2=2) with default options is unsatisfiable, so "
          "G(5,1) >= 12 and size(SUM_6) >= 14 (with Lemma 6 and Corollary 5)",
}
SOURCES = {"M1": ("brute.py", "enc2.py"), "M1b": ("brute.py", "stagecore.py"),
           "M2": ("enc_ext2.py",)}
LIMITS = {"M1": 3000, "M1b": 1200, "M2": 7200}


def dimacs(nvars, clauses):
    """DIMACS text exactly as job_cert.dimacs(nvars, clauses) writes it with no
    comments (the original runs hashed this text)."""
    head = ["p cnf %d %d" % (nvars, len(clauses))]
    body = [" ".join(str(l) for l in c) + " 0" for c in clauses]
    return "\n".join(head + body) + "\n"


def build(label):
    """(nvars, clauses, params) of a formula, from the public encoders."""
    if label in ("M1", "M1b"):
        import brute
        n, m, rows = brute.offset_relation(4, 2, 3)
        if label == "M1":
            import enc2
            F = enc2.encode(n, m, rows, 8)
            return F.nvars, [list(c) for c in F.clauses], {
                "call": "enc2.encode(n, m, rows, 8)", "relation": "brute.offset_relation(4, 2, 3)",
                "n": n, "m": m, "rows": len(rows)}
        import stagecore as sc
        e = sc.encode_relation(n, m, rows, 8, all_used=False)
        return e.nvars, [list(c) for c in e.clauses], {
            "call": "stagecore.encode_relation(n, m, rows, 8, all_used=False)",
            "relation": "brute.offset_relation(4, 2, 3)", "n": n, "m": m, "rows": len(rows)}
    if label == "M2":
        import enc_ext2 as e2
        e = e2.Ext2(4, 9, 3, 1, 2)
        return e.nv, [list(c) for c in e.clauses], {
            "call": "enc_ext2.Ext2(4, 9, 3, 1, 2)",
            "options": "defaults: max_sources=2, first_pair, colex, all_used"}
    raise ValueError(label)


def pin_check(label, nvars, nclauses, cnf_sha256):
    p = PINS[label]
    return {"vars_ok": nvars == p["vars"], "clauses_ok": nclauses == p["clauses"],
            "sha_ok": cnf_sha256 == p["cnf_sha256"],
            "ok": nvars == p["vars"] and nclauses == p["clauses"] and
            cnf_sha256 == p["cnf_sha256"]}


def binding_cnf(nvars, clauses):
    """The formula with its last clause removed. cake_lpr must reject the
    original proof against it: a proof checked against a formula it was not
    made for must fail (shows the check is tied to this CNF)."""
    return dimacs(nvars, clauses[:-1])


def verdict(tools_ok, records):
    """Frozen order: TOOLS_FAILED > SAT_FOUND > PIN_MISMATCH > CERTIFIED_M1_M2 >
    NOT_CERTIFIED. records: label -> record with 'status' and 'pin'."""
    if not tools_ok:
        return "TOOLS_FAILED"
    if any(str(r.get("status", "")).startswith("sat") for r in records.values()):
        return "SAT_FOUND"
    if any(not (records.get(lb, {}).get("pin") or {}).get("ok") for lb in REQUIRED):
        return "PIN_MISMATCH"
    if all(records.get(lb, {}).get("status") == "unsat_certified" for lb in REQUIRED):
        return "CERTIFIED_M1_M2"
    return "NOT_CERTIFIED"
