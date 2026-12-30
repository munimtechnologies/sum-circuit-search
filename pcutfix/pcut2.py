# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""P-cut version 2: the rules P1-P5 as extra clauses for the two open
families of 14-gate SUM_6 circuits, for the wider gate class of Corollary
P12-E (standard library only).

pcut.py (job pcut-v1) applies P1-P5 to every XOR-type gate on two inputs.
PCut2(e, family, cls="E") applies them to every gate on two inputs with
f(0,0) = f(1,1) that is not constant (indep_check2.is_e_type). With
cls="XOR" it writes exactly the clauses of pcut.PCut (test_pcut2 checks
this clause for clause).

Why the wider class is sound (hand argument, AI-reviewed only; the counting
step is machine-checked by lemma_p_check.py on random circuits): identify the
two inputs x = y of a 14-gate SUM_6 circuit. The result computes
T = 2y + x0 + x1 + x2 + x3, whose size is 12 (tcert-v1). A gate g on x, y with
f(0,0) = f(1,1) becomes a constant; every rule P1-P4 broken at g makes at
least three gates removable (g plus two more), giving an 11-gate circuit for
T, which is impossible. P5 and "exactly one reader" use size(SUM_6) >= 14 as
in pcut-v1.

The class-E gates on two inputs of a lifted circuit are:
  type C  a small-circuit gate on inputs (j, l), both edges without a flip
          flag, not Case B's h. In the families' normal form (f(0,0) = 0) it
          is in the class exactly when f3 = 0 and (f1 or f2): the tables
          0110 (XOR), 0100 and 0010. Its diagonal value is 0, as for XOR, so
          P2's clauses are unchanged; only the definition of X[i] changes.
  type L  the lift gates s XOR x / s XNOR x (XOR-type by construction),
          treated exactly as in pcut.py.
  type G  (new in pcut2test-v2; Case B only) the bypass gate in front of h's
          bypassed operand a, when a is an input. casebcore.lift gives it the
          table [c0, 0, c0, 1] on (a, x). For c0 = 1 that is 1011 (a OR NOT x):
          f(0,0) = f(1,1) = 1, so it is class E with diagonal value 1. (For
          c0 = 0 it is 0001, outside the class; in XOR mode it is never in
          the class, so pcut-v1 is unaffected.) pcut2test-v1 failed because
          the checker applied P1-P5 to it and the clauses did not: the
          encoder was weaker than the checker, never stronger.
          Its rules: P1 holds by construction (h is its only reader; it is
          never an output). P3 (no other gate reads a and x; only the lift
          gate a XNOR x could) is already written in the type-L block for
          every c0. P5 cannot break (h's other operand is a different input
          or a lift gate, never a or x). New clauses: P2 (h is not constant
          in its other operand when G = 1) and P4 (no XOR gate other than h
          reads a and a flip source t without flags, since t XNOR x reads
          {x, t}).

The auxiliary variables are only forced upward (event -> aux), and every
constraint uses them negatively, so they add no freedom.
"""


class PCut2(object):
    def __init__(self, e, family, cls="E"):
        if family not in ("ext", "cb"):
            raise ValueError("family must be 'ext' or 'cb'")
        if cls not in ("E", "XOR"):
            raise ValueError("cls must be 'E' or 'XOR'")
        self.e = e
        self.cb = family == "cb"
        self.cls = cls
        self.base_nv = e.nv
        self.nv = e.nv
        self.clauses = []
        self.n_type_g = 0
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
                    base = [-e.sel[i][idx], e.fl[i][0], e.fl[i][1]]
                    if self.cls == "XOR":
                        cl = base + not_xor(i)
                        if cb:
                            cl.append(e.hs[i])
                        add(cl + [self.X[i]])
                    else:
                        # class E: f3 = 0 and (f1 or f2); one clause per
                        # nonzero entry, so X[i] is forced exactly then
                        for fpos in (1, 2):
                            cl = base + [e.fn[i][3], -e.fn[i][fpos]]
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

        # ---- type G (class E, Case B only): h's bypass gate on (a, x) ----
        # Present iff gate i is h, its pair (j, l) is selected, the bypassed
        # position is pos, a = pair[pos] is an input, and c0 = 1 (table 1011,
        # value 1 when a = x). h reads G at position pos.
        if cb and self.cls == "E":
            before = len(self.clauses)
            for i in range(k):
                for idx, pr in enumerate(e.pairs[i]):
                    si = e.sel[i][idx]
                    for pos in (0, 1):
                        a = pr[pos]
                        if a >= n:
                            continue
                        G = [-e.cst, -e.hs[i], -si, -self._slot_is(pos)]
                        # P2: h's table with G = 1 at pos must not be constant
                        # in the other operand: pos 0 -> f2 != f3, pos 1 ->
                        # f1 != f3 (f0 = 0 in normal form does not enter)
                        u = e.fn[i][2] if pos == 0 else e.fn[i][1]
                        f3 = e.fn[i][3]
                        add(G + [u, f3])
                        add(G + [-u, -f3])
                        # P4: no XOR gate (not h) on {a, t} without flags for
                        # a flip source t (t XNOR x reads {x, t})
                        for t in range(S):
                            if t == a:
                                continue
                            z = self.Z.get((a, t, 0))
                            if z is not None:
                                add(G + [-e.M[t], -z])
            self.n_type_g = len(self.clauses) - before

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
            f = list(g["f"])
            fx = f == [0, 1, 1, 0]
            if self.cls == "XOR":
                fc = fx
            else:
                fc = f[3] == 0 and (f[1] == 1 or f[2] == 1)
            if l < n and not g["flip"][0] and not g["flip"][1] and fc and i != h:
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
