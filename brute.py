# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Third, solver-free check for tiny cases: exhaustive search over B2 circuits.

Stdlib only and independent of stagecore.py and enc2.py. A node's truth table
is an int whose bit r is the node's value on input row r (input i = bit i of
r). Gates are normal (output 0 on input 00) and non-degenerate; outputs may be
any node or the constant 0, with free negation. Every B2 circuit can be put in
that form without adding gates.

Search(n, m, rows, s) answers "is there a circuit with at most s gates?" for a
relation with exactly one allowed output word on every input row. Two prunings,
both sound for "at most s":
- a new gate whose table equals an existing node's table or its complement (or
  a constant) is skipped: any circuit using it can read the old node instead
  and is one gate smaller;
- each new gate makes at most one new table class {t, NOT t} available, so if
  more output classes are missing than gates are left, the branch is dead.
"""

FUNCS = ((0, 0, 0, 1), (0, 0, 1, 0), (0, 1, 0, 0), (0, 1, 1, 0), (0, 1, 1, 1))


def offset_relation(k, c, m):
    """F(k, c): k plain bits -> (c + number of ones) in binary on m bits.
    Returns (n, m, rows), rows = [(r, frozenset([Y]))], Y[o] = bit o."""
    rows = []
    for r in range(1 << k):
        v = bin(r).count("1") + c
        if v >= (1 << m):
            raise ValueError("value %d does not fit in %d bits" % (v, m))
        rows.append((r, frozenset([tuple((v >> o) & 1 for o in range(m))])))
    return k, m, rows


def input_tables(n):
    return [sum(((r >> i) & 1) << r for r in range(1 << n)) for i in range(n)]


def apply(f, a, b, full):
    """Truth table of f[2p + q] with p from table a and q from table b."""
    out = 0
    if f[0]:
        out |= ~a & ~b
    if f[1]:
        out |= ~a & b
    if f[2]:
        out |= a & ~b
    if f[3]:
        out |= a & b
    return out & full


def targets(n, m, rows):
    if len(rows) != (1 << n):
        raise ValueError("brute force needs every input row")
    T = [0] * m
    for r, allowed in rows:
        if len(allowed) != 1:
            raise ValueError("brute force needs one allowed word per row")
        (Y,) = tuple(allowed)
        for o in range(m):
            if Y[o]:
                T[o] |= 1 << r
    return T


def evaluate(circ, bits):
    vals = list(bits)
    for j, k, f in circ["gates"]:
        vals.append(f[2 * vals[j] + vals[k]])
    return tuple((0 if src < 0 else vals[src]) ^ pol for src, pol in circ["outs"])


def check_circuit(n, m, rows, circ):
    """Structure and every listed row. Independent of the encoders."""
    if circ.get("n") != n or len(circ.get("outs", [])) != m:
        return False
    for idx, g in enumerate(circ["gates"]):
        j, k, f = g
        if not (0 <= j < n + idx and 0 <= k < n + idx and j != k):
            return False
        if len(f) != 4 or any(b not in (0, 1) for b in f):
            return False
    for src, pol in circ["outs"]:
        if not (-1 <= src < n + len(circ["gates"])) or pol not in (0, 1):
            return False
    for r, allowed in rows:
        if evaluate(circ, [(r >> i) & 1 for i in range(n)]) not in allowed:
            return False
    return True


def search(n, m, rows, s, max_nodes=None):
    """Returns {"found": bool, "circuit": circuit or None, "nodes": visited,
    "complete": False if max_nodes stopped the search}."""
    full = (1 << (1 << n)) - 1
    T = targets(n, m, rows)
    classes = sorted(set(min(t, t ^ full) for t in T))
    tts = input_tables(n)
    avail = set(min(t, t ^ full) for t in tts)
    avail.add(0)                     # the constant 0 (and 1, by negation)
    gates = []
    stats = {"nodes": 0, "stopped": False}

    def rec():
        stats["nodes"] += 1
        if max_nodes is not None and stats["nodes"] > max_nodes:
            stats["stopped"] = True
            return False
        missing = [c for c in classes if c not in avail]
        if not missing:
            return True
        if len(missing) > s - len(gates):
            return False
        g = len(tts)
        for j in range(g):
            for k in range(j + 1, g):
                a, b = tts[j], tts[k]
                for f in FUNCS:
                    t = apply(f, a, b, full)
                    c = min(t, t ^ full)
                    if c in avail:
                        continue
                    avail.add(c)
                    tts.append(t)
                    gates.append([j, k, list(f)])
                    if rec():
                        return True
                    gates.pop()
                    tts.pop()
                    avail.discard(c)
                    if stats["stopped"]:
                        return False
        return False

    found = rec()
    circ = None
    if found:
        outs = []
        for o in range(m):
            t = T[o]
            if t == 0:
                outs.append([-1, 0])
            elif t == full:
                outs.append([-1, 1])
            else:
                for v, tv in enumerate(tts):
                    if tv == t:
                        outs.append([v, 0])
                        break
                    if tv == t ^ full:
                        outs.append([v, 1])
                        break
        circ = {"n": n, "gates": [list(g) for g in gates], "outs": outs}
    return {"found": bool(found), "circuit": circ, "nodes": stats["nodes"],
            "complete": not stats["stopped"]}
