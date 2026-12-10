# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Case-B two-phase SAT encoder for offset-count functions.

See THEORY-SUM6-CASEB-2026-12-10.md. F(n, c) is the binary value of
c + (number of ones among n bits), least significant bit first, on m bits.

Case B shape of a circuit C for F(n + 1, 0) with input x: x is read by
exactly two gates, g = an AND-type gate of (x, a) that is a constant c0 at
x = 0 and equals a at x = 1, and g' = x XOR b (up to negation); g is read by
exactly one gate h. Then
  phase 0 (x = 1): D = C without g and g' (h reads a, the readers of g' read
           b) computes F(n, 1);
  phase 1 (x = 0): the same D with h's operand a replaced by the constant c0
           and the edges that came from g' complemented computes F(n, 0).
Conversely every such D lifts to a circuit for F(n + 1, 0) with at most two
more gates. This module encodes "such a D with exactly k gates exists".

It is written to stand alone (it shares no code with extcore.py), so the two
encoders can be compared. Circuit format: inputs are nodes 0..n-1, gate i is
node n + i; a gate [a, b, f] computes f[2 * v(a) + v(b)]; an output
[node, neg] is v(node) XOR neg.

Only the standard library is needed to build the CNF; PySAT is used by the
job to solve it.
"""
import itertools

XOR = [0, 1, 1, 0]
AND = [0, 0, 0, 1]
OR = [0, 1, 1, 1]
XNOR = [1, 0, 0, 1]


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


def phase1_entry(f, flip, a, b, bypass, c0):
    """Entry [a, b] of a gate's phase-1 function table.

    A flagged operand is complemented; with bypass = 0 (1) the first
    (second) operand is replaced by the constant c0; bypass = None for every
    gate except h.
    """
    a2 = a ^ flip[0]
    b2 = b ^ flip[1]
    if bypass == 0:
        a2 = c0
    elif bypass == 1:
        b2 = c0
    return f[2 * a2 + b2]


def node_values(dec, bits, phase):
    """Values of all nodes of a decoded D in the given phase."""
    val = list(bits)
    for i, g in enumerate(dec["gates"]):
        j, l = g["pair"]
        if phase:
            byp = dec["slot"] if i == dec["h"] else None
            val.append(phase1_entry(g["f"], g["flip"], val[j], val[l], byp,
                                    dec["c0"]))
        else:
            val.append(g["f"][2 * val[j] + val[l]])
    return val


def eval_phase(dec, bits, phase):
    val = node_values(dec, bits, phase)
    return [val[o["node"]] ^ o["neg"] ^ (o["flip"] & phase) for o in dec["outs"]]


def phases_ok(dec, c1, c2):
    """Direct check of a decoded D: phase 0 gives F(n,c1), phase 1 F(n,c2)."""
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


def leaf_report(dec):
    """Leaf statistics of a decoded D, ignoring gate h: the largest number
    of gates reading one input, and whether every gate that reads an input
    is XOR."""
    n = dec["n"]
    count = [0] * n
    all_xor = True
    for i, g in enumerate(dec["gates"]):
        if i == dec["h"]:
            continue
        for s in g["pair"]:
            if s < n:
                count[s] += 1
                if list(g["f"]) != XOR:
                    all_xor = False
    return {"max_leaf_fanout": max(count) if count else 0, "leaf_all_xor": all_xor}


def lift(dec):
    """Circuit on n + 1 inputs (new input x = node n) for a decoded D.

    One gate s XNOR x per flip source s (equal to s at x = 1 and to NOT s at
    x = 0); flagged edges and outputs read it instead of s. One gate g on
    (a, x) in front of h's bypassed operand a, with table [c0, 0, c0, 1]:
    it equals a at x = 1 and c0 at x = 0.
    """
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
        gx[s] = emit(s, x, XNOR)
    for i, g in enumerate(dec["gates"]):
        j, l = g["pair"]
        a = gx[j] if g["flip"][0] else new[j]
        b = gx[l] if g["flip"][1] else new[l]
        if i == dec["h"]:
            c0 = dec["c0"]
            if dec["slot"] == 0:
                a = emit(new[j], x, [c0, 0, c0, 1])
            else:
                b = emit(new[l], x, [c0, 0, c0, 1])
        new[n + i] = emit(a, b, g["f"])
        if n + i in sources:
            gx[n + i] = emit(new[n + i], x, XNOR)
    outs = [[gx[o["node"]] if o["flip"] else new[o["node"]], o["neg"]]
            for o in dec["outs"]]
    return {"n": n + 1, "gates": gates, "outs": outs, "sources": sorted(sources)}


class CaseB(object):
    """CNF for: an exactly-k-gate circuit D on n inputs and m outputs that
    computes F(n, c1) as it is (phase 0) and F(n, c2) in phase 1, where one
    gate h has one operand replaced by a constant and the flagged edges and
    outputs are complemented; flagged edges leave at most max_sources
    signals.

    Restrictions that lose no Case B circuit (THEORY-SUM6-CASEB-2026-12-10.md,
    section 4): normalised non-degenerate gates (f(0,0) = 0, not constant,
    not a copy of one operand), no gate reads one signal twice, every gate is
    read or is an output (all_used), the first gate reads inputs 0 and 1
    (first_pair; the targets are symmetric), consecutive gates where the
    second does not read the first have non-decreasing operand pairs (colex),
    and the bypassed operand of h carries no flip flag.

    Optional restrictions, valid only when phase 1 without h is an OPTIMAL
    circuit all of whose one-input restrictions need exactly two gates fewer
    (section 3 of the theory file; true for n = 5, k = 12, m = 3):
      leaf_xor     every gate other than h that reads an input is XOR;
      leaf_fanout  every input is read by at most that many gates other
                   than h.
    """

    def __init__(self, n, k, m, c1=1, c2=0, first_pair=True, colex=True,
                 all_used=True, max_sources=1, leaf_xor=False,
                 leaf_fanout=None):
        if n + max(c1, c2) >= (1 << m):
            raise ValueError("targets do not fit in m bits")
        if first_pair and n < 2:
            raise ValueError("first_pair needs n >= 2")
        if k < 1:
            raise ValueError("need at least one gate")
        self.n, self.k, self.m, self.c1, self.c2 = n, k, m, c1, c2
        self.max_sources = max_sources
        self.leaf_xor = leaf_xor
        self.leaf_fanout = leaf_fanout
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
        self.hs = [self._v() for _ in range(k)]     # gate i is h
        self.slot = self._v()                       # true: h's second operand
        self.cst = self._v()                        # the constant c0
        self.u = None
        if leaf_fanout is not None:
            self.u = [[self._v() for _ in range(n)] for _ in range(k)]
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
        SL, C0 = self.slot, self.cst
        for i in range(k):
            sv = self.sel[i]
            self._add(*sv)
            self._amo(sv)
            f1, f2, f3 = self.fn[i][1], self.fn[i][2], self.fn[i][3]
            self._add(f1, f2, f3)       # not constant 0
            self._add(f1, -f2, -f3)     # not the first operand
            self._add(-f1, f2, -f3)     # not the second operand
            g0, g1 = self.fl[i]
            h = self.hs[i]
            # the bypassed operand of h carries no flip flag
            self._add(-h, SL, -g0)
            self._add(-h, -SL, -g1)
            # phase-1 function table fn2 of gate i
            for a in (0, 1):
                for b in (0, 1):
                    dst = self.fn2[i][2 * a + b]
                    # not h: fn2[a, b] = fn[a ^ fl0, b ^ fl1]
                    for p in (0, 1):
                        ncp = -g0 if p else g0
                        for q in (0, 1):
                            ncq = -g1 if q else g1
                            src = self.fnlit(i, 2 * (a ^ p) + (b ^ q))
                            self._add(h, ncp, ncq, -dst, src)
                            self._add(h, ncp, ncq, dst, -src)
                    for c in (0, 1):
                        ncc = -C0 if c else C0
                        # h, first operand bypassed: fn2[a, b] = fn[c0, b ^ fl1]
                        for q in (0, 1):
                            ncq = -g1 if q else g1
                            src = self.fnlit(i, 2 * c + (b ^ q))
                            self._add(-h, SL, ncc, ncq, -dst, src)
                            self._add(-h, SL, ncc, ncq, dst, -src)
                        # h, second operand bypassed: fn2[a, b] = fn[a ^ fl0, c0]
                        for p in (0, 1):
                            ncp = -g0 if p else g0
                            src = self.fnlit(i, 2 * (a ^ p) + c)
                            self._add(-h, -SL, ncc, ncp, -dst, src)
                            self._add(-h, -SL, ncc, ncp, dst, -src)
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
                if self.leaf_xor and j < n:
                    # a gate other than h that reads an input is XOR
                    self._add(-s_, h, f1)
                    self._add(-s_, h, f2)
                    self._add(-s_, h, -f3)
                if self.u is not None:
                    for t in (j, l):
                        if t < n:
                            self._add(-s_, h, self.u[i][t])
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
        self._add(*self.hs)             # exactly one gate is h
        self._amo(self.hs)
        if self.u is not None:
            for t in range(n):
                col = [self.u[i][t] for i in range(k)]
                for comb in itertools.combinations(col, self.leaf_fanout + 1):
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
        h = [i for i, v in enumerate(self.hs) if v in pos][0]
        return {"n": self.n, "gates": gates, "outs": outs, "h": h,
                "slot": 1 if self.slot in pos else 0,
                "c0": 1 if self.cst in pos else 0}

    def assignment(self, dec):
        """Full variable assignment for a decoded-format D (for tests)."""
        val = {self.T: True}
        n = self.n
        h, slot, c0 = dec["h"], dec["slot"], dec["c0"]
        for i, g in enumerate(dec["gates"]):
            idx = self.pairs[i].index(tuple(g["pair"]))
            for x, v in enumerate(self.sel[i]):
                val[v] = (x == idx)
            for b in (1, 2, 3):
                val[self.fn[i][b]] = bool(g["f"][b])
            val[self.fl[i][0]] = bool(g["flip"][0])
            val[self.fl[i][1]] = bool(g["flip"][1])
            byp = slot if i == h else None
            for a in (0, 1):
                for b in (0, 1):
                    val[self.fn2[i][2 * a + b]] = bool(
                        phase1_entry(g["f"], g["flip"], a, b, byp, c0))
            val[self.hs[i]] = (i == h)
            if self.u is not None:
                for t in range(n):
                    val[self.u[i][t]] = (t in g["pair"]) and i != h
        val[self.slot] = bool(slot)
        val[self.cst] = bool(c0)
        for r in range(self.R):
            bits = [(r >> s) & 1 for s in range(n)]
            for phase in (0, 1):
                vals = node_values(dec, bits, phase)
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
