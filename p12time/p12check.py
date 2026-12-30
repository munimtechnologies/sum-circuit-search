# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Independent checker of rules P1-P5 (Corollary P12 of NOTE-T12-2026-12-29.md)
on a plain circuit. It shares no code with p12clauses.py.

Circuit format (as returned by extcore.lift and casebcore.lift): inputs are
nodes 0..n-1, gate g is node n + g, a gate [a, b, f] computes f[2*v(a) + v(b)],
an output [node, neg] is v(node) XOR neg.

For every gate g1 whose two operands are distinct inputs and whose table is
XOR-type ([0,1,1,0] or [1,0,0,1]), with operands {x, y}:

  P1  g1 is read by at most one gate, and g1 is not an output.
  P2  no reader h of g1 is constant (in its other operand) when g1 takes the
      value it has at x = y (that value is f[0] of g1).
  P3  no other gate has operand set {x, y}.
  P4  there are no two distinct XOR-type gates with operand sets {x, t} and
      {y, t} for one signal t outside {x, y}.
  P5  no reader h of g1 has x or y as its other operand.

If size(2y + x0+x1+x2+x3) = 12, every optimal 14-gate SUM_6 circuit satisfies
P1-P5 (REVIEW-T12-LEMMAS-2026-12-29.md, section 5). Only the standard library.
"""

XOR_TABLES = ([0, 1, 1, 0], [1, 0, 0, 1])


def is_xor(f):
    return [int(v) for v in f] in XOR_TABLES


def violations(circ):
    """Sorted list of (rule, gate index of g1, detail) for every violation."""
    n = int(circ["n"])
    gates = [(int(a), int(b), [int(v) for v in f]) for a, b, f in circ["gates"]]
    out_nodes = set(int(o[0]) for o in circ["outs"])
    readers = {}
    for gi, (a, b, f) in enumerate(gates):
        readers.setdefault(a, []).append((gi, 0))
        readers.setdefault(b, []).append((gi, 1))
    found = set()
    for gi, (a, b, f) in enumerate(gates):
        if not (a < n and b < n and a != b and is_xor(f)):
            continue
        node = n + gi
        pair = (a, b)
        rd = readers.get(node, [])
        if len(set(r for r, _ in rd)) > 1:
            found.add(("P1", gi, "readers"))
        if node in out_nodes:
            found.add(("P1", gi, "output"))
        v = f[0]
        for r, slot in rd:
            ra, rb, rf = gates[r]
            if ra == rb:
                continue
            if slot == 0:
                const = rf[2 * v] == rf[2 * v + 1]
                other = rb
            else:
                const = rf[v] == rf[2 + v]
                other = ra
            if const:
                found.add(("P2", gi, r))
            if other in pair:
                found.add(("P5", gi, r))
        for g2, (a2, b2, f2) in enumerate(gates):
            if g2 != gi and set((a2, b2)) == set(pair):
                found.add(("P3", gi, g2))
        partners = {}
        for g2, (a2, b2, f2) in enumerate(gates):
            if g2 == gi or a2 == b2 or not is_xor(f2):
                continue
            for u in pair:
                if u == a2:
                    t = b2
                elif u == b2:
                    t = a2
                else:
                    continue
                if t in pair:
                    continue
                partners.setdefault(t, {}).setdefault(u, set()).add(g2)
        for t, d in partners.items():
            if a in d and b in d and any(p != q for p in d[a] for q in d[b]):
                found.add(("P4", gi, t))
    return sorted(found, key=lambda z: (z[0], z[1], str(z[2])))
