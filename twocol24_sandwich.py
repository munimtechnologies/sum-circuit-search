"""twocol24_sandwich.py - the sandwich bound applied to the 24 two-column shapes
that search 3 (job sum-twocol-search-v1) left open.

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name;
no human has checked it yet. Licence: Apache-2.0.

Search 3 (GRADE-TWOCOL-2026-12-04.md) decided 1,925 of 1,949 block shapes that read
two adjacent columns; 24 stopped on time limits. A block B reads P (plain bit) and D
(pair (p, p XOR q), value p + q) inputs at weights 0 and 1 and writes P/D groups at
weights 0, 1, 2. Put one pairing XOR in front of every D input and a decoder of DEC
gates behind the outputs: the result computes the bit-addition function

    BA(a, b) = (sum of a bits of weight 1) + 2 * (sum of b bits of weight 2)

in binary, where a counts the weight-0 input bits (a D input counts as 2) and b the
weight-1 input bits. So

    size(B) >= L(a, b) - #D_in - DEC(out),

where L(a, b) is any lower bound for size(BA(a, b)). B is profitable (could lower
4.5n) only if size(B) <= s_max = ceil(phi(in) - phi(out)) - 1 with phi(P) = 9/2 and
phi(D) = 8. The shape is closed when L(a, b) - #D_in - DEC > s_max, i.e. when
L(a, b) >= threshold = s_max + 1 + #D_in + DEC.

Lower bounds L(a, b) used (THEORY-TWOCOL-OPEN24.md has the arguments):
  (5, 1): 12  size(SUM_5) + 1, fixing the weight-1 bit to 0 removes a gate
  (4, 2): 11  size(SUM_4) + 2, fixing both weight-1 bits to 0
  (3, 3): 10  fix one weight-0 bit to 0 (one gate), then identify the other two
              weight-0 bits: u + u = 2u, so the circuit counts 4 bits at weight 2
  (2, 4): 11  identify the two weight-0 bits: the circuit counts 5 bits at weight 2
  (1, 5): 11  set the weight-0 bit to 0: the circuit counts 5 bits at weight 2
Facts: size(SUM_4) = 9, size(SUM_5) = 11 (exact sizes listed by Kulikov, Pechenev and
Slezkin, arXiv:2102.12579; SUM_4 = 9 also re-checked by job sum4-sandwich-v2).

Every decoder is checked exhaustively on every output assignment whose value is at
most a + 2b, which is every assignment a correct block can produce.

Run: python twocol24_sandwich.py  (prints the table as JSON; stdlib only)
"""
import json
import math
from fractions import Fraction
from itertools import product

PHI = {"P": Fraction(9, 2), "D": Fraction(8)}
S4 = 9
S5 = 11

OPS = {
    "XOR": lambda a, b: a ^ b,
    "AND": lambda a, b: a & b,
    "OR": lambda a, b: a | b,
    "ANDN": lambda a, b: a & (1 - b),  # a AND NOT b: one two-input gate
}

LB = {
    (5, 1): (S5 + 1, "size(SUM_5) + 1: fix the weight-1 bit to 0 (gate elimination)"),
    (4, 2): (S4 + 2, "size(SUM_4) + 2: fix both weight-1 bits to 0 (gate elimination)"),
    (3, 3): (S4 + 1, "fix one weight-0 bit to 0 (one gate), identify the other two "
                     "weight-0 bits: the rest counts 4 bits, size(SUM_4) = 9"),
    (2, 4): (S5, "identify the two weight-0 bits: the rest counts 5 bits, size(SUM_5) = 11"),
    (1, 5): (S5, "set the weight-0 bit to 0: the rest counts 5 bits, size(SUM_5) = 11"),
}
LB_VALUES = dict((k, v[0]) for k, v in LB.items())

# Decoders. Output group i is wire "g<i>" if it is a plain bit P, and the two
# wires "g<i>p", "g<i>x" if it is a pair D = (p, p XOR q) with value p + q.
# A decoder is (gates, ys): gates are (name, op, in1, in2); ys names the wires
# carrying the binary value, least significant bit first.

# P@0 + D@1 + P@2, value up to 9: unpair at weight 1; the pair's carry e and the
# weight-2 bit are added by a half adder.
DEC_P_D_P4 = ([("e", "ANDN", "g1p", "g1x"),
               ("y2", "XOR", "e", "g2"),
               ("y3", "AND", "e", "g2")],
              ["g0", "g1x", "y2", "y3"])

# P@0 + P@1 + D@1, value up to 7: Stockmeyer's 4-gate block at weight 1.
DEC_P_PD = ([("y1", "XOR", "g1", "g2x"),
             ("t", "XOR", "g2p", "g1"),
             ("u", "AND", "g2x", "t"),
             ("y2", "XOR", "g2p", "u")],
            ["g0", "y1", "y2"])

# P@0 + P@0 + P@1 + P@2, value up to 7: two half adders; the last carry and the
# weight-2 bit are never both 1 (that would be 8).
DEC_PP_P_P = ([("y0", "XOR", "g0", "g1"),
               ("e", "AND", "g0", "g1"),
               ("y1", "XOR", "e", "g2"),
               ("f", "AND", "e", "g2"),
               ("y2", "OR", "g3", "f")],
              ["y0", "y1", "y2"])

# P@0 + P@0 + P@1 + P@2, value up to 8: three half adders.
DEC_PP_P_P4 = ([("y0", "XOR", "g0", "g1"),
                ("e", "AND", "g0", "g1"),
                ("y1", "XOR", "e", "g2"),
                ("f", "AND", "e", "g2"),
                ("y2", "XOR", "g3", "f"),
                ("y3", "AND", "g3", "f")],
               ["y0", "y1", "y2", "y3"])

# P@0 + P@1 + P@1 + P@1, value up to 7: a full adder at weight 1.
DEC_P_PPP = ([("s", "XOR", "g1", "g2"),
              ("y1", "XOR", "s", "g3"),
              ("a1", "AND", "g1", "g2"),
              ("a2", "AND", "s", "g3"),
              ("y2", "OR", "a1", "a2")],
             ["g0", "y1", "y2"])

# P@0 + P@1 + P@1 + P@2, value up to 7: a half adder at weight 1 whose carry is
# never 1 together with the weight-2 bit.
DEC_P_PP_P = ([("y1", "XOR", "g1", "g2"),
               ("a", "AND", "g1", "g2"),
               ("y2", "OR", "a", "g3")],
              ["g0", "y1", "y2"])

# P@0 + P@1 + P@1 + P@2, value up to 9: two half adders.
DEC_P_PP_P4 = ([("y1", "XOR", "g1", "g2"),
                ("a", "AND", "g1", "g2"),
                ("y2", "XOR", "a", "g3"),
                ("y3", "AND", "a", "g3")],
               ["g0", "y1", "y2", "y3"])

# P@0 + P@1 + P@2 + P@2, value up to 11: one half adder at weight 2.
DEC_P_P_PP = ([("y2", "XOR", "g2", "g3"),
               ("y3", "AND", "g2", "g3")],
              ["g0", "g1", "y2", "y3"])

# D@0 + P@1 + P@2, value up to 7: unpair, half adder at weight 1, OR into weight 2.
DEC_D_P_P = ([("e", "ANDN", "g0p", "g0x"),
              ("y1", "XOR", "e", "g1"),
              ("f", "AND", "e", "g1"),
              ("y2", "OR", "g2", "f")],
             ["g0x", "y1", "y2"])

# D@0 + P@1 + P@2, value up to 8: unpair, then two half adders.
DEC_D_P_P4 = ([("e", "ANDN", "g0p", "g0x"),
               ("y1", "XOR", "e", "g1"),
               ("f", "AND", "e", "g1"),
               ("y2", "XOR", "g2", "f"),
               ("y3", "AND", "g2", "f")],
              ["g0x", "y1", "y2", "y3"])

# P@0 + D@0 + P@2, value up to 7: Stockmeyer at weight 0; weight 2 passes through.
DEC_PD_P = ([("y0", "XOR", "g0", "g1x"),
             ("t", "XOR", "g1p", "g0"),
             ("u", "AND", "g1x", "t"),
             ("y1", "XOR", "g1p", "u")],
            ["y0", "y1", "g2"])

# P@0 + D@1 + P@2, value up to 7: the pair's carry and the weight-2 bit are never
# both 1.
DEC_P_D_P = ([("e", "ANDN", "g1p", "g1x"),
              ("y2", "OR", "e", "g2")],
             ["g0", "g1x", "y2"])

# P@0 + P@1 + D@2, value up to 7: the pair at weight 2 holds at most 1, so its
# XOR wire is the top bit. No gates.
DEC_P_P_D = ([], ["g0", "g1", "g2x"])

# P@0 + P@1 + D@2, value up to 11: unpair at weight 2 (one gate).
DEC_P_P_D4 = ([("y3", "ANDN", "g2p", "g2x")],
              ["g0", "g1", "g2x", "y3"])

# Plain binary outputs.
DEC_BIN = ([], ["g0", "g1", "g2"])

# id, inputs, outputs, search 3's "no circuit up to" (t= in its stdout.txt),
# decoder. Shapes in the order of the "timeout" lines of
# results/sum-twocol-search-v1/stdout.txt.
SHAPES = [
    (1, "P@0+D@0+P@1+P@1+P@1", "P@0+D@1+P@2", 7, DEC_P_D_P4),
    (2, "P@0+P@0+P@0+D@0+P@1", "P@0+P@1+D@1", 7, DEC_P_PD),
    (3, "P@0+P@0+P@0+P@0+P@0+P@1", "P@0+P@0+P@1+P@2", 7, DEC_PP_P_P),
    (4, "P@0+P@0+P@0+P@0+P@0+P@1", "P@0+P@1+P@1+P@1", 7, DEC_P_PPP),
    (5, "P@0+P@0+P@0+P@0+P@0+P@1", "P@0+P@1+P@1+P@2", 7, DEC_P_PP_P),
    (6, "P@0+P@0+P@0+P@0+P@1+P@1", "P@0+P@0+P@1+P@2", 7, DEC_PP_P_P4),
    (7, "P@0+P@0+P@0+P@0+P@1+P@1", "P@0+P@1+P@1+P@2", 7, DEC_P_PP_P4),
    (8, "P@0+P@0+P@0+P@1+P@1+P@1", "P@0+P@1+P@1+P@2", 7, DEC_P_PP_P4),
    (9, "P@0+P@1+P@1+P@1+P@1+P@1", "P@0+P@1+P@2+P@2", 7, DEC_P_P_PP),
    (10, "P@0+P@0+P@0+P@0+P@0+P@1", "D@0+P@1+P@2", 8, DEC_D_P_P),
    (11, "P@0+P@0+P@0+P@0+P@0+P@1", "P@0+D@0+P@2", 8, DEC_PD_P),
    (12, "P@0+P@0+P@0+P@0+P@0+P@1", "P@0+D@1+P@2", 8, DEC_P_D_P),
    (13, "P@0+P@0+P@0+P@0+P@0+P@1", "P@0+P@1+D@1", 7, DEC_P_PD),
    (14, "P@0+P@0+P@0+P@0+P@0+P@1", "P@0+P@1+D@2", 8, DEC_P_P_D),
    (15, "P@0+P@0+P@0+P@0+P@1+P@1", "D@0+P@1+P@2", 8, DEC_D_P_P4),
    (16, "P@0+P@0+P@0+P@0+P@1+P@1", "P@0+D@1+P@2", 6, DEC_P_D_P4),
    (17, "P@0+P@0+P@0+P@0+P@1+P@1", "P@0+P@1+D@2", 8, DEC_P_P_D4),
    (18, "P@0+P@0+P@0+P@1+P@1+P@1", "P@0+D@1+P@2", 8, DEC_P_D_P4),
    (19, "P@0+P@0+P@0+P@1+P@1+P@1", "P@0+P@1+D@2", 8, DEC_P_P_D4),
    (20, "P@0+P@0+P@1+P@1+P@1+P@1", "P@0+P@1+D@2", 8, DEC_P_P_D4),
    (21, "P@0+D@0+D@0+P@1", "P@0+P@1+P@2", 8, DEC_BIN),
    (22, "P@0+P@1+P@1+P@1+P@1+P@1", "P@0+P@1+D@2", 8, DEC_P_P_D4),
    (23, "P@0+P@0+P@0+D@0+P@1", "P@0+P@1+P@2", 8, DEC_BIN),
    (24, "P@0+P@0+P@0+P@0+P@0+P@1", "P@0+P@1+P@2", 8, DEC_BIN),
]


def parse(spec):
    groups = []
    for part in spec.split("+"):
        kind, weight = part.split("@")
        if kind not in PHI:
            raise ValueError("unknown group kind %r" % (kind,))
        groups.append((kind, int(weight)))
    return groups


def composite(inputs):
    """(a, b, #D): weight-0 bits, weight-1 bits (a D input is 2 bits), D inputs."""
    a = b = n_d = 0
    for kind, weight in inputs:
        units = 1 if kind == "P" else 2
        if kind == "D":
            n_d += 1
        if weight == 0:
            a += units
        elif weight == 1:
            b += units
        else:
            raise ValueError("two-column inputs have weight 0 or 1")
    return a, b, n_d


def s_max_of(inputs, outputs):
    diff = sum(PHI[k] for k, _ in inputs) - sum(PHI[k] for k, _ in outputs)
    return int(math.ceil(diff)) - 1


def wire_names(groups):
    names = []
    for i, (kind, _) in enumerate(groups):
        if kind == "P":
            names.append("g%d" % i)
        else:
            names.extend(["g%dp" % i, "g%dx" % i])
    return names


def group_value(groups, env):
    value = 0
    for i, (kind, weight) in enumerate(groups):
        if kind == "P":
            value += env["g%d" % i] << weight
        else:
            p, x = env["g%dp" % i], env["g%dx" % i]
            value += (p + (p ^ x)) << weight
    return value


def check_decoder(max_value, groups, gates, ys):
    """Return (ok, counterexample). ok also requires every value 0..max_value to
    occur, so the decoder is checked on the whole range a block can produce."""
    names = wire_names(groups)
    seen = set()
    for bits in product((0, 1), repeat=len(names)):
        env = dict(zip(names, bits))
        value = group_value(groups, env)
        if value > max_value:
            continue  # a correct block never outputs this
        for out, op, a, b in gates:
            env[out] = OPS[op](env[a], env[b])
        got = sum(env[y] << j for j, y in enumerate(ys))
        if got != value:
            return False, {"bits": list(bits), "value": value, "decoded": got}
        seen.add(value)
    if seen != set(range(max_value + 1)):
        return False, {"missing_values": sorted(set(range(max_value + 1)) - seen)}
    return True, None


def analyse(shape, lb_values=None):
    sid, ins, outs, sat_upto, (gates, ys) = shape
    lb_values = lb_values or LB_VALUES
    inputs = parse(ins)
    groups = parse(outs)
    a, b, n_d = composite(inputs)
    s_max = s_max_of(inputs, groups)
    dec = len(gates)
    lb_comp = lb_values[(a, b)]
    lb = lb_comp - n_d - dec
    threshold = s_max + 1 + n_d + dec
    if lb > s_max:
        status = "closed"
    else:
        status = "closed_if_L%d_%d_ge_%d" % (a, b, threshold)
    lo = max(lb, sat_upto + 1)
    window = [lo, s_max] if lo <= s_max else None
    return {
        "id": sid,
        "inputs": ins,
        "outputs": outs,
        "a": a,
        "b": b,
        "max_value": a + 2 * b,
        "n_d_in": n_d,
        "s_max": s_max,
        "sat_no_circuit_up_to": sat_upto,
        "dec": dec,
        "lb_composite": lb_comp,
        "lb_sandwich": lb,
        "threshold": threshold,
        "status": status,
        "window": window,
    }


def table(lb_values=None):
    return [analyse(s, lb_values) for s in SHAPES]


def counts_of(rows):
    counts = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return counts


def main():
    rows = table()
    for shape, row in zip(SHAPES, rows):
        gates, ys = shape[4]
        ok, bad = check_decoder(row["max_value"], parse(shape[2]), gates, ys)
        row["decoder_checked"] = ok
        if not ok:
            row["decoder_counterexample"] = bad
    print(json.dumps({
        "facts": {"S4": S4, "S5": S5,
                  "lower_bounds": dict(("%d,%d" % k, {"value": v[0], "why": v[1]})
                                       for k, v in sorted(LB.items()))},
        "counts": counts_of(rows),
        "shapes": rows,
    }, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
