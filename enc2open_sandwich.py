"""enc2open_sandwich.py - fix-and-encode bounds for the 14 open search-2 blocks
whose outputs are plain binary (P@0 + P@1 + P@2).

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name;
no human has checked it yet. Licence: Apache-2.0.

Search 2 (job sum-enc-search-v2, GRADE-ENC2-2026-12-04.md) tried five XOR-linear
three-wire carry codes L3a..L3e and left 46 of 2,417 blocks open. 14 of the 46 are
consumers: they read one three-wire code word plus P / D inputs, all at weight 0
(six input wires, total value at most 6), and write the value in plain binary. Such
a block B can lower the 4.5n bound only if size(B) <= s_max (potentials P = 4.5,
D = 8, L3a-L3d = 11.5, L3e = 10.5, exactly as in search 2).

Two operations turn B into a circuit for SUM_m, the binary count of m plain bits:

  enc  put the code's encoder in front of an input group: plain bits -> code wires,
       made of XOR gates (L3a-L3d: 2 gates, L3e: 3 gates, D: 1 gate). Adds gates.
  fix  set some wires of an input group to 0 (gate elimination: each fixed wire is
       read by some gate, and that gate can be removed, so each fix removes at least
       one gate). Allowed only when the group's value then equals the plain sum of
       its remaining wires.

So for every route (one treatment per input group)

    size(B) >= size(SUM_m) + (#fixed wires) - (#encoder gates),

with size(SUM_4) = 9, size(SUM_5) = 11 (arXiv:2102.12579) and size(SUM_6) >= 13
(the bound used throughout this repository). The block is closed when the best
route gives more than s_max.

Every encoder, every fix and every whole route is checked exhaustively below.

Run: python enc2open_sandwich.py  (prints the table as JSON; stdlib only)
"""
import json
import math
from fractions import Fraction
from itertools import product

S4 = 9
S5 = 11
S6_LB = 13

PHI = {
    "P": Fraction(9, 2),
    "D": Fraction(8),
    "L3a": Fraction(23, 2),
    "L3b": Fraction(23, 2),
    "L3c": Fraction(23, 2),
    "L3d": Fraction(23, 2),
    "L3e": Fraction(21, 2),
}

# Each code: its wires as XORs of the plain bits (0 = p, 1 = q, 2 = r) it encodes.
# The value of a code word is the number of ones among the plain bits.
CODES = {
    "P": [(0,)],
    "D": [(0,), (0, 1)],
    "L3a": [(0,), (0, 1), (0, 2)],        # (p, p^q, p^r)
    "L3b": [(0,), (1,), (0, 1, 2)],       # (p, q, p^q^r)
    "L3c": [(0,), (0, 1), (0, 1, 2)],     # (p, p^q, p^q^r)
    "L3d": [(0,), (0, 1), (1, 2)],        # (p, p^q, q^r)
    "L3e": [(0, 1), (0, 2), (0, 1, 2)],   # (p^q, p^r, p^q^r)
}

# Encoders: XOR gates (name, in1, in2) over plain bits b0, b1, b2, and the names
# of the wires that form the code word, in the code's wire order.
ENC = {
    "D": ([("x1", "b0", "b1")], ["b0", "x1"]),
    "L3a": ([("x1", "b0", "b1"), ("x2", "b0", "b2")], ["b0", "x1", "x2"]),
    "L3b": ([("t", "b0", "b1"), ("x2", "t", "b2")], ["b0", "b1", "x2"]),
    "L3c": ([("x1", "b0", "b1"), ("x2", "x1", "b2")], ["b0", "x1", "x2"]),
    "L3d": ([("x1", "b0", "b1"), ("x2", "b1", "b2")], ["b0", "x1", "x2"]),
    "L3e": ([("x0", "b0", "b1"), ("x1", "b0", "b2"), ("x2", "x0", "b2")],
            ["x0", "x1", "x2"]),
}

# Fixes: (wires set to 0, in this order; remaining free wires). After the fix the
# group's value must be the plain sum of the free wires.
FIX = {
    "L3a": ([0], [1, 2]),   # p = 0: value = (p^q) + (p^r) = q + r
    "D": ([0], [1]),        # p = 0: value = p^q = q
}

OUTPUTS = "P@0+P@1+P@2"

# id, inputs, search 2's "to=" (s_max) and "t=" (no circuit up to; -1 = never
# tried), and an optional fix route. Every block also gets the all-encoder route.
# Lines 502, 506, 981, 984, 987, 1462, 1465, 1467, 1943, 1946, 2449, 2452 of
# results/sum-enc-search-v2/stdout.txt, and two blocks results.json lists with
# no_circuit_up_to -1.
BLOCKS = [
    (1, "L3a@0+L3a@0", 9, 8, ["fix", "fix"]),
    (2, "L3a@0+P@0+D@0", 10, 8, ["fix", "keep", "fix"]),
    (3, "L3a@0+P@0+P@0+P@0", 11, -1, ["fix", "keep", "keep", "keep"]),
    (4, "L3b@0+L3b@0", 9, 8, None),
    (5, "L3b@0+P@0+D@0", 10, 8, None),
    (6, "L3b@0+P@0+P@0+P@0", 11, 8, None),
    (7, "L3c@0+L3c@0", 9, 8, None),
    (8, "L3c@0+P@0+D@0", 10, 8, None),
    (9, "L3c@0+P@0+P@0+P@0", 11, 8, None),
    (10, "L3d@0+L3d@0", 9, 8, None),
    (11, "L3d@0+P@0+D@0", 10, 8, None),
    (12, "L3d@0+P@0+P@0+P@0", 11, -1, None),
    (13, "L3e@0+P@0+D@0", 9, 8, None),
    (14, "L3e@0+P@0+P@0+P@0", 10, 8, None),
]


def n_bits(kind):
    return 1 + max(max(form) for form in CODES[kind])


def wires_of(kind, bits):
    out = []
    for form in CODES[kind]:
        v = 0
        for i in form:
            v ^= bits[i]
        out.append(v)
    return tuple(out)


def decode_table(kind):
    """Map each code word (tuple of wires) to its value; the code must be a
    bijection between plain bits and wires."""
    k = n_bits(kind)
    if len(CODES[kind]) != k:
        raise ValueError("code %s: wires and bits differ in number" % kind)
    table = {}
    for bits in product((0, 1), repeat=k):
        w = wires_of(kind, bits)
        if w in table:
            raise ValueError("code %s is not invertible" % kind)
        table[w] = sum(bits)
    return table


DECODE = dict((kind, decode_table(kind)) for kind in CODES)


def parse(spec):
    groups = []
    for part in spec.split("+"):
        kind, weight = part.split("@")
        if kind not in PHI:
            raise ValueError("unknown group kind %r" % (kind,))
        groups.append((kind, int(weight)))
    return groups


def s_max_of(inputs, outputs):
    diff = sum(PHI[k] for k, _ in inputs) - sum(PHI[k] for k, _ in outputs)
    return int(math.ceil(diff)) - 1


def run_encoder(kind, bits):
    gates, names = ENC[kind]
    env = dict(("b%d" % i, b) for i, b in enumerate(bits))
    for name, a, b in gates:
        env[name] = env[a] ^ env[b]
    return tuple(env[x] for x in names)


def check_encoder(kind):
    """Every plain-bit assignment must give a code word of value = sum of bits."""
    for bits in product((0, 1), repeat=n_bits(kind)):
        w = run_encoder(kind, bits)
        if DECODE[kind].get(w) != sum(bits):
            return False
    return True


def check_fix(kind):
    """The fixed and free wires split the code's wires; after the fix the value is
    the plain sum of the free wires; each fixed wire matters when it is fixed."""
    fixed, free = FIX[kind]
    n = len(CODES[kind])
    if sorted(fixed + free) != list(range(n)):
        return False
    for vals in product((0, 1), repeat=len(free)):
        w = [0] * n
        for i, v in zip(free, vals):
            w[i] = v
        if DECODE[kind][tuple(w)] != sum(vals):
            return False
    for pos, i in enumerate(fixed):
        earlier = fixed[:pos]
        matters = False
        for w in product((0, 1), repeat=n):
            if any(w[j] for j in earlier):
                continue
            flipped = list(w)
            flipped[i] ^= 1
            if DECODE[kind][tuple(w)] != DECODE[kind][tuple(flipped)]:
                matters = True
                break
        if not matters:
            return False
    return True


def enc_route(groups):
    return ["keep" if kind == "P" else "enc" for kind, _ in groups]


def route_counts(groups, route):
    """(m, gain, cost): plain bits fed, wires fixed, encoder gates."""
    m = gain = cost = 0
    for (kind, _), how in zip(groups, route):
        if how == "keep":
            if kind != "P":
                raise ValueError("only P groups are kept as they are")
            m += 1
        elif how == "enc":
            m += n_bits(kind)
            cost += len(ENC[kind][0])
        elif how == "fix":
            fixed, free = FIX[kind]
            m += len(free)
            gain += len(fixed)
        else:
            raise ValueError("unknown treatment %r" % (how,))
    return m, gain, cost


def check_route(groups, route):
    """Exhaustive: for every assignment of the plain bits the route feeds, the
    block's input wires (encoded or with fixed wires) carry total value equal to
    the plain count. Then the block, restricted and precomposed, computes SUM_m."""
    parts = []
    for (kind, _), how in zip(groups, route):
        if how == "keep":
            parts.append(("keep", kind, 1))
        elif how == "enc":
            parts.append(("enc", kind, n_bits(kind)))
        else:
            parts.append(("fix", kind, len(FIX[kind][1])))
    m = sum(p[2] for p in parts)
    for bits in product((0, 1), repeat=m):
        pos = 0
        total = 0
        for how, kind, k in parts:
            chunk = bits[pos:pos + k]
            pos += k
            if how == "keep":
                total += chunk[0]
            elif how == "enc":
                total += DECODE[kind][run_encoder(kind, chunk)]
            else:
                fixed, free = FIX[kind]
                w = [0] * len(CODES[kind])
                for i, v in zip(free, chunk):
                    w[i] = v
                total += DECODE[kind][tuple(w)]
        if total != sum(bits):
            return False
    return True


def sum_size(m, s6):
    return {4: S4, 5: S5, 6: s6}[m]


def analyse(block, s6=S6_LB):
    sid, ins, s_max_listed, sat_upto, fix_route = block
    groups = parse(ins)
    s_max = s_max_of(groups, parse(OUTPUTS))
    routes = [enc_route(groups)] + ([fix_route] if fix_route else [])
    rows = []
    for r in routes:
        m, gain, cost = route_counts(groups, r)
        rows.append({"route": r, "m": m, "gain": gain, "cost": cost,
                     "bound": sum_size(m, s6) + gain - cost})
    lb = max(r["bound"] for r in rows)
    if lb > s_max:
        status = "closed"
    else:
        need = None
        for v in range(s6 + 1, 40):
            if max(sum_size(r["m"], v) + r["gain"] - r["cost"] for r in rows) > s_max:
                need = v
                break
        status = "closed_if_SUM6_ge_%d" % need
    lo = max(lb, sat_upto + 1)
    window = [lo, s_max] if lo <= s_max else None
    return {
        "id": sid,
        "inputs": ins,
        "outputs": OUTPUTS,
        "s_max": s_max,
        "s_max_listed": s_max_listed,
        "sat_no_circuit_up_to": sat_upto,
        "routes": rows,
        "lb": lb,
        "status": status,
        "window": window,
        "sum6_size_if_profitable": s_max + rows[0]["cost"],
    }


def table(s6=S6_LB):
    return [analyse(b, s6) for b in BLOCKS]


def counts_of(rows):
    counts = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return counts


def main():
    rows = table()
    for block, row in zip(BLOCKS, rows):
        groups = parse(block[1])
        row["routes_checked"] = all(check_route(groups, r["route"]) for r in row["routes"])
    print(json.dumps({
        "facts": {"S4": S4, "S5": S5, "S6_lower_bound": S6_LB},
        "encoders_checked": dict((k, check_encoder(k)) for k in sorted(ENC)),
        "fixes_checked": dict((k, check_fix(k)) for k in sorted(FIX)),
        "counts": counts_of(rows),
        "blocks": rows,
    }, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
