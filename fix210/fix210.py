# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Pure rules of job fix210-v1 (standard library only).

p12time-v2 (2026-12-31) replicated four of the five closures pcut-v1 reported
(Case B 46, 111, 421, 459) but not U2* parent 210: under the same 300 s cap the
BASE arm left 1 of its 16 children open and the P12 arm 3 of 16. All three
splits (pcut-v1, BASE, P12) agree that the hard part of 210 is the branch
699 & 747; march_cu split that branch on different variables in each arm.

fix210-v1 settles 210 in two stages:
  stage 1 (300 s cap, the frozen cap): BASE and P12 each solve pcut-v1's own
          four cubes of the hard branch (so both arms see the split under which
          pcut-v1 closed 210);
  stage 2 (3600 s cap): each arm re-solves its own children that timed out in
          p12time-v2 (P12: 3, BASE: 1).
Everything outside the hard branch was already UNSAT in p12time-v2 in both
arms, so a complete stage closes 210 for that arm (covers checked below).

All cubes are suffixes after PARENT_CNC, copied from the stdout of p12time-v2
(compete-results/p12time-v2) and pcut-v1 (compete-results/pcut-v1).
"""
import itertools

PARENT_CUBE = 210
PARENT_CNC = (-1601, -1604, -1139, -754, -755, 703, -704, 751, -702, 701)
HARD = (699, 747)

# p12time-v2 BASE arm, children d00..d14 (UNSAT) and d15 (timeout at 300 s)
BASE_DONE = (
    (-699, 747, 698, -696), (-699, 747, 698, 696),
    (-699, 747, -698, -697), (-699, 747, -698, 697),
    (-699, -747, 744, 843), (-699, -747, 744, -843),
    (-699, -747, -744, -745), (-699, -747, -744, 745),
    (699, -747, 843, 24), (699, -747, 843, -24),
    (699, -747, -843, -697), (699, -747, -843, 697),
    (699, 747, -745, 698), (699, 747, -745, -698),
    (699, 747, 745, 774),
)
BASE_OPEN = ((699, 747, 745, -774),)

# p12time-v2 P12 arm, children d00..d11 and d15 (UNSAT), d12..d14 (timeouts)
P12_DONE = (
    (-699, -697, -696, -694), (-699, -697, -696, 694),
    (-699, -697, 696, -694), (-699, -697, 696, 694),
    (-699, 697, -696, -694), (-699, 697, -696, 694),
    (-699, 697, 696, -694), (-699, 697, 696, 694),
    (699, -747, -842, -697), (699, -747, -842, 697),
    (699, -747, 842, 13), (699, -747, 842, -13),
    (699, 747, 744, 774),
)
P12_OPEN = ((699, 747, -744, -697), (699, 747, -744, 697), (699, 747, 744, -774))

# pcut-v1 (BASE + pcut.py) children d12..d15 of parent 210, all UNSAT there
PCUT_CUBES = ((699, 747, -746, -842), (699, 747, -746, 842),
              (699, 747, 746, -775), (699, 747, 746, 775))

UNSAT = "unsat_in_family"
FOUND = ("sat_verified", "sat_verified_other_cube")
BAD = ("sat_BAD", "conflict")
TIMEOUT = "timeout"


def in_region(cube, region):
    return tuple(cube[:len(region)]) == tuple(region)


def outside(cubes, region):
    return [c for c in cubes if not in_region(c, region)]


def cover(cubes):
    """Is the list of cubes (tuples of literals) a complete and disjoint
    partition of all assignments to the variables it mentions?"""
    vs = sorted(set(abs(x) for c in cubes for x in c))
    lo, hi = None, None
    for bits in itertools.product((False, True), repeat=len(vs)):
        val = dict(zip(vs, bits))
        n = 0
        for c in cubes:
            if all(val[abs(x)] == (x > 0) for x in c):
                n += 1
        lo = n if lo is None else min(lo, n)
        hi = n if hi is None else max(hi, n)
    return {"vars": len(vs), "cubes": len(cubes),
            "complete": bool(lo is not None and lo >= 1),
            "disjoint": bool(hi is not None and hi <= 1)}


def check_covers():
    """The four routes by which an arm can close 210."""
    return {
        "base_own": cover(list(BASE_DONE) + list(BASE_OPEN)),
        "p12_own": cover(list(P12_DONE) + list(P12_OPEN)),
        "base_pcut_route": cover(outside(BASE_DONE, HARD) + list(PCUT_CUBES)),
        "p12_pcut_route": cover(outside(P12_DONE, HARD) + list(PCUT_CUBES)),
    }


def all_unsat(sts, n):
    return len(sts) == n and all(s == UNSAT for s in sts)


def settle(stage1, stage2):
    """Frozen verdict of fix210-v1.

    stage1: {"base": [4 statuses], "p12": [4 statuses]} on PCUT_CUBES, 300 s.
    stage2: {"base": [1 status] on BASE_OPEN, "p12": [3 statuses] on P12_OPEN},
            3600 s.
    Order: BUG > FOUND > ERROR > P_EFFECT > SPLIT_EFFECT > P12_WEAKER >
    NEITHER_300."""
    sts = [s for d in (stage1, stage2) for a in ("base", "p12") for s in d.get(a, [])]
    b300 = all_unsat(stage1.get("base", []), len(PCUT_CUBES))
    p300 = all_unsat(stage1.get("p12", []), len(PCUT_CUBES))
    blong = all_unsat(stage2.get("base", []), len(BASE_OPEN))
    plong = all_unsat(stage2.get("p12", []), len(P12_OPEN))
    if any(s in BAD for s in sts):
        v = "BUG"
    elif any(s in FOUND for s in sts):
        v = "FOUND"
    elif any(s not in (UNSAT, TIMEOUT) for s in sts):
        v = "ERROR"
    elif p300 and not b300:
        v = "P_EFFECT"
    elif p300 and b300:
        v = "SPLIT_EFFECT"
    elif b300:
        v = "P12_WEAKER"
    else:
        v = "NEITHER_300"
    return {"verdict": v,
            "base_pcut_split_300": b300, "p12_pcut_split_300": p300,
            "base_own_split_long": blong, "p12_own_split_long": plong,
            "base_closes_210": b300 or blong, "p12_closes_210": p300 or plong}
