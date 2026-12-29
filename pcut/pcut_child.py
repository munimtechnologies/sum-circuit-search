# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Child process of job pcut-v1: solve one (sub-)cube.

It runs job_cncpilot.solve_child (the released solve of cncpilot-v1 and
cncdeep-v1: the family's encoder, the cube literals as unit clauses, every
model lifted and checked on every row by the family's two checkers). With
spec["pcut"] true, the clauses of pcut.PCut are added to the family's
encoding first. Any lifted circuit is checked a third time by
indep_check.check_sum and its P1-P5 violations are listed.

Usage: python pcut_child.py --one SPEC.json  (prints one JSON line)
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import indep_check as ic  # noqa: E402
import job_cncpilot as jp  # noqa: E402
import pcut  # noqa: E402


def solve(spec):
    mod, _ = jp.family(spec["family"])
    orig = mod.build
    if spec.get("pcut"):
        fam = "cb" if spec["family"] == "cb" else "ext"

        def build_p(s):
            e, cl = orig(s)
            pc = pcut.PCut(e, fam)
            return e, list(cl) + pc.clauses

        mod.build = build_p
    try:
        out = jp.solve_child(spec)
    finally:
        mod.build = orig
    up = out.get("lifted")
    if up:
        out["indep_sum_ok"] = bool(ic.check_sum(up["gates"], up["outs"], up["n"]))
        out["indep_gates"] = len(up["gates"])
        out["indep_p_violations"] = ic.p_violations(up["gates"], up["outs"], up["n"])
    out["pcut"] = bool(spec.get("pcut"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one", required=True)
    args = ap.parse_args(argv)
    with open(args.one) as fh:
        spec = json.load(fh)
    print(json.dumps(solve(spec)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
