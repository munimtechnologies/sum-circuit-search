# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Seed circuits for job lift6-v2.

SEED is the classic 11-gate circuit for SUM_5 (11 = size(SUM_5), Knuth TAOCP
7.1.2; Kulikov et al.), re-expressed by hand in enc2 normal form (every gate
f(0,0) = 0, output negations pushed into readers and outputs). Inputs x1..x5
are nodes 0..4. Hand check by weights w3 = x1+x2+x3, w2 = x4+x5:
  5 = x4^x5, 6 = x1^x2, 7 = 6^x3 = parity(x1..x3), 8 = 5^7 = parity (bit 0),
  9 = x4^7, 10 = (NOT 5) AND 9, 11 = x2^x3, 12 = 6 OR 11 (= [w3 in {1,2}]),
  13 = 10^12 (bit 1), 14 = 7^12, 15 = (NOT 13) AND 14 (bit 2).
The job re-checks it on all 32 rows before using it.
Standard library only.
"""
XOR, OR, NA_B = [0, 1, 1, 0], [0, 1, 1, 1], [0, 1, 0, 0]

SEED = {"n": 5, "gates": [
    [3, 4, XOR],     # 5
    [0, 1, XOR],     # 6
    [2, 6, XOR],     # 7
    [5, 7, XOR],     # 8  bit 0
    [3, 7, XOR],     # 9
    [5, 9, NA_B],    # 10
    [1, 2, XOR],     # 11
    [6, 11, OR],     # 12
    [10, 12, XOR],   # 13 bit 1
    [7, 12, XOR],    # 14
    [13, 14, NA_B],  # 15 bit 2
], "outs": [[8, 0], [13, 0], [15, 0]]}


def rename_inputs(circ, perm):
    """Input i becomes input perm[i]; operands re-sorted (table transposed)."""
    n = circ["n"]

    def m(v):
        return perm[v] if 0 <= v < n else v

    gates = []
    for j, k, f in circ["gates"]:
        j2, k2, f2 = m(j), m(k), list(f)
        if j2 > k2:
            j2, k2 = k2, j2
            f2 = [f2[0], f2[2], f2[1], f2[3]]
        gates.append([j2, k2, f2])
    return {"n": n, "gates": gates, "outs": [[m(s), p] for s, p in circ["outs"]]}
