# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Clauses (a)-(e) of NOTE-T12-2026-12-29.md (rules P1-P5) for the two open
families of 14-gate SUM_6 circuits: U2* (extcore.Ext and its subclasses
u2star.U2Star, u2star2.U2Star2) and Case B (casebcore.CaseB, casebcube.CaseBX).

Written independently of pcut/pcut.py (job pcut-v1); the hand comparison of the
two is in REVIEW-P12-2026-12-30.md.

A member C' of either family is a 12-gate circuit on 5 inputs; lift(C') is a
14-gate SUM_6 circuit L on 6 inputs (the new input x is node n). The clauses
forbid members whose lift L breaks one of P1-P5 at an XOR-type gate on two
inputs of L (U2*: exactly those members; Case B: a subset, see below). There
are two kinds of such gates in L:

  type D  a gate i of C' that reads two inputs j < l through edges with no
          flip flag and has the XOR table (Case B: and is not the gate h);
  type S  the gate gx[s] = s XOR x (U2*) or s XNOR x (Case B) that the lift
          adds for an input s that is a flip source.

How L is built from C' (extcore.lift, casebcore.lift): an unflagged edge of
gate i from signal s reads s itself; a flagged edge reads gx[s]; every flip
source s gets one gate gx[s] on (s, x); a flagged output at s is gx[s]. In
Case B the bypassed operand a of gate h is read through a gate g on (a, x)
with table [c0, 0, c0, 1] (AND-type), and h reads g instead of a.

Soundness. If size(SUM_6) = 14, Theorem A* gives a member M of one of the two
families; lift(M) is then an optimal 14-gate SUM_6 circuit, so by Corollary
P12 (which needs only size(T) = 12) it satisfies P1-P5, and the assignment of
M with every auxiliary variable set to its definition satisfies every clause
here. Auxiliary variables are only forced one way (definition -> aux) and are
used only negatively in the forbid clauses, so the clauses never cut such a
member. test_p12.py checks this against the independent checker p12check.py
on random members.

In Case B every clause about a reader, a P3 partner or a P4 partner that is
the gate h is left out (h's operands in L differ from its operands in C').
That only removes clauses, so it keeps soundness and loses some strength.

Auxiliary variables are numbered from e.nv + 1 upward by this object's own
counter (self.nv); the encoder object e is never modified. The numbering is
deterministic, so a child process that rebuilds the clauses gets the same
variables (cube literals may name them).

Only the standard library is needed.
"""
import itertools

XOR = [0, 1, 1, 0]


class P12Clauses(object):
    """P1-P5 clauses for an encoder object e (U2* or Case B family).

    self.clauses = self.defs + the forbid clauses; self.nv is the largest
    variable used (encoder variables plus the auxiliary ones)."""

    def __init__(self, e):
        self.e = e
        self.n, self.k, self.m = e.n, e.k, e.m
        self.caseb = hasattr(e, "hs")
        self.base_nv = e.nv
        self.nv = e.nv
        self.defs = []
        self.forbid = []
        self.pidx = [dict((tuple(int(z) for z in p), idx) for idx, p in enumerate(e.pairs[i]))
                     for i in range(self.k)]
        self.X = {}
        self.Ru = {}
        self.Rf = {}
        self.SRC = {}
        self.A = {}
        self._build()
        self.n_aux = self.nv - self.base_nv
        self.clauses = list(self.defs) + [cl for _, cl in self.forbid]

    # -- helpers -------------------------------------------------------------
    def _new(self):
        self.nv += 1
        return self.nv

    def _get(self, table, key):
        v = table.get(key)
        if v is None:
            v = self._new()
            table[key] = v
        return v

    def _def(self, *lits):
        self.defs.append([int(x) for x in lits])

    def _forbid(self, rule, *lits):
        self.forbid.append((rule, [int(x) for x in lits]))

    def _noth(self, i):
        """Literal list that makes a clause true when gate i is h (Case B)."""
        return [self.e.hs[i]] if self.caseb else []

    def _notxor(self, i):
        f = self.e.fn[i]
        return [-f[1], -f[2], f[3]]

    # -- clauses -------------------------------------------------------------
    def _build(self):
        e, n, k, m = self.e, self.n, self.k, self.m
        S = n + k
        # auxiliary definitions
        for i in range(k):
            for idx, pr in enumerate(e.pairs[i]):
                j, l = int(pr[0]), int(pr[1])
                s_ = e.sel[i][idx]
                for slot, sig in ((0, j), (1, l)):
                    g = e.fl[i][slot]
                    self._def(self._get(self.Rf, (i, sig)), -s_, -g)
                    if sig >= n:
                        self._def(self._get(self.Ru, (i, sig)), -s_, g)
                if l < n:
                    x = self._get(self.X, (i, j, l))
                    self._def(x, -s_, e.fl[i][0], e.fl[i][1], *(self._notxor(i) + self._noth(i)))
                for su in (0, 1):
                    u = (j, l)[su]
                    t = (j, l)[1 - su]
                    if u >= n:
                        continue
                    gu = e.fl[i][su]
                    gt = e.fl[i][1 - su]
                    for phi in (0, 1):
                        a = self._get(self.A, (u, t, phi))
                        self._def(a, -s_, gu, (-gt if phi else gt),
                                  *(self._notxor(i) + self._noth(i)))
        for s in range(S):
            src = self._get(self.SRC, s)
            for i2 in range(k):
                v = self.Rf.get((i2, s))
                if v is not None:
                    self._def(src, -v)
            for t in range(m):
                self._def(src, -e.outsel[t][s], -e.flo[t])
        # type D gates
        for (i, j, l), x in sorted(self.X.items()):
            g = n + i
            for t in range(m):                                   # P1: not an output
                self._forbid("P1", -x, -e.outsel[t][g], e.flo[t])
            rus = [self.Ru[(i2, g)] for i2 in range(i + 1, k) if (i2, g) in self.Ru]
            for a, b in itertools.combinations(rus, 2):          # P1: two direct readers
                self._forbid("P1", -x, -a, -b)
            for a in rus:                                        # P1: direct reader + gx[g]
                self._forbid("P1", -x, -a, -self.SRC[g])
            for i2 in range(i + 1, k):
                f = e.fn[i2]
                for idx2, pr in enumerate(e.pairs[i2]):
                    pr = (int(pr[0]), int(pr[1]))
                    if g not in pr:
                        continue
                    sg = 0 if pr[0] == g else 1
                    so = 1 - sg
                    s2 = e.sel[i2][idx2]
                    # P2: reader not constant at g1 = 0 (the value at x = y)
                    self._forbid("P2", -x, -s2, e.fl[i2][sg], (f[1] if sg == 0 else f[2]),
                                 *self._noth(i2))
                    # P5: reader's other operand is not x or y
                    if pr[so] in (j, l):
                        self._forbid("P5", -x, -s2, e.fl[i2][sg], e.fl[i2][so],
                                     *self._noth(i2))
            for i2 in range(k):                                  # P3
                if i2 == i:
                    continue
                idx2 = self.pidx[i2].get((j, l))
                if idx2 is None:
                    continue
                self._forbid("P3", -x, -e.sel[i2][idx2], e.fl[i2][0], e.fl[i2][1],
                             *self._noth(i2))
            for t in range(S):                                   # P4, partner t a signal
                if t in (j, l):
                    continue
                for phi in (0, 1):
                    a = self.A.get((j, t, phi))
                    b = self.A.get((l, t, phi))
                    if a is not None and b is not None:
                        self._forbid("P4", -x, -a, -b)
            self._forbid("P4", -x, -self.SRC[j], -self.SRC[l])  # P4, partner t = x
        # type S gates: gx[s] for an input flip source s
        for s in range(n):
            rfs = [self.Rf[(i2, s)] for i2 in range(k) if (i2, s) in self.Rf]
            for a, b in itertools.combinations(rfs, 2):          # P1: two readers
                self._forbid("P1", -a, -b)
            for t in range(m):                                   # P1: gx[s] an output
                self._forbid("P1", -e.outsel[t][s], -e.flo[t])
            for i2 in range(k):                                  # P2
                f = e.fn[i2]
                for idx2, pr in enumerate(e.pairs[i2]):
                    pr = (int(pr[0]), int(pr[1]))
                    if s not in pr:
                        continue
                    sg = 0 if pr[0] == s else 1
                    s2 = e.sel[i2][idx2]
                    fg = e.fl[i2][sg]
                    if not self.caseb:
                        # gx[s] = s XOR x is 0 at s = x
                        self._forbid("P2", -s2, -fg, (f[1] if sg == 0 else f[2]))
                    else:
                        # gx[s] = s XNOR x is 1 at s = x
                        fa, fb = (f[2], f[3]) if sg == 0 else (f[1], f[3])
                        self._forbid("P2", -s2, -fg, fa, fb, *self._noth(i2))
                        self._forbid("P2", -s2, -fg, -fa, -fb, *self._noth(i2))
            if self.caseb:                                       # P3: g reads (s, x)
                for i in range(k):
                    for idx, pr in enumerate(e.pairs[i]):
                        for sl in (0, 1):
                            if int(pr[sl]) != s:
                                continue
                            mism = e.slot if sl == 0 else -e.slot
                            self._forbid("P3", -e.hs[i], -e.sel[i][idx], mism, -self.SRC[s])
            for gs in range(n, S):                               # P4, partner t a gate source
                a = self.A.get((s, gs, 0))
                if a is not None:
                    self._forbid("P4", -self.SRC[s], -self.SRC[gs], -a)

    # -- exact values of the auxiliary variables (for tests) -----------------
    def aux_values(self, dec):
        """Every auxiliary variable set to its definition for a decoded member."""
        gates = dec["gates"]
        h = dec.get("h") if self.caseb else None
        val = {}

        def reads(i2, s, flag):
            g = gates[i2]
            return any(int(g["pair"][sl]) == s and int(g["flip"][sl]) == flag for sl in (0, 1))

        def isxor(g):
            return [int(v) for v in g["f"]] == XOR

        for (i2, s), v in self.Rf.items():
            val[v] = reads(i2, s, 1)
        for (i2, s), v in self.Ru.items():
            val[v] = reads(i2, s, 0)
        for (i, j, l), v in self.X.items():
            g = gates[i]
            val[v] = ([int(z) for z in g["pair"]] == [j, l] and not any(g["flip"])
                      and isxor(g) and i != h)
        for (u, t, phi), v in self.A.items():
            ok = False
            for i, g in enumerate(gates):
                pr = [int(z) for z in g["pair"]]
                if i == h or not isxor(g) or sorted(pr) != sorted([u, t]):
                    continue
                if int(g["flip"][pr.index(u)]) == 0 and int(g["flip"][pr.index(t)]) == phi:
                    ok = True
            val[v] = ok
        for s, v in self.SRC.items():
            val[v] = (any(int(g["pair"][sl]) == s and int(g["flip"][sl])
                          for g in gates for sl in (0, 1))
                      or any(int(o["node"]) == s and int(o["flip"]) for o in dec["outs"]))
        return val

    def stats(self):
        by = {}
        for rule, _ in self.forbid:
            by[rule] = by.get(rule, 0) + 1
        return {"aux_vars": self.n_aux, "def_clauses": len(self.defs),
                "forbid_clauses": len(self.forbid), "by_rule": by}
