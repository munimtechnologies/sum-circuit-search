# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Machine test of the hand steps of PROOF-SUM6-GE14-2026-12-31.md (Lemma 6 and
Section 6), in the direction that matters for soundness, on real circuits.
(Unchanged from job lift6-v1.)

The proof shows: if a circuit with 11 gates computed F(5,1), then Steps 1-4 of
Lemma 6 plus the normalisation of Section 6 would turn it into a satisfying
assignment of Ext2(4,9,3,1,2) (= M2, certified UNSAT). The same argument,
word for word, works one offset lower. The facts it uses there are true and
known: F(4,0) and F(4,1) have no constant output bit, G(4,0) = 9, G(4,1) >= 9,
and G(5,0) = 11. So it claims that EVERY 11-gate circuit for SUM_5 = F(5,0),
taken at ANY input of fan-out 2, lands in Ext2(4,9,3,0,1). Unlike F(5,1),
SUM_5 has 11-gate circuits, so the claim can be tested. A circuit that broke
any step (an input of fan-out 3, an AND-type reader, a reader of g and h
collapsing, a lifted circuit that violates some Ext2 clause) would show a gap
in the hand argument.

Circuit formats:
  enc2 format  {"n", "gates": [[j, k, f], ...], "outs": [[src, pol], ...]}:
               gate i is node n + i, j < k, f[2*v(j) + v(k)], src -1 = constant 0.
  Ext2 format  {"n", "gates": [{"pair": [j, l], "f", "flip": [fa, fb]}],
               "outs": [{"node", "neg", "flip"}]} (enc_ext2.decode/assignment).
Standard library only.
"""
import itertools

XOR = (0, 1, 1, 0)


class LiftError(Exception):
    """A step of Lemma 6 could not be carried out on this circuit."""


# -- plain evaluation of enc2-format circuits ---------------------------------
def node_values(circ, r):
    n = circ["n"]
    vals = [(r >> i) & 1 for i in range(n)]
    for j, k, f in circ["gates"]:
        vals.append(f[2 * vals[j] + vals[k]])
    return vals


def outputs(circ, r):
    vals = node_values(circ, r)
    return [(0 if src < 0 else vals[src]) ^ pol for src, pol in circ["outs"]]


def computes(circ, c):
    """True when circ computes F(n, c) = c + popcount on every row."""
    n = circ["n"]
    for r in range(1 << n):
        out = outputs(circ, r)
        if sum(b << t for t, b in enumerate(out)) != c + bin(r).count("1"):
            return False
    return True


def readers(circ, node):
    """Gate nodes that read `node`, in order."""
    n = circ["n"]
    return [n + i for i, (j, k, _f) in enumerate(circ["gates"]) if node in (j, k)]


def all_used(circ):
    n = circ["n"]
    outs = set(src for src, _pol in circ["outs"])
    return all((n + i) in outs or readers(circ, n + i)
               for i in range(len(circ["gates"])))


def other_operand(circ, node, x):
    j, k, _f = circ["gates"][node - circ["n"]]
    return k if j == x else j


def lemma_facts(circ):
    """What Lemma 1(b), Fact A, Lemma 4 and Steps 1-3 of Lemma 6 claim for a
    minimum circuit, measured on this one."""
    n = circ["n"]
    fan = [len(readers(circ, x)) for x in range(n)]
    two = [x for x in range(n) if fan[x] == 2]
    xor_ok, step3_ok = {}, {}
    for x in two:
        g, h = readers(circ, x)
        xor_ok[x] = (tuple(circ["gates"][g - n][2]) == XOR and
                     tuple(circ["gates"][h - n][2]) == XOR)
        a, b = other_operand(circ, g, x), other_operand(circ, h, x)
        step3_ok[x] = (a != h and b != g and a != b)
    outs_ok = all(src >= n for src, _pol in circ["outs"])
    return {
        "fanout": fan,
        "fanout_in_1_2": all(t in (1, 2) for t in fan),
        "has_fanout2": bool(two),
        "fanout2_inputs": two,
        "readers_xor": xor_ok,
        "step3": step3_ok,
        "all_used": all_used(circ),
        "outputs_are_gates": outs_ok,
    }


# -- Step 4: build C' and Phi ---------------------------------------------------
def _ordered(ja, fa, jb, fb, f):
    """Put the operands in increasing order; transpose the table if swapped."""
    f = list(f)
    if ja == jb:
        raise LiftError("a gate of C' reads one signal twice")
    if ja > jb:
        ja, jb, fa, fb = jb, ja, fb, fa
        f = [f[0], f[2], f[1], f[3]]
    return {"pair": [ja, jb], "f": f, "flip": [fa, fb]}


def lift(circ, x):
    """Lemma 6, Step 4, at input x: delete x and its two XOR readers g, h,
    reroute readers of g to a and of h to b with a flag. Returns (C', Phi) in
    Ext2 format, before the Section 6 renaming and reordering."""
    n, gates = circ["n"], circ["gates"]
    rd = readers(circ, x)
    if len(rd) != 2:
        raise LiftError("input %d has fan-out %d, not 2" % (x, len(rd)))
    g, h = rd
    for node in (g, h):
        if tuple(gates[node - n][2]) != XOR:
            raise LiftError("reader %d of input %d is not XOR type" % (node, x))
    a, b = other_operand(circ, g, x), other_operand(circ, h, x)
    if a == h or b == g or a == b:
        raise LiftError("Step 3 fails at input %d (a=%d, b=%d)" % (x, a, b))
    reroute = {g: a, h: b}
    keep_in = [i for i in range(n) if i != x]
    keep_g = [n + i for i in range(len(gates)) if n + i not in reroute]
    new = dict((old, t) for t, old in enumerate(keep_in))
    for t, old in enumerate(keep_g):
        new[old] = len(keep_in) + t

    def edge(o):
        if o == x:
            raise LiftError("input %d is read outside N(x)" % x)
        if o in reroute:
            return new[reroute[o]], 1
        return new[o], 0

    out_gates = []
    for node in keep_g:
        j, k, f = gates[node - n]
        (ja, fa), (jb, fb) = edge(j), edge(k)
        out_gates.append(_ordered(ja, fa, jb, fb, f))
    outs = []
    for src, pol in circ["outs"]:
        if src < 0:
            raise LiftError("an output is the constant 0")
        if src == x:
            raise LiftError("an output is the input x")
        node, flag = edge(src)
        outs.append({"node": node, "neg": int(pol), "flip": flag})
    return {"n": len(keep_in), "gates": out_gates, "outs": outs}


# -- Section 6: renaming and reordering ---------------------------------------
def _relabel(dec, m, start=0):
    """Apply node map m to every operand of gates start.. and every output."""
    gs = dec["gates"]
    for t in range(start, len(gs)):
        gt = gs[t]
        j, l = gt["pair"]
        gs[t] = _ordered(m.get(j, j), gt["flip"][0], m.get(l, l), gt["flip"][1], gt["f"])
    for o in dec["outs"]:
        o["node"] = m.get(o["node"], o["node"])


def copy_dec(dec):
    return {"n": dec["n"],
            "gates": [{"pair": list(g["pair"]), "f": list(g["f"]), "flip": list(g["flip"])}
                      for g in dec["gates"]],
            "outs": [dict(o) for o in dec["outs"]]}


def rename_first_pair(dec):
    """Rename inputs so that gate 0 reads inputs 0 and 1 (F is symmetric)."""
    dec = copy_dec(dec)
    n = dec["n"]
    j, l = dec["gates"][0]["pair"]
    if not (j < n and l < n):
        raise LiftError("gate 0 of C' does not read two inputs")
    order = [j, l] + [i for i in range(n) if i not in (j, l)]
    m = dict((old, t) for t, old in enumerate(order))
    _relabel(dec, m)
    return dec


def key(gate):
    j, l = gate["pair"]
    return (l, j)


def swap_adjacent(dec, i):
    """Swap gates i and i+1 (gate i+1 must not read gate i)."""
    n, gs = dec["n"], dec["gates"]
    A, B = n + i, n + i + 1
    if A in gs[i + 1]["pair"]:
        raise LiftError("illegal swap")
    gs[i], gs[i + 1] = gs[i + 1], gs[i]
    _relabel(dec, {A: B, B: A}, start=i + 2)


def colex_order(dec, cap=100000):
    """The swap procedure of the ordering argument. Returns (dec, swaps)."""
    dec = copy_dec(dec)
    n, gs = dec["n"], dec["gates"]
    swaps = 0
    changed = True
    while changed:
        changed = False
        for i in range(len(gs) - 1):
            if (n + i) not in gs[i + 1]["pair"] and key(gs[i + 1]) < key(gs[i]):
                swap_adjacent(dec, i)
                swaps += 1
                changed = True
                if swaps > cap:
                    raise LiftError("reordering did not stop")
    return dec, swaps


def normalise(dec):
    """Section 6: rename (first_pair), then reorder (colex)."""
    return colex_order(rename_first_pair(dec))


def first_pair_ok(dec):
    return dec["gates"][0]["pair"] == [0, 1]


def colex_ok(dec):
    n, gs = dec["n"], dec["gates"]
    return all((n + i) in gs[i + 1]["pair"] or key(gs[i + 1]) >= key(gs[i])
               for i in range(len(gs) - 1))


# -- canonical form, to count structurally different circuits -----------------
def canon(circ):
    """Smallest sorted tuple of gate truth tables over all input renamings."""
    n = circ["n"]
    R = 1 << n
    tables = [[] for _ in circ["gates"]]
    for r in range(R):
        vals = node_values(circ, r)
        for i in range(len(circ["gates"])):
            tables[i].append(vals[n + i])
    best = None
    for perm in itertools.permutations(range(n)):
        rmap = []
        for r in range(R):
            rr = 0
            for i in range(n):
                if (r >> i) & 1:
                    rr |= 1 << perm[i]
            rmap.append(rr)
        key_ = tuple(sorted(sum(t[rmap[r]] << r for r in range(R)) for t in tables))
        if best is None or key_ < best:
            best = key_
    return best


def fmt(circ):
    """Compact one-line text of an enc2-format circuit."""
    names = {(0, 0, 0, 1): "AND", (0, 0, 1, 0): "A_NB", (0, 1, 0, 0): "NA_B",
             (0, 1, 1, 0): "XOR", (0, 1, 1, 1): "OR"}
    parts = ["%d=%s(%d,%d)" % (circ["n"] + i, names.get(tuple(f), str(f)), j, k)
             for i, (j, k, f) in enumerate(circ["gates"])]
    outs = ["%s%d" % ("~" if pol else "", src) for src, pol in circ["outs"]]
    return " ".join(parts) + " | out " + ",".join(outs)
