# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Case B encoder with three more restrictions and cubes on (h, slot).

casebcore.CaseB encodes the Case B family of THEORY-SUM6-CASEB-2026-12-10.md.
CaseBX adds the restrictions of Proposition 4.3
(THEORY-SUM6-CASEB-ADDENDUM-2026-12-11.md). Like leaf_xor and leaf_fanout
they are valid only for the instance behind a 14-gate SUM_6 circuit
(n = 5, k = 12, m = 3); they only ADD clauses and variables to CaseB.

  h_literal          In phase 1 gate h, with its bypassed operand replaced by
                     the constant c0, still depends on its other operand
                     (Theorem B, item 3).
  c_fanout           In the lifted circuit every input is read by at most
                     that many gates: the gates of D that read it through an
                     edge that is not complemented, plus g' if the input is
                     the flip source (complemented edges read g' instead).
  input_bypass_zero  If the bypassed operand of h is an input, then c0 = 0.

cube(h, slot) gives the two unit clauses that fix which gate is h and which
of its operands is bypassed; the 2k cubes partition the family.
"""
import itertools

import casebcore as cb


class CaseBX(cb.CaseB):
    def __init__(self, n, k, m, c1=1, c2=0, leaf_xor=False, leaf_fanout=None,
                 h_literal=True, c_fanout=2, input_bypass_zero=True):
        cb.CaseB.__init__(self, n, k, m, c1, c2, leaf_xor=leaf_xor,
                          leaf_fanout=leaf_fanout)
        self.h_literal = h_literal
        self.c_fanout = c_fanout
        self.input_bypass_zero = input_bypass_zero
        self.base_nv = self.nv
        self.base_clauses = len(self.clauses)
        self.w = None
        if c_fanout is not None:
            # w[i][t]: gate i reads input t through an edge with no flip flag
            self.w = [[self._v() for _ in range(n)] for _ in range(k)]
        self._extra()

    def _extra(self):
        n, k = self.n, self.k
        SL, C0 = self.slot, self.cst
        for i in range(k):
            h = self.hs[i]
            g0, g1 = self.fl[i]
            if self.h_literal:
                q = self.fn2[i]
                # first operand bypassed: the phase-1 table depends on the second
                self._add(-h, SL, q[0], q[1])
                self._add(-h, SL, -q[0], -q[1])
                # second operand bypassed: it depends on the first
                self._add(-h, -SL, q[0], q[2])
                self._add(-h, -SL, -q[0], -q[2])
            for idx, (j, l) in enumerate(self.pairs[i]):
                s_ = self.sel[i][idx]
                if self.input_bypass_zero:
                    if j < n:
                        self._add(-h, SL, -s_, -C0)
                    if l < n:
                        self._add(-h, -SL, -s_, -C0)
                if self.w is not None:
                    if j < n:
                        self._add(-s_, g0, self.w[i][j])
                    if l < n:
                        self._add(-s_, g1, self.w[i][l])
        if self.w is not None:
            for t in range(n):
                col = [self.w[i][t] for i in range(k)] + [self.M[t]]
                for comb in itertools.combinations(col, self.c_fanout + 1):
                    self._add(*[-x for x in comb])

    def cube(self, h, slot):
        """Unit clauses: gate h is the bypassed gate, operand `slot` of it."""
        if not (0 <= h < self.k) or slot not in (0, 1):
            raise ValueError("no such cube")
        return [[self.hs[h]], [self.slot if slot else -self.slot]]

    def assignment(self, dec):
        val = cb.CaseB.assignment(self, dec)
        if self.w is not None:
            for i, g in enumerate(dec["gates"]):
                for t in range(self.n):
                    val[self.w[i][t]] = any(
                        g["pair"][e] == t and not g["flip"][e] for e in (0, 1))
        return val
