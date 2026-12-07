# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""A second, separately written encoder for the two-phase question of Lemma E
(THEORY-F51-EXT.md), used by job f51-cert-v1 (PLAN-F51-CERT-2026-12-07.md).

It shares no code with extcore.py and is laid out differently:
  * each gate picks its left operand j and its right operand l with two
    separate one-hot vectors (j < l enforced by binary clauses), instead of one
    one-hot vector over pairs;
  * each gate picks one of five gate TYPES (one-hot), instead of three free
    truth-table bits with exclusion clauses;
  * the value each gate SEES on its left and right edge is a variable of its
    own (per phase and row), so phase 1 complements edge values, instead of
    rewriting the gate's truth table.

The question (for n inputs, k gates, m outputs, offsets c1 -> c2): is there a
k-gate circuit C' on n inputs that computes F(n, c1) = c1 + popcount (phase 0)
and computes F(n, c2) once the flagged edges and outputs are complemented
(phase 1), where all flagged edges and outputs leave at most `max_sources`
signals? The same sound restrictions as THEORY-F51-EXT.md are applied:
non-degenerate gates with f(0,0) = 0, no gate reads one signal twice, every
gate is read or is an output, the first gate reads inputs 0 and 1, and two
consecutive gates where the second does not read the first have operand pairs
in non-decreasing (l, j) order.

Decoded circuits use extcore's format: {"n", "gates": [{"pair": [j, l],
"f": [f00, f01, f10, f11], "flip": [fa, fb]}], "outs": [{"node", "neg",
"flip"}]}; gate i is node n + i and computes f[2 * a + b].
Standard library only.
"""
import itertools

# f[2 * a + b] for the five gate types with f(0, 0) = 0 that depend on both
# operands: AND, a AND NOT b, NOT a AND b, XOR, OR.
TYPES = ((0, 0, 0, 1), (0, 0, 1, 0), (0, 1, 0, 0), (0, 1, 1, 0), (0, 1, 1, 1))


def count_value(n, c, r):
    """c + the number of ones among the n low bits of row r."""
    return c + bin(r & ((1 << n) - 1)).count("1")


def is_(x, v):
    """Literal (or bool) that is true iff x has value v."""
    if isinstance(x, bool):
        return x == bool(v)
    return x if v else -x


class Ext2(object):
    def __init__(self, n, k, m, c1, c2, max_sources=2, first_pair=True,
                 colex=True, all_used=True):
        if n + max(c1, c2) >= (1 << m):
            raise ValueError("targets do not fit in m bits")
        if n < 2 or k < 1:
            raise ValueError("need n >= 2 and k >= 1")
        self.n, self.k, self.m, self.c1, self.c2 = n, k, m, c1, c2
        self.max_sources = max_sources
        self.nv = 0
        self.clauses = []
        self.false_var = None
        R = self.R = 1 << n
        S = self.S = n + k
        self.L, self.Rt, self.ty, self.fa, self.fb = [], [], [], [], []
        for i in range(k):
            top = n + i                      # gate i reads signals 0 .. top-1
            self.L.append(dict((j, self._new()) for j in range(top - 1)))
            self.Rt.append(dict((l, self._new()) for l in range(1, top)))
            self.ty.append([self._new() for _ in TYPES])
            self.fa.append(self._new())
            self.fb.append(self._new())
        self.V, self.EA, self.EB = {}, {}, {}
        for p in (0, 1):
            for i in range(k):
                for r in range(R):
                    self.V[(p, n + i, r)] = self._new()
                    self.EA[(p, i, r)] = self._new()
                    self.EB[(p, i, r)] = self._new()
        self.O = [[self._new() for _ in range(S)] for _ in range(m)]
        self.pol = [self._new() for _ in range(m)]
        self.fo = [self._new() for _ in range(m)]
        self.src = [self._new() for _ in range(S)]
        self._build(first_pair, colex, all_used)

    # -- helpers -----------------------------------------------------------
    def _new(self):
        self.nv += 1
        return self.nv

    def _add(self, *lits):
        cl = []
        for x in lits:
            if x is True:
                return
            if x is False:
                continue
            cl.append(x)
        if not cl:                            # an empty clause: unsatisfiable
            if self.false_var is None:
                self.false_var = self._new()
                self.clauses.append([self.false_var])
            cl = [-self.false_var]
        self.clauses.append(cl)

    def _exactly_one(self, vs):
        vs = list(vs)
        self._add(*vs)
        for a, b in itertools.combinations(vs, 2):
            self._add(-a, -b)

    def _when_xor(self, conds, out, ins):
        """Clauses for: all conds true  =>  out == XOR of ins.
        conds are variables; out and ins are literals or bools."""
        for vals in itertools.product((0, 1), repeat=len(ins)):
            lits = [-c for c in conds]
            lits += [is_(x, 1 - v) for x, v in zip(ins, vals)]
            lits.append(is_(out, sum(vals) % 2))
            self._add(*lits)

    def sig(self, p, s, r):
        """Value of signal s on row r in phase p (bool for an input)."""
        if s < self.n:
            return bool((r >> s) & 1)
        return self.V[(p, s, r)]

    # -- clauses -----------------------------------------------------------
    def _build(self, first_pair, colex, all_used):
        n, k, m, R, S = self.n, self.k, self.m, self.R, self.S
        for i in range(k):
            self._exactly_one(self.L[i].values())
            self._exactly_one(self.Rt[i].values())
            self._exactly_one(self.ty[i])
            for j, lj in self.L[i].items():
                for l, rl in self.Rt[i].items():
                    if l <= j:
                        self._add(-lj, -rl)
            for p in (0, 1):
                for r in range(R):
                    ea, eb = self.EA[(p, i, r)], self.EB[(p, i, r)]
                    for j, lj in self.L[i].items():
                        ins = [self.sig(p, j, r)] + ([self.fa[i]] if p else [])
                        self._when_xor([lj], ea, ins)
                    for l, rl in self.Rt[i].items():
                        ins = [self.sig(p, l, r)] + ([self.fb[i]] if p else [])
                        self._when_xor([rl], eb, ins)
                    g = self.V[(p, n + i, r)]
                    for t, tv in enumerate(self.ty[i]):
                        for a in (0, 1):
                            for b in (0, 1):
                                self._add(-tv, is_(ea, 1 - a), is_(eb, 1 - b),
                                          is_(g, TYPES[t][2 * a + b]))
            for j, lj in self.L[i].items():
                self._add(-self.fa[i], -lj, self.src[j])
            for l, rl in self.Rt[i].items():
                self._add(-self.fb[i], -rl, self.src[l])
        for t in range(m):
            self._exactly_one(self.O[t])
            for s in range(S):
                o = self.O[t][s]
                self._add(-self.fo[t], -o, self.src[s])
                for r in range(R):
                    t1 = (count_value(n, self.c1, r) >> t) & 1
                    t2 = (count_value(n, self.c2, r) >> t) & 1
                    self._when_xor([o], bool(t1), [self.sig(0, s, r), self.pol[t]])
                    self._when_xor([o], bool(t2),
                                   [self.sig(1, s, r), self.pol[t], self.fo[t]])
        for comb in itertools.combinations(self.src, self.max_sources + 1):
            self._add(*[-x for x in comb])
        if all_used:
            for i in range(k):
                s = n + i
                cl = [self.O[t][s] for t in range(m)]
                for i2 in range(i + 1, k):
                    if s in self.L[i2]:
                        cl.append(self.L[i2][s])
                    if s in self.Rt[i2]:
                        cl.append(self.Rt[i2][s])
                self._add(*cl)
        if first_pair:
            self._add(self.L[0][0])
            self._add(self.Rt[0][1])
        if colex:
            for i in range(k - 1):
                top = n + i
                mine = [(j, l) for l in range(1, top) for j in range(l)]
                # pairs of gate i+1 that do not read gate i (node top)
                nxt = mine
                for (j, l) in mine:
                    for (j2, l2) in nxt:
                        if (l2, j2) < (l, j):
                            self._add(-self.L[i][j], -self.Rt[i][l],
                                      -self.L[i + 1][j2], -self.Rt[i + 1][l2])

    # -- models ------------------------------------------------------------
    def decode(self, model):
        pos = set(x for x in model if x > 0)
        gates = []
        for i in range(self.k):
            j = [a for a, v in self.L[i].items() if v in pos][0]
            l = [a for a, v in self.Rt[i].items() if v in pos][0]
            t = [a for a, v in enumerate(self.ty[i]) if v in pos][0]
            gates.append({"pair": [j, l], "f": list(TYPES[t]),
                          "flip": [int(self.fa[i] in pos), int(self.fb[i] in pos)]})
        outs = []
        for t in range(self.m):
            s = [a for a, v in enumerate(self.O[t]) if v in pos][0]
            outs.append({"node": s, "neg": int(self.pol[t] in pos),
                         "flip": int(self.fo[t] in pos)})
        return {"n": self.n, "gates": gates, "outs": outs}

    def assignment(self, dec):
        """Full assignment (variable -> bool) for a decoded-format circuit."""
        val = dict((v, False) for v in range(1, self.nv + 1))
        n = self.n
        for i, g in enumerate(dec["gates"]):
            j, l = g["pair"]
            if j in self.L[i]:
                val[self.L[i][j]] = True
            if l in self.Rt[i]:
                val[self.Rt[i][l]] = True
            if tuple(g["f"]) in TYPES:
                val[self.ty[i][TYPES.index(tuple(g["f"]))]] = True
            val[self.fa[i]] = bool(g["flip"][0])
            val[self.fb[i]] = bool(g["flip"][1])
        for p in (0, 1):
            for r in range(self.R):
                vals = [(r >> s) & 1 for s in range(n)]
                for i, g in enumerate(dec["gates"]):
                    j, l = g["pair"]
                    a = vals[j] ^ (g["flip"][0] & p)
                    b = vals[l] ^ (g["flip"][1] & p)
                    val[self.EA[(p, i, r)]] = bool(a)
                    val[self.EB[(p, i, r)]] = bool(b)
                    vals.append(g["f"][2 * a + b])
                    val[self.V[(p, n + i, r)]] = bool(vals[-1])
        for t, o in enumerate(dec["outs"]):
            val[self.O[t][o["node"]]] = True
            val[self.pol[t]] = bool(o["neg"])
            val[self.fo[t]] = bool(o["flip"])
        for s in sources(dec):
            val[self.src[s]] = True
        if self.false_var is not None:
            val[self.false_var] = True
        return val

    def unsatisfied(self, val):
        return [cl for cl in self.clauses
                if not any(val[x] if x > 0 else not val[-x] for x in cl)]

    def dimacs(self):
        lines = ["p cnf %d %d" % (self.nv, len(self.clauses))]
        lines.extend(" ".join(map(str, cl)) + " 0" for cl in self.clauses)
        return "\n".join(lines) + "\n"


def sources(dec):
    out = set()
    for g in dec["gates"]:
        for e in (0, 1):
            if g["flip"][e]:
                out.add(g["pair"][e])
    for o in dec["outs"]:
        if o["flip"]:
            out.add(o["node"])
    return sorted(out)


def run_phase(dec, bits, p):
    vals = list(bits)
    for g in dec["gates"]:
        j, l = g["pair"]
        a = vals[j] ^ (g["flip"][0] & p)
        b = vals[l] ^ (g["flip"][1] & p)
        vals.append(g["f"][2 * a + b])
    return [vals[o["node"]] ^ o["neg"] ^ (o["flip"] & p) for o in dec["outs"]]


def phases_ok(dec, c1, c2):
    """Plain evaluation: phase 0 is c1 + popcount, phase 1 is c2 + popcount."""
    n = dec["n"]
    for r in range(1 << n):
        bits = [(r >> s) & 1 for s in range(n)]
        for p, c in ((0, c1), (1, c2)):
            out = run_phase(dec, bits, p)
            if sum(b << t for t, b in enumerate(out)) != count_value(n, c, r):
                return False
    return True
