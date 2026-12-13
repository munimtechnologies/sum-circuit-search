# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""U2**: the restricted Case A family U2* (u2star.U2Star) plus two more
restrictions that every member must satisfy, from published facts only.

  (iv)  mc_min: at least mc_min gates of C' are AND-type (not XOR). The lift
        of C' (extcore.lift) adds only XOR gates and keeps every gate table
        of C', so its AND-type gates are exactly those of C'. The lift
        computes the Hamming weight of n + 1 bits, whose multiplicative
        complexity is (n + 1) - popcount(n + 1) (Boyar and Peralta,
        "Tight bounds for the multiplicative complexity of symmetric
        functions", Theoretical Computer Science 396 (2008) 223-246). With
        normalised non-degenerate tables (f(0,0) = 0, not constant, not a
        projection), the only table of even weight is XOR = [0, 1, 1, 0];
        every other table is AND-type. For n = 5: at least 4.
  (v)   readers_max: every input is read by at most readers_max gates of C'
        (flagged or not). In phase 0, C' is a k-gate circuit for SUM_n.
        Setting an input y to 0 makes each gate that reads y a constant, a
        wire or a negated wire, so it can be removed; what is left computes
        SUM_{n-1} with k - r gates, where r = number of readers of y. So
        r <= k - size(SUM_{n-1}). For (n, k) = (5, 12): 12 - 9 = 3
        (size(SUM_4) = 9).

Both are implied by facts about the lifted circuit, so they never remove a
real member; they only tell the solver what it would otherwise have to find
out itself. Only the standard library is needed to build the CNF.
"""
import itertools

import u2star as us

# size(SUM_n) for n <= 5 (Knuth, TAOCP 4A, 7.1.2; Kulikov, Pechenev and
# Slezkin, arXiv:2102.12579). SUM_1 is a wire (0 gates).
SUM_SIZE = {1: 0, 2: 2, 3: 5, 4: 9, 5: 11}

XOR = [0, 1, 1, 0]


def mc_bound(n):
    """AND-type gates any circuit for the Hamming weight of n + 1 bits
    needs (Boyar-Peralta): (n + 1) - popcount(n + 1)."""
    N = n + 1
    return N - bin(N).count("1")


def reader_cap(n, k):
    """Most readers an input of a k-gate C' for SUM_n can have."""
    return k - SUM_SIZE[n - 1]


class U2Star2(us.U2Star):
    def __init__(self, n, k, m, c1, c2, mc_min=None, readers_max=None, **kw):
        us.U2Star.__init__(self, n, k, m, c1, c2, **kw)
        self.base2_clauses = len(self.clauses)
        self.base2_vars = self.nv
        self.mc_min = mc_min
        self.readers_max = readers_max
        self.a = None
        self.r = None
        if mc_min:
            # a[i] -> gate i is not XOR; among any k - mc_min + 1 gates at
            # least one a[i] is true, i.e. at least mc_min of them are true.
            self.a = [self._v() for _ in range(k)]
            for i in range(k):
                f1, f2, f3 = self.fn[i][1], self.fn[i][2], self.fn[i][3]
                self._add(-self.a[i], -f1, -f2, f3)
            size = k - mc_min + 1
            if size <= 0:
                self._add(-self.T)
            else:
                for comb in itertools.combinations(self.a, size):
                    self._add(*comb)
        if readers_max is not None:
            # r[i][y] <- gate i reads input y; at most readers_max r[.][y].
            self.r = [[self._v() for _ in range(n)] for _ in range(k)]
            for i in range(k):
                for idx, pr in enumerate(self.pairs[i]):
                    for y in pr:
                        if y < n:
                            self._add(-self.sel[i][idx], self.r[i][y])
            for y in range(n):
                col = [self.r[i][y] for i in range(k)]
                for comb in itertools.combinations(col, readers_max + 1):
                    self._add(*[-x for x in comb])

    def extra2_clauses(self):
        return self.clauses[self.base2_clauses:]

    def assignment(self, dec):
        """Full assignment for a decoded-format member (for tests)."""
        val = us.U2Star.assignment(self, dec)
        for i, g in enumerate(dec["gates"]):
            if self.a is not None:
                val[self.a[i]] = list(g["f"]) != XOR
            if self.r is not None:
                for y in range(self.n):
                    val[self.r[i][y]] = y in g["pair"]
        return val


def and_count(dec):
    return sum(1 for g in dec["gates"] if list(g["f"]) != XOR)


def readers(dec, y):
    return sum(1 for g in dec["gates"] if y in g["pair"])
