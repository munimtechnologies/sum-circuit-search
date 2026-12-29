# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""P-cut: the rules P1-P5 of Corollary P12 as extra clauses for the two open
families of 14-gate SUM_6 circuits (standard library only).

Corollary P12 (NOTE-T12-2026-12-29.md; hand proof, AI-reviewed only): in a
14-gate circuit that counts six bits, every XOR-type gate g on two inputs
x, y obeys P1-P5 (see indep_check.p_violations for the five rules).

The families do not encode the 14-gate circuit itself but a 12-gate circuit
on five inputs plus flip flags, which extcore.lift (family "ext": Case A,
U2*) or casebcore.lift (family "cb": Case B, CaseBX) turns into the 14-gate
circuit. PCut(e, family) writes clauses over the encoder's own variables
plus new auxiliary variables numbered above e.nv, and they say exactly:
"the lifted circuit obeys P1-P5". So they remove no member whose lift obeys
P1-P5, and by Corollary P12 every member's lift does. Test test_pcut.py
checks the equivalence on random circuits against indep_check.p_violations
(an independent reading of the rules on the lifted circuit).

The XOR-type gates on two inputs of a lifted circuit are:
  type C  a gate i of the small circuit on inputs (j, l), both edges without
          a flip flag, table XOR (and, in Case B, i is not the gate h whose
          operand is bypassed);
  type L  the lift gate s XOR x (Case A) or s XNOR x (Case B) for an input s
          that is a flip source.
The auxiliary variables are only forced upward (event -> aux), and every
constraint uses them negatively, so they add no freedom.
"""


class PCut(object):
    def __init__(self, e, family):
        if family not in ("ext", "cb"):
            raise ValueError("family must be 'ext' or 'cb'")
        self.e = e
        self.cb = family == "cb"
        self.base_nv = e.nv
        self.nv = e.nv
        self.clauses = []
        self.X = [self._v() for _ in range(e.k)]   # gate i is a type-C gate
        self.rd0 = {}   # (node N >= n, gate i2): i2 reads N with no flip flag
        self.rdF = {}   # (input s, gate i2): i2 reads s with a flip flag
        self.Z = {}     # (input y, node t, phi): an XOR gate (not h) reads y
        #                 without flag and t with flag phi
        self._build()

    def _v(self):
        self.nv += 1
        return self.nv

    def _aux(self, table, key):
        if key not in table:
            table[key] = self._v()
        return table[key]

    def _slot_is(self, pos):
        """Literal for 'h's bypassed operand is position pos' (Case B)."""
        return self.e.slot if pos == 1 else -self.e.slot

    def _build(self):
        e = self.e
        n, k, m = e.n, e.k, e.m
        cb = self.cb
        add = self.clauses.append

        def not_xor(i):          # clause part: "gate i is not XOR"
            return [-e.fn[i][1], -e.fn[i][2], e.fn[i][3]]

        # ---- definitions of the auxiliary variables ----------------------
        for i in range(k):
            for idx, (j, l) in enumerate(e.pairs[i]):
                if l < n:
                    cl = [-e.sel[i][idx], e.fl[i][0], e.fl[i][1]] + not_xor(i)
                    if cb:
                        cl.append(e.hs[i])
                    add(cl + [self.X[i]])
        for i2 in range(k):
            for idx, pr in enumerate(e.pairs[i2]):
                s_ = e.sel[i2][idx]
                for pos in (0, 1):
                    t = pr[pos]
                    if t >= n:
                        add([-s_, e.fl[i2][pos], self._aux(self.rd0, (t, i2))])
                    else:
                        add([-s_, -e.fl[i2][pos], self._aux(self.rdF, (t, i2))])
                for pos in (0, 1):
                    y, t = pr[pos], pr[1 - pos]
                    if y >= n:
                        continue
                    for phi in (0, 1):
                        z = self._aux(self.Z, (y, t, phi))
                        cl = [-s_, e.fl[i2][pos],
                              -e.fl[i2][1 - pos] if phi else e.fl[i2][1 - pos]]
                        cl += not_xor(i2)
                        if cb:
                            cl.append(e.hs[i2])
                        add(cl + [z])

        # ---- type C: gate i on inputs (j, l) -----------------------------
        S = n + k
        for i in range(k):
            N = n + i
            Xi = self.X[i]
            for t in range(m):                                   # P1: no output
                add([-Xi, -e.outsel[t][N], e.flo[t]])
            rds = [self.rd0[(N, i2)] for i2 in range(i + 1, k) if (N, i2) in self.rd0]
            rds.append(e.M[N])
            for a in range(len(rds)):                            # P1: <= 1 reader
                for b in range(a + 1, len(rds)):
                    add([-Xi, -rds[a], -rds[b]])
            for i2 in range(i + 1, k):                           # P2
                for idx2, pr in enumerate(e.pairs[i2]):
                    for pos in (0, 1):
                        if pr[pos] != N:
                            continue
                        s2 = e.sel[i2][idx2]
                        fl = e.fl[i2][pos]
                        condf = e.fn[i2][1] if pos == 0 else e.fn[i2][2]
                        if not cb:
                            add([-Xi, -s2, fl, condf])
                        else:
                            L = self._slot_is(pos)
                            add([-Xi, -s2, fl, -e.hs[i2], -L, e.cst])
                            add([-Xi, -s2, fl, e.hs[i2], condf])
                            add([-Xi, -s2, fl, L, condf])
            for idx, (j, l) in enumerate(e.pairs[i]):
                if l >= n:
                    continue
                si = e.sel[i][idx]
                for i2 in range(k):                              # P3
                    if i2 == i:
                        continue
                    assert e.pairs[i2][idx] == (j, l)
                    cl = [-Xi, -si, -e.sel[i2][idx], e.fl[i2][0], e.fl[i2][1]]
                    if cb:
                        cl.append(e.hs[i2])
                    add(cl)
                if not cb:                                       # P4 with t = x
                    add([-Xi, -si, -e.M[j], -e.M[l]])
                for t in range(S):                               # P4
                    if t in (j, l):
                        continue
                    for phi in (0, 1):
                        a = self.Z.get((j, t, phi))
                        b = self.Z.get((l, t, phi))
                        if a is not None and b is not None:
                            add([-Xi, -si, -a, -b])
                for i2 in range(i + 1, k):                       # P5
                    for idx2, pr in enumerate(e.pairs[i2]):
                        for pos in (0, 1):
                            if pr[pos] != N or pr[1 - pos] not in (j, l):
                                continue
                            cl = [-Xi, -si, -e.sel[i2][idx2], e.fl[i2][pos],
                                  e.fl[i2][1 - pos]]
                            if cb:
                                cl.append(e.hs[i2])
                            add(cl)

        # ---- type L: the lift gate on (s, x) for an input source s -------
        for s in range(n):
            for t in range(m):                                   # P1: no output
                add([-e.outsel[t][s], -e.flo[t]])
            rds = [self.rdF[(s, i2)] for i2 in range(k) if (s, i2) in self.rdF]
            for a in range(len(rds)):                            # P1: <= 1 reader
                for b in range(a + 1, len(rds)):
                    add([-rds[a], -rds[b]])
            for i2 in range(k):
                for idx2, pr in enumerate(e.pairs[i2]):
                    for pos in (0, 1):
                        if pr[pos] != s:
                            continue
                        s2 = e.sel[i2][idx2]
                        fl = e.fl[i2][pos]
                        f1, f2, f3 = e.fn[i2][1], e.fn[i2][2], e.fn[i2][3]
                        if not cb:                               # P2, value 0
                            add([-s2, -fl, f1 if pos == 0 else f2])
                        else:                                    # P2, value 1
                            u = f2 if pos == 0 else f1
                            add([-s2, -fl, u, f3])
                            add([-s2, -fl, -u, -f3])
                            # P3: g = (s, x) of h's bypassed operand
                            add([-e.hs[i2], -s2, -self._slot_is(pos), -e.M[s]])
            if not cb:                                           # P4
                for t in range(S):
                    if t == s:
                        continue
                    z = self.Z.get((s, t, 0))
                    if z is not None:
                        add([-e.M[s], -e.M[t], -z])

    # -- tests ---------------------------------------------------------------
    def assignment(self, dec):
        """Values of the auxiliary variables for a decoded member (the
        smallest values the definitions allow)."""
        e = self.e
        n = e.n
        h = dec.get("h") if self.cb else None
        val = {}
        for v in self.X:
            val[v] = False
        for table in (self.rd0, self.rdF, self.Z):
            for v in table.values():
                val[v] = False
        for i, g in enumerate(dec["gates"]):
            j, l = g["pair"]
            fx = list(g["f"]) == [0, 1, 1, 0]
            if l < n and not g["flip"][0] and not g["flip"][1] and fx and i != h:
                val[self.X[i]] = True
            for pos in (0, 1):
                t = g["pair"][pos]
                if t >= n and not g["flip"][pos]:
                    val[self.rd0[(t, i)]] = True
                if t < n and g["flip"][pos]:
                    val[self.rdF[(t, i)]] = True
            if fx and i != h:
                for pos in (0, 1):
                    y, t = g["pair"][pos], g["pair"][1 - pos]
                    if y < n and not g["flip"][pos]:
                        val[self.Z[(y, t, g["flip"][1 - pos])]] = True
        return val

    def unsatisfied(self, val):
        return [cl for cl in self.clauses
                if not any(val[x] if x > 0 else not val[-x] for x in cl)]
