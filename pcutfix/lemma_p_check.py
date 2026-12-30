# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Machine check of the counting step of Lemma P / Corollary P12(-E)
(standard library only; shares no code with the SAT encoders).

The hand argument behind the rules P1-P5: take a 14-gate circuit C that
counts six bits and a gate g on two inputs x, y. Identify y with x. The
circuit then computes T = 2y + x0 + x1 + x2 + x3 (size exactly 12, tcert-v1).
If g breaks P1 (two readers), P2, P3 or P4, at least THREE gates become
removable, so T would have a circuit of at most 11 gates: impossible. If g
breaks P5 (its only reader r also reads x or y), r is a function of x, y
alone and can be computed by one gate on x, y, after which g is dead: C
would shrink to 13 gates, against size(SUM_6) >= 14.

This module checks those two counting claims by machine, on ANY circuit
(they are structural and do not need C to count):

  identify_reduce(gates, outs, n, x, y) substitutes y := x and simplifies:
    constants and one-node functions are folded into their readers, two
    gates that compute the same function of the same two nodes up to
    negation are merged, and dead gates are dropped. The result is checked
    on every row against the original with y := x.
  claim_ok(...) for a violation at g:
    P1 (readers) / P2 / P3 / P4: the reduced circuit has at most
      len(gates) - 3 gates, or one of its outputs is degenerate (a constant
      or an input literal; T has no such output, so for T this cannot
      happen);
    P5: rewriting the reader on (x, y) and dropping dead gates leaves at
      most len(gates) - 1 gates computing the same outputs.
  Circuits with a dead gate are skipped (a 14-gate SUM_6 circuit has none,
  since size(SUM_6) >= 14).

What it does not check: size(T) = 12 itself (certified by tcert-v1 with
cake_lpr), or that identifying x and y in SUM_6 gives T (sum6_to_t_ok checks
that one on all 64 rows).
"""
import indep_check2 as ic


def _unary(u0, u1, node):
    if u0 == u1:
        return ("c", u0)
    return ("l", node, u0)          # u0 = 0: the node itself; u0 = 1: its negation


def prune(gates, outs, n):
    """Drop gates no output depends on; renumber. outs entries are
    (node, neg) or ("c", value)."""
    need = set(o[0] for o in outs if o[0] != "c")
    for idx in range(len(gates) - 1, -1, -1):
        if n + idx in need:
            a, b, _ = gates[idx]
            need.add(a)
            need.add(b)
    m = dict((i, i) for i in range(n))
    new = []
    for idx, (a, b, f) in enumerate(gates):
        if n + idx in need:
            m[n + idx] = n + len(new)
            new.append([m[a], m[b], list(f)])
    new_outs = [o if o[0] == "c" else (m[o[0]], o[1]) for o in outs]
    return new, new_outs


def has_dead(gates, outs, n):
    g2, _ = prune(gates, [tuple(o) for o in outs], n)
    return len(g2) != len(gates)


def eval_outs(gates, outs, n, row):
    val = [(row >> i) & 1 for i in range(n)]
    for a, b, f in gates:
        val.append(f[2 * val[a] + val[b]])
    return tuple(o[1] if o[0] == "c" else val[o[0]] ^ o[1] for o in outs)


def identify_reduce(gates, outs, n, x, y):
    """Circuit on the same input numbering (input y unused) computing the
    outputs of (gates, outs) with y := x, simplified as described above."""
    rep = {}
    for i in range(n):
        rep[i] = ("l", i, 0)
    rep[y] = ("l", x, 0)
    new = []
    index = {}
    for i, (a, b, f) in enumerate(gates):
        node = n + i
        ra, rb = rep[a], rep[b]
        if ra[0] == "c" and rb[0] == "c":
            rep[node] = ("c", f[2 * ra[1] + rb[1]])
            continue
        if ra[0] == "c":
            rep[node] = _unary(f[2 * ra[1] + rb[2]], f[2 * ra[1] + (1 ^ rb[2])], rb[1])
            continue
        if rb[0] == "c":
            rep[node] = _unary(f[2 * ra[2] + rb[1]], f[2 * (1 ^ ra[2]) + rb[1]], ra[1])
            continue
        A, na, B, nb = ra[1], ra[2], rb[1], rb[2]
        if A == B:
            rep[node] = _unary(f[2 * na + nb], f[2 * (1 ^ na) + (1 ^ nb)], A)
            continue
        t = [f[2 * (wa ^ na) + (wb ^ nb)] for wa in (0, 1) for wb in (0, 1)]
        if t[0] == t[1] and t[2] == t[3]:
            rep[node] = _unary(t[0], t[2], A)
            continue
        if t[0] == t[2] and t[1] == t[3]:
            rep[node] = _unary(t[0], t[1], B)
            continue
        if A > B:
            A, B = B, A
            t = [t[0], t[2], t[1], t[3]]
        hit = None
        for nn, tt in index.get((A, B), []):
            if tt == t:
                hit = ("l", nn, 0)
                break
            if tt == [1 - v for v in t]:
                hit = ("l", nn, 1)
                break
        if hit is not None:
            rep[node] = hit
            continue
        nn = n + len(new)
        new.append([A, B, t])
        index.setdefault((A, B), []).append((nn, t))
        rep[node] = ("l", nn, 0)
    new_outs = []
    for o, neg in outs:
        r = rep[o]
        if r[0] == "c":
            new_outs.append(("c", r[1] ^ neg))
        else:
            new_outs.append((r[1], r[2] ^ neg))
    return prune(new, new_outs, n)


def same_with_identification(gates, outs, ng, no, n, x, y):
    """True iff (ng, no) equals (gates, outs) with y := x on every row."""
    for row in range(1 << n):
        bx = (row >> x) & 1
        row2 = (row & ~(1 << y)) | (bx << y)
        if eval_outs(ng, no, n, row) != eval_outs(gates, [tuple(o) for o in outs], n, row2):
            return False
    return True


def degenerate_output(no, n):
    return any(o[0] == "c" or o[0] < n for o in no)


def p5_rewrite(gates, outs, n, g, r):
    """Replace reader r of g = f(x, y) (r also reads x or y) by one gate on
    (x, y); drop dead gates."""
    x, y, f = gates[g - n]
    ra, rb, rf = gates[r - n]
    t = []
    for vx in (0, 1):
        for vy in (0, 1):
            val = {x: vx, y: vy, g: f[2 * vx + vy]}
            t.append(rf[2 * val[ra] + val[rb]])
    g2 = [list(q) for q in gates]
    g2[r - n] = [x, y, t]
    return prune(g2, [tuple(o) for o in outs], n)


def claim_ok(gates, outs, n, viol):
    """(ok, detail) for one violation (rule, g, detail) of p_violations."""
    rule, g, detail = viol
    x, y, f = gates[g - n]
    if rule == "P1" and "output" in detail:
        return True, "skip: g is an output (no output of SUM_6 reads two inputs only)"
    if rule == "P5":
        readers = [n + i for i, (a, b, _) in enumerate(gates) if g in (a, b)]
        if len(readers) != 1 or g in set(o[0] for o in outs):
            return True, "skip: P1 also broken"
        ng, no = p5_rewrite(gates, outs, n, g, readers[0])
        okf = all(eval_outs(ng, no, n, row) == eval_outs(gates, [tuple(o) for o in outs], n, row)
                  for row in range(1 << n))
        if not okf:
            return False, "P5 rewrite changed the function"
        return len(ng) <= len(gates) - 1, "P5 size %d -> %d" % (len(gates), len(ng))
    ng, no = identify_reduce(gates, outs, n, x, y)
    if not same_with_identification(gates, outs, ng, no, n, x, y):
        return False, "identify_reduce changed the function"
    if degenerate_output(no, n):
        return True, "degenerate output after identification"
    return len(ng) <= len(gates) - 3, "%s size %d -> %d" % (rule, len(gates), len(ng))


def sum6_to_t_ok():
    """SUM_6 with input 5 identified with input 4 is 2*x4 + x0 + x1 + x2 + x3."""
    for row in range(1 << 5):
        b = [(row >> i) & 1 for i in range(5)]
        if sum(b) + b[4] != 2 * b[4] + b[0] + b[1] + b[2] + b[3]:
            return False
    return True


def random_circuit(rng, n, k, p_in=0.6):
    """Random circuit with no dead gate: every gate with no reader is an
    output. Tables are the ten that depend on both operands."""
    tables = [[a, b, c, d] for a in (0, 1) for b in (0, 1) for c in (0, 1) for d in (0, 1)]
    tables = [t for t in tables if not (t[0] == t[1] and t[2] == t[3])
              and not (t[0] == t[2] and t[1] == t[3])]
    gates = []
    for i in range(k):
        node = n + i
        if rng.random() < p_in or node < 2:
            a, b = rng.sample(range(n), 2)
        else:
            a, b = rng.sample(range(node), 2)
        gates.append([a, b, list(rng.choice(tables))])
    read = set()
    for a, b, _ in gates:
        read.add(a)
        read.add(b)
    outs = [[n + i, rng.randrange(2)] for i in range(k) if n + i not in read]
    return gates, outs
