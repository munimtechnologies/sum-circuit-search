# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""A second CNF encoder for "is there a B2 circuit with at most s gates?".

Written separately from stagecore.encode_relation (stdlib only, no shared
code) so that an UNSAT answer does not rest on one encoder. Differences:
- one selector per (gate, j, k, function) instead of separate "first input",
  "second input" and function-bit variables;
- the gate value on each row is tied to its inputs directly, with no
  per-row copies of the input values;
- one selector per (output, source, polarity).

Semantics, the same as stagecore's "at most" mode: s gates, gate g reads
nodes j < k < g (inputs are nodes 0..n-1, gate g is node g), computes
f[2 * v(j) + v(k)] for one of the five normal non-degenerate functions in
FUNCS; output o is any node or the constant 0 (node -1), XOR a free polarity
bit; on every listed row the output word must be allowed. Unused gates are
allowed, so a circuit with fewer gates is padded with any gates. Every B2
circuit can be normalised to this form without adding gates (push output
negations of gates into their readers and the outputs; drop gates that are
constant or copy one input).
"""
from itertools import product

FUNCS = ((0, 0, 0, 1), (0, 0, 1, 0), (0, 1, 0, 0), (0, 1, 1, 0), (0, 1, 1, 1))


class Formula:
    def __init__(self):
        self.nvars = 0
        self.clauses = []
        self.opt = {}    # (g, j, k, fi) -> var
        self.out = {}    # (o, v, pol) -> var
        self.val = {}    # (g, r) -> var
        self.y = {}      # (o, r) -> var

    def new(self):
        self.nvars += 1
        return self.nvars

    def add(self, clause):
        self.clauses.append(list(clause))


def exactly_one(F, lits):
    F.add(lits)
    for i in range(len(lits)):
        for j in range(i + 1, len(lits)):
            F.add([-lits[i], -lits[j]])


def encode(n, m, rows, s):
    F = Formula()
    F.n, F.m, F.s = n, m, s
    F.rows = [r for r, _a in rows]

    def value(node, r):
        """(constant, None) for the constant node -1 and inputs; (None, var)
        for gates."""
        if node == -1:
            return 0, None
        if node < n:
            return (r >> node) & 1, None
        return None, F.val[node, r]

    for g in range(n, n + s):
        for r in F.rows:
            F.val[g, r] = F.new()
    for g in range(n, n + s):
        opts = []
        for j in range(g):
            for k in range(j + 1, g):
                for fi in range(len(FUNCS)):
                    v = F.new()
                    F.opt[g, j, k, fi] = v
                    opts.append(v)
        exactly_one(F, opts)
        for j in range(g):
            for k in range(j + 1, g):
                for fi, f in enumerate(FUNCS):
                    ch = F.opt[g, j, k, fi]
                    for r in F.rows:
                        t = F.val[g, r]
                        vj = value(j, r)
                        vk = value(k, r)
                        for p in (0, 1):
                            for q in (0, 1):
                                clause = [-ch]
                                dead = False
                                for (c, lit), want in ((vj, p), (vk, q)):
                                    if lit is None:
                                        if c != want:
                                            dead = True
                                    else:
                                        clause.append(-lit if want else lit)
                                if dead:
                                    continue
                                clause.append(t if f[2 * p + q] else -t)
                                F.add(clause)
    sources = [-1] + list(range(n + s))
    for o in range(m):
        opts = []
        for v in sources:
            for pol in (0, 1):
                x = F.new()
                F.out[o, v, pol] = x
                opts.append(x)
        exactly_one(F, opts)
        for r in F.rows:
            F.y[o, r] = F.new()
    for o in range(m):
        for r in F.rows:
            y = F.y[o, r]
            for v in sources:
                c, lit = value(v, r)
                for pol in (0, 1):
                    x = F.out[o, v, pol]
                    if lit is None:
                        F.add([-x, y if (c ^ pol) else -y])
                    elif pol == 0:          # y = lit
                        F.add([-x, -lit, y])
                        F.add([-x, lit, -y])
                    else:                   # y = NOT lit
                        F.add([-x, -lit, -y])
                        F.add([-x, lit, y])
    for r, allowed in rows:
        for Y in product((0, 1), repeat=m):
            if Y not in allowed:
                F.add([(-F.y[o, r] if Y[o] else F.y[o, r]) for o in range(m)])
    return F


def decode(F, model):
    pos = set(l for l in model if l > 0)
    gates = []
    for g in range(F.n, F.n + F.s):
        pick = [(j, k, fi) for (gg, j, k, fi), v in F.opt.items() if gg == g and v in pos]
        j, k, fi = pick[0]
        gates.append([j, k, list(FUNCS[fi])])
    outs = []
    for o in range(F.m):
        pick = [(v, pol) for (oo, v, pol), x in F.out.items() if oo == o and x in pos]
        outs.append([pick[0][0], pick[0][1]])
    return {"n": F.n, "gates": gates, "outs": outs}


def assignment(F, circ):
    """Full assignment induced by a circuit with exactly F.s gates in this
    normal form (for testing that the CNF accepts real circuits)."""
    asg = {}
    gates = circ["gates"]
    for (g, j, k, fi), v in F.opt.items():
        gj, gk, gf = gates[g - F.n]
        asg[v] = (gj == j and gk == k and tuple(gf) == FUNCS[fi])
    for r in F.rows:
        vals = [(r >> i) & 1 for i in range(F.n)]
        for j, k, f in gates:
            vals.append(f[2 * vals[j] + vals[k]])
        for g in range(F.n, F.n + F.s):
            asg[F.val[g, r]] = vals[g] == 1
        for o in range(F.m):
            src, pol = circ["outs"][o]
            x = 0 if src < 0 else vals[src]
            asg[F.y[o, r]] = (x ^ pol) == 1
    for (o, v, pol), x in F.out.items():
        asg[x] = (circ["outs"][o][0] == v and circ["outs"][o][1] == pol)
    return asg


def unsatisfied(clauses, asg):
    return [c for c in clauses
            if not any((asg[abs(l)] if l > 0 else not asg[abs(l)]) for l in c)]
