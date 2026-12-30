# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Child process of job pcutfix-v1: solve one (sub-)cube.

Runs job_cncpilot.solve_child (the released solve of cncpilot-v1, cncdeep-v1
and pcut-v1: the family's encoder, the cube literals as unit clauses, every
model lifted and checked on every row by the family's two checkers). With
spec["pmode"]:
  "XOR"  the clauses of pcut.PCut (pcut-v1's P1-P5, released in v0.2.26) are added;
  "E"    the clauses of pcut2.PCut2(cls="E") (P1-P5 for the class-E gates) are added;
  None   nothing is added (the controls).
Any lifted circuit is checked a third time by indep_check2.check_sum and its
P1-P5 violations for the same class are listed.

Usage: python pcutfix_child.py --one SPEC.json  (prints one JSON line)
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import job_cncpilot as jp  # noqa: E402


def solve(spec):
    mod, _ = jp.family(spec["family"])
    orig = mod.build
    mode = spec.get("pmode")
    if mode not in (None, "XOR", "E"):
        raise ValueError("pmode must be None, 'XOR' or 'E'")
    if mode:
        fam = "cb" if spec["family"] == "cb" else "ext"
        if mode == "XOR":
            import pcut

            def extra(e):
                return pcut.PCut(e, fam).clauses
        else:
            import pcut2

            def extra(e):
                return pcut2.PCut2(e, fam, cls="E").clauses

        def build_p(s):
            e, cl = orig(s)
            return e, list(cl) + extra(e)

        mod.build = build_p
    try:
        out = jp.solve_child(spec)
    finally:
        mod.build = orig
    up = out.get("lifted")
    if up:
        import indep_check2 as ic2
        out["lifted_checked"] = True
        out["indep_sum_ok"] = bool(ic2.check_sum(up["gates"], up["outs"], up["n"]))
        out["indep_gates"] = len(up["gates"])
        out["indep_p_violations"] = ic2.p_violations(up["gates"], up["outs"], up["n"],
                                                     cls="E" if mode == "E" else "XOR")
    out["pmode"] = mode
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
