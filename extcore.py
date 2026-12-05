# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Two-phase ("extension") SAT encoder for offset-count functions.

See THEORY-F51-EXT.md. F(n, c) is the binary value of c + (number of ones
among n bits), least significant bit first, on m output bits.

Lemma E (THEORY-F51-EXT.md): if size(F(n-1, c)) >= s - 2,
size(F(n-1, c+1)) >= s - 2 and size(F(n, c)) >= s, then every s-gate circuit
for F(n, c) has an input x read by exactly two gates, both of the form
x XOR a, x XOR b (up to negation) with a != b. Setting x = 0 and deleting
those two gates leaves an (s-2)-gate circuit C' for F(n-1, c); the edges and
outputs that read the deleted gates read a or b instead, and complementing
exactly those edges (x = 1) makes C' compute F(n-1, c+1).

So "F(n, c) has a circuit of s gates" is equivalent to "some (s-2)-gate
circuit C' on n-1 inputs computes F(n-1, c), and with the edges leaving at
most two of its signals complemented computes F(n-1, c+1)". This module
encodes the second question. A model is decoded and lifted back to a
circuit on n inputs (the new input x is node n-1+1 = index n of the lifted
circuit) that is checked on every row by plain evaluation.

Circuit format (as in job_f51.py): inputs are nodes 0..n-1, gate i is node
n + i; a gate [a, b, f] computes f[2 * v(a) + v(b)]; an output [node, neg]
is v(node) XOR neg.

Only the standard library is needed to build the CNF; PySAT is used by the
job to solve it.
"""
import itertools

XOR = [0, 1, 1, 0]
AND = [0, 0, 0, 1]
OR = [0, 1, 1, 1]


def pairs_for(n, i):
    """Operand pairs (j, l), j < l, available to gate i (node n + i).

    Sorted by (l, j), so pairs_for(n, i) is a prefix of pairs_for(n, i + 1)
    and (0, 1) is always first.
    """
    s = n + i
    return sorted(((j, l) for l in range(s) for j in range(l)),
                  key=lambda p: (p[1], p[0]))


def offset_value(n, c, r):
    return bin(r & ((1 << n) - 1)).count("1") + c


def target_bits(n, c, m, r):
    v = offset_value(n, c, r)
    if v >= (1 << m):
        raise ValueError("value %d does not fit in %d bits" % (v, m))
    return [(v >> t) & 1 for t in range(m)]


def evaluate(circ, bits):
    val = list(bits)
    for a, b, f in circ["gates"]:
        val.append(f[2 * val[a] + val[b]])
    return [val[node] ^ neg for node, neg in circ["outs"]]


def computes_offset(circ, k, c):
    """True iff circ (k inputs) outputs c + popcount on every row."""
    for r in range(1 << k):
        bits = [(r >> i) & 1 for i in range(k)]
        out = evaluate(circ, bits)
        if sum(b << i for i, b in enumerate(out)) != offset_value(k, c, r):
            return False
    return True


class Ext(object):
    """CNF for: an exactly-k-gate circuit C' on n inputs and m outputs that
    computes F(n, c1) as it is (phase 0) and F(n, c2) when the flagged edges
    and outputs are complemented (phase 1); flagged edges leave at most
    max_sources distinct signals.

    Sound restrictions (each holds for C' in Lemma E, see THEORY-F51-EXT.md):
    normalised non-degenerate gates (f(0,0) = 0, not constant, not a copy of
    one operand), no gate reads one signal twice, every gate is read or is an
    output (all_used), the first gate reads inputs 0 and 1 (first_pair; the
    targets are symmetric), and consecutive gates where the second does not
    read the first have non-decreasing operand pairs (colex).
    """

    def __init__(self, n, k, m, c1, c2, first_pair=True, colex=True,
                 all_used=True, max_sources=2):
        if n + max(c1, c2) >= (1 << m):
            raise ValueError("targets do not fit in m bits")
        if first_pair and n < 2:
            raise ValueError("first_pair needs n >= 2")
        self.n, self.k, self.m, self.c1, self.c2 = n, k, m, c1, c2
        self.max_sources = max_sources
        self.nv = 0
        self.clauses = []
        self.T = self._v()
        self.clauses.append([self.T])
        self.R = 1 << n
        S = n + k
        self.pairs = [pairs_for(n, i) for i in range(k)]
        self.sel = [[self._v() for _ in self.pairs[i]] for i in range(k)]
        self.fn = [[None] + [self._v() for _ in range(3)] for _ in range(k)]
        self.fn2 = [[self._v() for _ in range(4)] for _ in range(k)]
        self.fl = [[self._v(), self._v()] for _ in range(k)]
        self.val = [[[self._v() for _ in range(self.R)] for _ in range(k)]
                    for _ in range(2)]
        self.outsel = [[self._v() for _ in range(S)] for _ in range(m)]
        self.pol = [self._v() for _ in range(m)]
        self.flo = [self._v() for _ in range(m)]
        self.M = [self._v() for _ in range(S)]
        self._build(first_pair, colex, all_used)

    # -- helpers -----------------------------------------------------------
    def _v(self):
        self.nv += 1
        return self.nv

    def _add(self, *lits):
        """Add a clause; literals T / -T are the constants true / false."""
        T = self.T
        if T in lits:
            return
        cl = [x for x in lits if x != -T]
        if not cl:
            self.clauses.append([-T])
            return
        self.clauses.append(cl)

    def _amo(self, vs):
        for a, b in itertools.combinations(vs, 2):
            self._add(-a, -b)

    def lit(self, phase, s, r):
        """Literal for the value of signal s on row r in the given phase."""
        if s < self.n:
            return self.T if (r >> s) & 1 else -self.T
        return self.val[phase][s - self.n][r]

    def fnlit(self, i, idx):
        """Phase-0 function bit f[idx] of gate i; f[0] is the constant 0."""
        if idx == 0:
            return -self.T
        return self.fn[i][idx]

    # -- clauses -----------------------------------------------------------
    def _build(self, first_pair, colex, all_used):
        n, k, m, R = self.n, self.k, self.m, self.R
        S = n + k
        for i in range(k):
            sv = self.sel[i]
            self._add(*sv)
            self._amo(sv)
            f1, f2, f3 = self.fn[i][1], self.fn[i][2], self.fn[i][3]
            self._add(f1, f2, f3)       # not constant 0
            self._add(f1, -f2, -f3)     # not the first operand
            self._add(-f1, f2, -f3)     # not the second operand
            g0, g1 = self.fl[i]
            # phase-1 function: fn2[a,b] = fn[a ^ fl0, b ^ fl1]
            for p in (0, 1):
                ncp = -g0 if p else g0
                for q in (0, 1):
                    ncq = -g1 if q else g1
                    for a in (0, 1):
                        for b in (0, 1):
                            dst = self.fn2[i][2 * a + b]
                            src = self.fnlit(i, 2 * (a ^ p) + (b ^ q))
                            self._add(ncp, ncq, -dst, src)
                            self._add(ncp, ncq, dst, -src)
            for idx, (j, l) in enumerate(self.pairs[i]):
                s_ = sv[idx]
                self._add(-s_, -g0, self.M[j])
                self._add(-s_, -g1, self.M[l])
                for phase in (0, 1):
                    for r in range(R):
                        A = self.lit(phase, j, r)
                        B = self.lit(phase, l, r)
                        G = self.val[phase][i][r]
                        for a in (0, 1):
                            na = A if a == 0 else -A
                            for b in (0, 1):
                                nb = B if b == 0 else -B
                                if phase == 0:
                                    F = self.fnlit(i, 2 * a + b)
                                else:
                                    F = self.fn2[i][2 * a + b]
                                self._add(-s_, na, nb, -G, F)
                                self._add(-s_, na, nb, G, -F)
        for t in range(m):
            os_ = self.outsel[t]
            self._add(*os_)
            self._amo(os_)
            Pl, Fo = self.pol[t], self.flo[t]
            for s in range(S):
                o = os_[s]
                self._add(-o, -Fo, self.M[s])
                for r in range(R):
                    t1 = target_bits(n, self.c1, m, r)[t]
                    t2 = target_bits(n, self.c2, m, r)[t]
                    V = self.lit(0, s, r)
                    V2 = self.lit(1, s, r)
                    if t1:
                        self._add(-o, V, Pl)
                        self._add(-o, -V, -Pl)
                    else:
                        self._add(-o, -V, Pl)
                        self._add(-o, V, -Pl)
                    for v in (0, 1):
                        for p in (0, 1):
                            for f in (0, 1):
                                if v ^ p ^ f != t2:
                                    self._add(-o,
                                              V2 if v == 0 else -V2,
                                              Pl if p == 0 else -Pl,
                                              Fo if f == 0 else -Fo)
        for comb in itertools.combinations(self.M, self.max_sources + 1):
            self._add(*[-x for x in comb])
        if all_used:
            for i in range(k):
                s = n + i
                cl = [self.outsel[t][s] for t in range(m)]
                for i2 in range(i + 1, k):
                    for idx, pr in enumerate(self.pairs[i2]):
                        if s in pr:
                            cl.append(self.sel[i2][idx])
                self._add(*cl)
        if first_pair and k > 0:
            self._add(self.sel[0][0])          # pairs_for(n, 0)[0] == (0, 1)
        if colex:
            for i in range(k - 1):
                # q < p are exactly the pairs of gate i+1 that precede p and
                # do not contain gate i (the prefix property of pairs_for).
                L = len(self.pairs[i])
                for p in range(L):
                    for q in range(p):
                        self._add(-self.sel[i][p], -self.sel[i + 1][q])

    # -- models ------------------------------------------------------------
    def decode(self, model):
        pos = set(x for x in model if x > 0)
        gates = []
        for i in range(self.k):
            idx = [x for x, v in enumerate(self.sel[i]) if v in pos][0]
            j, l = self.pairs[i][idx]
            f = [0] + [1 if self.fn[i][b] in pos else 0 for b in (1, 2, 3)]
            gates.append({"pair": [j, l], "f": f,
                          "flip": [1 if self.fl[i][0] in pos else 0,
                                   1 if self.fl[i][1] in pos else 0]})
        outs = []
        for t in range(self.m):
            s = [x for x, v in enumerate(self.outsel[t]) if v in pos][0]
            outs.append({"node": s, "neg": 1 if self.pol[t] in pos else 0,
                         "flip": 1 if self.flo[t] in pos else 0})
        return {"n": self.n, "gates": gates, "outs": outs}

    def assignment(self, dec):
        """Full variable assignment for a decoded-format C' (for tests)."""
        val = {self.T: True}
        n = self.n
        for i, g in enumerate(dec["gates"]):
            idx = self.pairs[i].index(tuple(g["pair"]))
            for x, v in enumerate(self.sel[i]):
                val[v] = (x == idx)
            for b in (1, 2, 3):
                val[self.fn[i][b]] = bool(g["f"][b])
            val[self.fl[i][0]] = bool(g["flip"][0])
            val[self.fl[i][1]] = bool(g["flip"][1])
            for a in (0, 1):
                for b in (0, 1):
                    val[self.fn2[i][2 * a + b]] = bool(
                        g["f"][2 * (a ^ g["flip"][0]) + (b ^ g["flip"][1])])
        for r in range(self.R):
            bits = [(r >> s) & 1 for s in range(n)]
            for phase in (0, 1):
                vals = list(bits)
                for g in dec["gates"]:
                    j, l = g["pair"]
                    a = vals[j] ^ (g["flip"][0] & phase)
                    b = vals[l] ^ (g["flip"][1] & phase)
                    vals.append(g["f"][2 * a + b])
                for i in range(self.k):
                    val[self.val[phase][i][r]] = bool(vals[n + i])
        for t, o in enumerate(dec["outs"]):
            for s, v in enumerate(self.outsel[t]):
                val[v] = (s == o["node"])
            val[self.pol[t]] = bool(o["neg"])
            val[self.flo[t]] = bool(o["flip"])
        src = set(flip_sources(dec))
        for s, v in enumerate(self.M):
            val[v] = s in src
        return val

    def unsatisfied(self, val):
        return [cl for cl in self.clauses
                if not any(val[x] if x > 0 else not val[-x] for x in cl)]

    def dimacs(self):
        lines = ["p cnf %d %d" % (self.nv, len(self.clauses))]
        lines.extend(" ".join(map(str, cl)) + " 0" for cl in self.clauses)
        return "\n".join(lines) + "\n"


def eval_phase(dec, bits, phase):
    val = list(bits)
    for g in dec["gates"]:
        j, l = g["pair"]
        a = val[j] ^ (g["flip"][0] & phase)
        b = val[l] ^ (g["flip"][1] & phase)
        val.append(g["f"][2 * a + b])
    return [val[o["node"]] ^ o["neg"] ^ (o["flip"] & phase) for o in dec["outs"]]


def phases_ok(dec, c1, c2):
    """Direct check of a decoded C': phase 0 gives F(n,c1), phase 1 F(n,c2)."""
    n = dec["n"]
    for r in range(1 << n):
        bits = [(r >> i) & 1 for i in range(n)]
        for phase, c in ((0, c1), (1, c2)):
            out = eval_phase(dec, bits, phase)
            if sum(b << t for t, b in enumerate(out)) != offset_value(n, c, r):
                return False
    return True


def flip_sources(dec):
    src = set()
    for g in dec["gates"]:
        for e in (0, 1):
            if g["flip"][e]:
                src.add(g["pair"][e])
    for o in dec["outs"]:
        if o["flip"]:
            src.add(o["node"])
    return sorted(src)


def lift(dec):
    """Circuit on n + 1 inputs (new input x = node n): one gate s XOR x per
    flip source s, flagged edges and outputs read that gate instead of s."""
    n = dec["n"]
    sources = set(flip_sources(dec))
    x = n
    new = dict((s, s) for s in range(n))
    gx = {}
    gates = []

    def emit(a, b, f):
        idx = n + 1 + len(gates)
        gates.append([a, b, list(f)])
        return idx

    for s in sorted(t for t in sources if t < n):
        gx[s] = emit(s, x, XOR)
    for i, g in enumerate(dec["gates"]):
        j, l = g["pair"]
        a = gx[j] if g["flip"][0] else new[j]
        b = gx[l] if g["flip"][1] else new[l]
        new[n + i] = emit(a, b, g["f"])
        if n + i in sources:
            gx[n + i] = emit(new[n + i], x, XOR)
    outs = [[gx[o["node"]] if o["flip"] else new[o["node"]], o["neg"]]
            for o in dec["outs"]]
    return {"n": n + 1, "gates": gates, "outs": outs, "sources": sorted(sources)}
