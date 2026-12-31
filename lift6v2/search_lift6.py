# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Enumerate circuits of exactly s gates for F(n, c) with the public encoder
enc2 (no symmetry breaking) and PySAT. lift6-v2: optionally fix the first p
gates to those of a seed circuit (unit clauses on enc2's gate selectors), so
the solver only has to complete the rest. lift6-v1 showed the unrestricted
11-gate search returns no model in 30 minutes. Each circuit is written as one
JSON line as soon as it is found; a blocking clause over the gate and output
choices makes every circuit differ from the earlier ones in the batch.

usage: python search_lift6.py --out FILE --label L [--max-models N]
       [--seed FILE --prefix P] [--n 5 --c 0 --m 3 --s 11]
"""
import argparse
import json
import sys
import time

import brute
import enc2


def make_solver(clauses):
    from pysat.solvers import Solver
    last = None
    for name in ("cadical195", "cadical153", "glucose4", "minisat22"):
        try:
            return name, Solver(name=name, bootstrap_with=clauses)
        except Exception as exc:  # try the next solver
            last = exc
    raise RuntimeError("no PySAT solver: %r" % (last,))


def prefix_units(F, seed, p):
    """Unit clauses fixing gates n .. n+p-1 to the seed's gates."""
    n = F.n
    units = []
    for t in range(p):
        j, k, f = seed["gates"][t]
        fi = enc2.FUNCS.index(tuple(f))
        units.append([F.opt[(n + t, j, k, fi)]])
    return units


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="free")
    ap.add_argument("--max-models", type=int, default=100)
    ap.add_argument("--seed", default=None)
    ap.add_argument("--prefix", type=int, default=0)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--c", type=int, default=0)
    ap.add_argument("--m", type=int, default=3)
    ap.add_argument("--s", type=int, default=11)
    a = ap.parse_args(argv)
    n, m, rows = brute.offset_relation(a.n, a.c, a.m)
    F = enc2.encode(n, m, rows, a.s)
    clauses = [list(cl) for cl in F.clauses]
    if a.seed and a.prefix > 0:
        with open(a.seed) as fh:
            seed = json.load(fh)
        clauses += prefix_units(F, seed, a.prefix)
    struct = sorted(list(F.opt.values()) + list(F.out.values()))
    name, solver = make_solver(clauses)
    print("SEARCH_START label=%s solver=%s prefix=%d vars=%d clauses=%d" %
          (a.label, name, a.prefix, F.nvars, len(clauses)), flush=True)
    t0 = time.time()
    count, exhausted = 0, False
    with open(a.out, "a") as fh:
        while count < a.max_models:
            t = time.time()
            if not solver.solve():
                exhausted = True
                break
            model = solver.get_model()
            circ = enc2.decode(F, model)
            pos = set(x for x in model if x > 0)
            solver.add_clause([-v for v in struct if v in pos])
            circ["batch"] = a.label
            circ["solve_seconds"] = round(time.time() - t, 2)
            fh.write(json.dumps(circ, sort_keys=True) + "\n")
            fh.flush()
            count += 1
            print("FOUND label=%s k=%d seconds=%.2f" % (a.label, count, time.time() - t),
                  flush=True)
    solver.delete()
    print("SEARCH_DONE label=%s models=%d exhausted=%s seconds=%.1f" %
          (a.label, count, exhausted, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
