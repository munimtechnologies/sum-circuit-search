# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Independent checker for counting circuits, version 2 (standard library only).

Same as indep_check.py of job pcut-v1, with one change: the rules P1-P5 can be
read for a wider class of gates on two inputs.

  cls="XOR"  (pcut-v1) g is XOR-type: f = [e, 1-e, 1-e, e].
  cls="E"    (pcut2)   g has f(0,0) = f(1,1) and is not constant: the six
             tables 0110, 1001, 0100, 1011, 0010, 1101 (XOR, XNOR, and the
             four AND-type gates whose operands enter with opposite signs,
             e.g. x AND NOT y).

Why the wider class (Corollary P12-E, hand argument, AI-reviewed only): the
proof of Corollary P12 uses only that g becomes CONSTANT when the two inputs
x, y are identified, and then counts the gates that collapse with it against
size(2y + x0 + x1 + x2 + x3) = 12. A gate on x, y becomes constant under x = y
exactly when f(0,0) = f(1,1). lemma_p_check.py checks that counting step by
machine on random circuits.

A circuit is plain data:
  gates  list of [a, b, f]: the gate is node n_in + (its index); it reads
         nodes a and b (each an input 0..n_in-1 or an earlier gate) and
         computes f[2 * v(a) + v(b)], f a list of four bits;
  outs   list of [node, neg]: output t is v(node) XOR neg, least
         significant bit first.

P1  g is read by at most one gate and is not an output;
P2  the reader of g is not constant in its other operand when x = y;
P3  no other gate reads both x and y;
P4  no two XOR-type gates read {x, t} and {y, t} for one node t;
P5  the reader's other operand is neither x nor y.
(P4's two partner gates are XOR-type in both classes; only g's class widens.)
The checker only reports; it proves nothing.
"""


def _structure_ok(gates, outs, n_in):
    for i, g in enumerate(gates):
        if len(g) != 3:
            return False
        a, b, f = g
        node = n_in + i
        if not (0 <= a < node and 0 <= b < node) or a == b:
            return False
        if len(f) != 4 or any(v not in (0, 1) for v in f):
            return False
    for o in outs:
        if len(o) != 2 or not (0 <= o[0] < n_in + len(gates)) or o[1] not in (0, 1):
            return False
    return True


def values(gates, n_in, row):
    val = [(row >> i) & 1 for i in range(n_in)]
    for a, b, f in gates:
        val.append(f[2 * val[a] + val[b]])
    return val


def check_sum(gates, outs, n_in):
    """True iff the circuit is well formed and outputs popcount(row)."""
    if not _structure_ok(gates, outs, n_in):
        return False
    if (1 << len(outs)) <= n_in:
        return False
    for row in range(1 << n_in):
        val = values(gates, n_in, row)
        got = 0
        for t, (node, neg) in enumerate(outs):
            got |= (val[node] ^ neg) << t
        if got != bin(row).count("1"):
            return False
    return True


def is_xor_type(f):
    return f[0] == f[3] and f[1] == f[2] and f[0] != f[1]


def is_e_type(f):
    """f(0,0) = f(1,1) and f is not constant (6 of the 16 tables)."""
    return f[0] == f[3] and not (f[1] == f[0] and f[2] == f[0])


def in_class(f, cls):
    if cls == "XOR":
        return is_xor_type(f)
    if cls == "E":
        return is_e_type(f)
    raise ValueError("cls must be 'XOR' or 'E'")


def p_violations(gates, outs, n_in, cls="E"):
    """List of (rule, gate node, detail) for every broken rule P1-P5, for
    every gate g on two inputs whose table is in the class cls."""
    bad = []
    readers = {}
    for i, (a, b, f) in enumerate(gates):
        readers.setdefault(a, []).append((n_in + i, 0))
        readers.setdefault(b, []).append((n_in + i, 1))
    out_nodes = set(o[0] for o in outs)
    xor_sets = [frozenset((a, b)) for (a, b, f) in gates if is_xor_type(f)]
    for i, (x, y, f) in enumerate(gates):
        g = n_in + i
        if not (x < n_in and y < n_in and in_class(f, cls)):
            continue
        tag = " f=%s" % "".join(map(str, f))
        rd = readers.get(g, [])
        if len(rd) > 1:
            bad.append(("P1", g, "read by %d gates%s" % (len(rd), tag)))
        if g in out_nodes:
            bad.append(("P1", g, "is an output%s" % tag))
        v = f[0]  # the value of g when x = y
        for r, pos in rd:
            ra, rb, rf = gates[r - n_in]
            if pos == 0:
                const = rf[2 * v] == rf[2 * v + 1]
                other = rb
            else:
                const = rf[v] == rf[2 + v]
                other = ra
            if const:
                bad.append(("P2", g, "reader %d constant when x = y%s" % (r, tag)))
            if other in (x, y):
                bad.append(("P5", g, "reader %d also reads input %d%s" % (r, other, tag)))
        for j, (a, b, f2) in enumerate(gates):
            if j != i and frozenset((a, b)) == frozenset((x, y)):
                bad.append(("P3", g, "gate %d also reads %d and %d%s" % (n_in + j, x, y, tag)))
        partners_x = set()
        partners_y = set()
        for s in xor_sets:
            if x in s and y not in s:
                partners_x.add(min(s - {x}))
            if y in s and x not in s:
                partners_y.add(min(s - {y}))
        for t in sorted(partners_x & partners_y):
            bad.append(("P4", g, "XOR gates on {%d,%d} and {%d,%d}%s" % (x, t, y, t, tag)))
    return bad


def netlist(gates, outs, n_in):
    """Plain-text netlist: one line per gate and per output."""
    lines = ["# inputs 0..%d; gate k is node %d + k; f = [f00, f01, f10, f11]"
             % (n_in - 1, n_in)]
    for i, (a, b, f) in enumerate(gates):
        lines.append("g%d = f%s(n%d, n%d)" % (n_in + i, "".join(map(str, f)), a, b))
    for t, (node, neg) in enumerate(outs):
        lines.append("out%d = %sn%d" % (t, "NOT " if neg else "", node))
    return "\n".join(lines) + "\n"
