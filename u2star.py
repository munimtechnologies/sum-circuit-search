# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""U2*: the Case A family of 14-gate SUM_6 circuits, with the restrictions of
THEORY-SUM6-CASEA-STAR-2026-12-12.md (Proposition A*).

U2Star(n, k, m, c1, c2) is extcore.Ext (the two-phase "extension" encoder of
THEORY-F51-EXT.md) plus three groups of clauses:

  (i)   xor_readers: a gate that reads an input through an edge with no flip
        flag is XOR-type. Tables are normalised to f(0,0) = 0, so its table is
        exactly [0, 1, 1, 0].
  (ii)  fanout: for every input y, the number of gates that read y through an
        edge with no flip flag, plus 1 if y is a flip source (M[y]), is at
        most `fanout`.
  (iii) lone_xor: if a gate reads input y (through any edge) and no other gate
        reads y, that gate is XOR-type.

They hold for (n, k) = (5, 12) only (Proposition A* uses SUM_6 >= 14,
G(5,1) = 12 and the draft's (a)-(c)), and for the control (4, 9) by Lemma L.
The small controls are chosen so that a known member satisfies them.

Only the standard library is needed to build the CNF.
"""
import itertools

import extcore as ec


class U2Star(ec.Ext):
    def __init__(self, n, k, m, c1, c2, xor_readers=True, fanout=2, lone_xor=True,
                 **kw):
        ec.Ext.__init__(self, n, k, m, c1, c2, **kw)
        self.base_clauses = len(self.clauses)
        self.base_vars = self.nv
        self.xor_readers = bool(xor_readers)
        self.fanout = fanout
        self.lone_xor = bool(lone_xor)
        self.w = None
        self.u = None
        if fanout is not None:
            self.w = [[self._v() for _ in range(n)] for _ in range(k)]
        if self.lone_xor:
            self.u = [[self._v() for _ in range(n)] for _ in range(k)]
        self._star()

    def input_positions(self, i):
        """(pair index, operand position, input) for every operand slot of
        gate i that holds an input."""
        out = []
        for idx, pr in enumerate(self.pairs[i]):
            for e in (0, 1):
                if pr[e] < self.n:
                    out.append((idx, e, pr[e]))
        return out

    def _star(self):
        n, k = self.n, self.k
        if self.lone_xor:
            # u[i][y] -> gate i reads y (one of its pairs containing y is chosen)
            for i in range(k):
                for y in range(n):
                    cl = [-self.u[i][y]]
                    cl.extend(self.sel[i][idx] for idx, pr in enumerate(self.pairs[i])
                              if y in pr)
                    self._add(*cl)
        for i in range(k):
            f1, f2, f3 = self.fn[i][1], self.fn[i][2], self.fn[i][3]
            for idx, e, y in self.input_positions(i):
                s_ = self.sel[i][idx]
                g_ = self.fl[i][e]
                if self.xor_readers:
                    self._add(-s_, g_, f1)
                    self._add(-s_, g_, f2)
                    self._add(-s_, g_, -f3)
                if self.fanout is not None:
                    self._add(-s_, g_, self.w[i][y])
                if self.lone_xor:
                    others = [self.u[i2][y] for i2 in range(k) if i2 != i]
                    self._add(-s_, f1, *others)
                    self._add(-s_, f2, *others)
                    self._add(-s_, -f3, *others)
        if self.fanout is not None:
            for y in range(n):
                vs = [self.w[i][y] for i in range(k)] + [self.M[y]]
                for comb in itertools.combinations(vs, self.fanout + 1):
                    self._add(*[-x for x in comb])

    def extra_clauses(self):
        return self.clauses[self.base_clauses:]

    def assignment(self, dec):
        """Full assignment for a decoded-format member (for tests)."""
        val = ec.Ext.assignment(self, dec)
        n = self.n
        for i, g in enumerate(dec["gates"]):
            pr = g["pair"]
            for y in range(n):
                if self.w is not None:
                    val[self.w[i][y]] = any(pr[e] == y and not g["flip"][e] for e in (0, 1))
                if self.u is not None:
                    val[self.u[i][y]] = y in pr
        return val

    def cube(self, c):
        """Unit clauses of cube c = (f0, f1, m0, m1, m2): the flip flags of
        gate 0 (which reads inputs 0 and 1) and whether signals 0, 1 and 2
        are flip sources."""
        f0, f1, m0, m1, m2 = c
        lits = [(self.fl[0][0], f0), (self.fl[0][1], f1), (self.M[0], m0),
                (self.M[1], m1), (self.M[2], m2)]
        return [[v if b else -v] for v, b in lits]


def cube_list():
    """The 14 cubes. Left out, because no member can be in them: a flag on
    gate 0's edge from input e without M[e] (Ext has the clause
    sel -> (flag -> M[source]) and gate 0 reads inputs 0 and 1), and three
    flip sources among signals 0, 1, 2 (Ext allows at most two)."""
    out = []
    for f0 in (0, 1):
        for f1 in (0, 1):
            for m0 in (0, 1):
                for m1 in (0, 1):
                    for m2 in (0, 1):
                        if (f0 and not m0) or (f1 and not m1):
                            continue
                        if m0 + m1 + m2 > 2:
                            continue
                        out.append((f0, f1, m0, m1, m2))
    return out


def cube_name(c):
    return "f%d%d-m%d%d%d" % tuple(c)


def cube_of(dec):
    """The cube a decoded member lies in (its real flags and sources)."""
    src = set(ec.flip_sources(dec))
    g0 = dec["gates"][0]
    return (g0["flip"][0], g0["flip"][1], int(0 in src), int(1 in src), int(2 in src))
