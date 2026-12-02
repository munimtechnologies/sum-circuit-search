# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Search 1b: give the 17 open one-column shapes of search 1 more solver time.

Search 1 (job sum-circuit-search-v1, 2026-12-02) left 22 of 441 shapes open on time
limits. This job reruns 17 of them with longer limits, using the EXACT code that ran
in search 1. That code is downloaded from the v0.1.0 release snapshot
(results/sum-circuit-search-v1/code/ in github.com/munimtechnologies/sum-circuit-search),
and its sha256 hashes are recorded.

Left out, with reasons (see PLAN.md):
- P x5 -> P@0+D@1: already closed by the sandwich bound (size(SUM_5) = 11).
- the four shapes with outputs P@0+P@1+P@2: profitable only if size(SUM_6) <= 13,
  which jobs f51-direct-v1 and sum6-lb-v1 decide.

Each shape starts at (search 1's proved bound + 1); sizes below were proved UNSAT
by search 1 (results.json there). So "no_circuit_up_to" here combines both runs.

python job_open.py --out-dir /out [--minutes 650] [--workers 3]
"""
import argparse
import hashlib
import json
import os
import sys
import time
import unittest
import urllib.request

FILES = ["job.py", "sumcore.py", "known_blocks.py", "solve_one.py", "test_sumcore.py"]
BASES = [
    "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/v0.1.0/results/sum-circuit-search-v1/code/",
    "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/main/results/sum-circuit-search-v1/code/",
]

# (inputs, outputs) -> largest size proved UNSAT by search 1 (stdout.txt there)
OPEN = {
    ("P@0+P@0+D@0+D@0", "D@0+D@1"): 7,
    ("P@0+P@0+P@0+P@0+D@0", "D@0+P@1+P@1"): 7,
    ("P@0+P@0+P@0+P@0+D@0", "P@0+P@1+D@1"): 7,
    ("P@0+P@0+P@0+P@0+D@0", "P@0+P@0+D@1"): 7,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@0+P@1+P@2"): 7,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@0+P@1+P@1"): 7,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@1+P@1+P@1"): 7,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@1+P@1+P@2"): 7,
    ("P@0+P@0+P@0+P@0+D@0", "D@0+D@1"): 8,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "D@0+P@1+P@2"): 8,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "D@0+P@1+P@1"): 8,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+D@1+P@2"): 8,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+D@0+P@2"): 8,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@1+D@1"): 7,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@0+D@1"): 7,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@1+D@2"): 8,
    ("P@0+P@0+P@0+P@0+P@0+P@0", "D@0+D@1"): 7,
}


def fetch(code_dir, tries=12, wait=300):
    """The snapshot is committed right after the run that filed this job, so retry
    for up to an hour in case the job starts first."""
    for attempt in range(tries):
        got = fetch_once(code_dir)
        if got is not None:
            return got
        print("[fetch] attempt %d failed; waiting %d s" % (attempt + 1, wait), flush=True)
        time.sleep(wait)
    raise SystemExit("could not download the search-1 code")


def fetch_once(code_dir):
    os.makedirs(code_dir, exist_ok=True)
    hashes, used = {}, None
    for base in BASES:
        try:
            for f in FILES:
                with urllib.request.urlopen(base + f, timeout=60) as r:
                    data = r.read()
                with open(os.path.join(code_dir, f), "wb") as fh:
                    fh.write(data)
                hashes[f] = hashlib.sha256(data).hexdigest()
            used = base
            break
        except Exception as exc:  # try the next base
            print("[fetch] %s failed: %s" % (base, exc), flush=True)
            hashes = {}
    if used is None:
        return None
    return used, hashes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--minutes", type=float, default=650.0)
    ap.add_argument("--step-timeout", type=float, default=4500.0)
    ap.add_argument("--shape-budget", type=float, default=6000.0)
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    code_dir = os.path.join(args.out_dir, "code")
    used, hashes = fetch(code_dir)
    with open(os.path.join(args.out_dir, "code-source.json"), "w") as fh:
        json.dump({"base": used, "sha256": hashes}, fh, indent=1)
    print("[fetch] " + used, flush=True)

    sys.path.insert(0, code_dir)
    # 1. the code's own unit tests must pass first
    suite = unittest.defaultTestLoader.loadTestsFromName("test_sumcore")
    res = unittest.TextTestRunner(verbosity=1).run(suite)
    if not res.wasSuccessful():
        raise SystemExit("test_sumcore failed")

    import job  # noqa: E402  (search 1's job.py)
    sc = job.sc
    orig_enum = sc.enumerate_shapes
    names = set(OPEN)

    def enum_open(max_wires, *a, **k):
        keep = [t for t in orig_enum(max_wires, *a, **k)
                if (sc.shape_name(t[0]), sc.shape_name(t[1])) in names]
        if len(keep) != len(OPEN):
            raise SystemExit("expected %d open shapes, enumeration gave %d" % (len(OPEN), len(keep)))
        return keep

    sc.enumerate_shapes = enum_open
    orig_search = job.Runner.search

    def search_from_bound(self, inputs, outputs, s_lo, s_hi):
        key = (sc.shape_name(inputs), sc.shape_name(outputs))
        if s_lo == 0 and key in OPEN:
            s_lo = OPEN[key] + 1
        return orig_search(self, inputs, outputs, s_lo, s_hi)

    job.Runner.search = search_from_bound
    sys.argv = ["job.py", "--out-dir", args.out_dir, "--max-wires", "6",
                "--minutes", str(args.minutes), "--step-timeout", str(args.step_timeout),
                "--shape-budget", str(args.shape_budget), "--workers", str(args.workers)]
    job.main()


if __name__ == "__main__":
    main()
