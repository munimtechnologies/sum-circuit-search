"""open22_sandwich.py - the sandwich bound applied to the 22 shapes search 1 left open.

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name;
no human has checked it yet. Licence: Apache-2.0.

Search 1 (job sum-circuit-search-v1) left 22 one-column P/D block shapes open on
time limits (results/sum-circuit-search-v1/GRADE-2026-12-02.md). For each one this
file gives an explicit decoder: a small circuit of two-input gates that turns the
block's outputs into the binary count. The sandwich bound of THEORY-BLOCKS.md then
says, for a block B on k input units with #D pair inputs,

    size(B) >= size(SUM_k) - #D - DEC(out)

(pair the inputs with one XOR each, run B, decode: the result counts k bits).
Every decoder is checked here exhaustively on every output assignment whose value
is at most k, which is every assignment a correct block can produce.

A block is profitable only if size(B) <= s_max, the largest size below
phi(in) - phi(out) with phi(P) = 9/2 and phi(D) = 8. So a shape is closed when
size(SUM_k) - #D - DEC > s_max, and in general it is closed as soon as
size(SUM_k) >= threshold = s_max + 1 + #D + DEC.

Facts used: size(SUM_5) = 11 (exhaustive, Knuth TAOCP 7.1.2; Kulikov, Pechenev and
Slezkin, arXiv:2102.12579) and size(SUM_6) >= 13 (one gate-elimination step,
THEORY-SUM6.md, Lemma 0). The three new closures need only size(SUM_6) >= 12.

Run: python open22_sandwich.py  (prints the table as JSON; stdlib only)
"""
import json
import math
from fractions import Fraction
from itertools import product

PHI = {"P": Fraction(9, 2), "D": Fraction(8)}
S_LOW = {5: 11, 6: 13}
S6_UPPER = 16  # best published SUM_6 circuit (arXiv:2102.12579)

OPS = {
    "XOR": lambda a, b: a ^ b,
    "AND": lambda a, b: a & b,
    "OR": lambda a, b: a | b,
    "ANDN": lambda a, b: a & (1 - b),  # a AND NOT b: one two-input gate
}

# Decoders. Output group i is wire "g<i>" if it is a plain bit P, and the two
# wires "g<i>p", "g<i>x" if it is a pair D = (p, p XOR q) with value p + q.
# A decoder is (gates, ys): gates are (name, op, in1, in2); ys names the wires
# carrying the binary count, least significant bit first.

# D@0 + D@1: unpair the low pair, then add its carry c to the high pair
# (parity c^x1; majority via x1 ? c : p1).
DEC_DD = ([("c", "ANDN", "g0p", "g0x"),
           ("y1", "XOR", "c", "g1x"),
           ("t", "XOR", "g1p", "c"),
           ("u", "AND", "g1x", "t"),
           ("y2", "XOR", "g1p", "u")],
          ["g0x", "y1", "y2"])

# D@0 + P@1 + P@1: unpair, then a full adder at weight 1.
DEC_D_PP = ([("c", "ANDN", "g0p", "g0x"),
             ("s", "XOR", "g1", "g2"),
             ("y1", "XOR", "s", "c"),
             ("a1", "AND", "g1", "g2"),
             ("a2", "AND", "s", "c"),
             ("y2", "OR", "a1", "a2")],
            ["g0x", "y1", "y2"])

# P@0 + P@1 + D@1: Stockmeyer's 4-gate block at weight 1.
DEC_P_PD = ([("y1", "XOR", "g1", "g2x"),
             ("t", "XOR", "g2p", "g1"),
             ("u", "AND", "g2x", "t"),
             ("y2", "XOR", "g2p", "u")],
            ["g0", "y1", "y2"])

# P@0 + P@0 + D@1: half adder at weight 0, then Stockmeyer at weight 1.
DEC_PP_D = ([("y0", "XOR", "g0", "g1"),
             ("c", "AND", "g0", "g1"),
             ("y1", "XOR", "c", "g2x"),
             ("t", "XOR", "g2p", "c"),
             ("u", "AND", "g2x", "t"),
             ("y2", "XOR", "g2p", "u")],
            ["y0", "y1", "y2"])

# P@0 + P@0 + P@1 + P@2: two half adders; the last carry and the weight-2 bit
# are never both 1 (that would mean a count of 8).
DEC_PP_P_P = ([("y0", "XOR", "g0", "g1"),
               ("e", "AND", "g0", "g1"),
               ("y1", "XOR", "e", "g2"),
               ("f", "AND", "e", "g2"),
               ("y2", "OR", "g3", "f")],
              ["y0", "y1", "y2"])

# P@0 + P@0 + P@1 + P@1: half adder, then a full adder.
DEC_PP_PP = ([("y0", "XOR", "g0", "g1"),
              ("e", "AND", "g0", "g1"),
              ("s", "XOR", "g2", "g3"),
              ("y1", "XOR", "s", "e"),
              ("a1", "AND", "g2", "g3"),
              ("a2", "AND", "s", "e"),
              ("y2", "OR", "a1", "a2")],
             ["y0", "y1", "y2"])

# P@0 + P@1 + P@1 + P@1: a full adder at weight 1.
DEC_P_PPP = ([("s", "XOR", "g1", "g2"),
              ("y1", "XOR", "s", "g3"),
              ("a1", "AND", "g1", "g2"),
              ("a2", "AND", "s", "g3"),
              ("y2", "OR", "a1", "a2")],
             ["g0", "y1", "y2"])

# P@0 + P@1 + P@1 + P@2: a half adder at weight 1 whose carry is never 1
# together with the weight-2 bit (count <= 6).
DEC_P_PP_P = ([("y1", "XOR", "g1", "g2"),
               ("a", "AND", "g1", "g2"),
               ("y2", "OR", "a", "g3")],
              ["g0", "y1", "y2"])

# P@0 + D@1 (five inputs): unpair at weight 1.
DEC_P_D = ([("y2", "ANDN", "g1p", "g1x")],
           ["g0", "g1x", "y2"])

# D@0 + P@1 + P@2: unpair, half adder at weight 1, OR into weight 2.
DEC_D_P_P = ([("e", "ANDN", "g0p", "g0x"),
              ("y1", "XOR", "e", "g1"),
              ("f", "AND", "e", "g1"),
              ("y2", "OR", "g2", "f")],
             ["g0x", "y1", "y2"])

# P@0 + D@1 + P@2: the pair's carry and the weight-2 bit are never both 1.
DEC_P_D_P = ([("e", "ANDN", "g1p", "g1x"),
              ("y2", "OR", "e", "g2")],
             ["g0", "g1x", "y2"])

# P@0 + D@0 + P@2: Stockmeyer at weight 0; weight 2 passes through.
DEC_PD_P = ([("y0", "XOR", "g0", "g1x"),
             ("t", "XOR", "g1p", "g0"),
             ("u", "AND", "g1x", "t"),
             ("y1", "XOR", "g1p", "u")],
            ["y0", "y1", "g2"])

# P@0 + P@1 + D@2: the pair at weight 2 holds at most 1 (count <= 6), so its
# XOR wire already is the top bit. No gates at all.
DEC_P_P_D = ([], ["g0", "g1", "g2x"])

# Plain binary outputs.
DEC_BIN = ([], ["g0", "g1", "g2"])

# id, plain inputs, pair inputs, outputs, search-1 "no circuit up to",
# decoder, which earlier note already covered the shape.
SHAPES = [
    (1, 2, 2, "D@0+D@1", 7, DEC_DD, "new"),
    (2, 4, 1, "D@0+P@1+P@1", 7, DEC_D_PP, "new"),
    (3, 4, 1, "P@0+P@1+D@1", 7, DEC_P_PD, "thm3"),
    (4, 4, 1, "P@0+P@0+D@1", 7, DEC_PP_D, "new"),
    (5, 6, 0, "P@0+P@0+P@1+P@2", 7, DEC_PP_P_P, "new"),
    (6, 6, 0, "P@0+P@0+P@1+P@1", 7, DEC_PP_PP, "new"),
    (7, 6, 0, "P@0+P@1+P@1+P@1", 7, DEC_P_PPP, "thm3"),
    (8, 6, 0, "P@0+P@1+P@1+P@2", 7, DEC_P_PP_P, "new"),
    (9, 5, 0, "P@0+D@1", 8, DEC_P_D, "grade-note-1"),
    (10, 4, 1, "D@0+D@1", 8, DEC_DD, "new"),
    (11, 6, 0, "D@0+P@1+P@2", 8, DEC_D_P_P, "new"),
    (12, 6, 0, "D@0+P@1+P@1", 8, DEC_D_PP, "new"),
    (13, 6, 0, "P@0+D@1+P@2", 8, DEC_P_D_P, "new"),
    (14, 6, 0, "P@0+D@0+P@2", 8, DEC_PD_P, "new"),
    (15, 6, 0, "P@0+P@1+D@1", 7, DEC_P_PD, "thm3"),
    (16, 6, 0, "P@0+P@0+D@1", 7, DEC_PP_D, "new"),
    (17, 6, 0, "P@0+P@1+D@2", 8, DEC_P_P_D, "new"),
    (18, 0, 3, "P@0+P@1+P@2", 8, DEC_BIN, "thm3"),
    (19, 6, 0, "D@0+D@1", 7, DEC_DD, "new"),
    (20, 2, 2, "P@0+P@1+P@2", 8, DEC_BIN, "thm3"),
    (21, 4, 1, "P@0+P@1+P@2", 8, DEC_BIN, "thm3"),
    (22, 6, 0, "P@0+P@1+P@2", 8, DEC_BIN, "thm3"),
]


def parse_out(spec):
    groups = []
    for part in spec.split("+"):
        kind, weight = part.split("@")
        groups.append((kind, int(weight)))
    return groups


def wire_names(groups):
    names = []
    for i, (kind, _) in enumerate(groups):
        if kind == "P":
            names.append("g%d" % i)
        else:
            names.extend(["g%dp" % i, "g%dx" % i])
    return names


def check_decoder(k, groups, gates, ys):
    """Return (ok, counterexample). ok also requires every count 0..k to occur."""
    names = wire_names(groups)
    seen = set()
    for bits in product((0, 1), repeat=len(names)):
        env = dict(zip(names, bits))
        value = 0
        for i, (kind, weight) in enumerate(groups):
            if kind == "P":
                value += env["g%d" % i] << weight
            else:
                p, x = env["g%dp" % i], env["g%dx" % i]
                value += (p + (p ^ x)) << weight
        if value > k:
            continue  # a correct block never outputs this
        for out, op, a, b in gates:
            env[out] = OPS[op](env[a], env[b])
        got = sum(env[y] << j for j, y in enumerate(ys))
        if got != value:
            return False, {"bits": bits, "value": value, "decoded": got}
        seen.add(value)
    if seen != set(range(k + 1)):
        return False, {"missing_values": sorted(set(range(k + 1)) - seen)}
    return True, None


def analyse(shape, s_low=None):
    sid, n_p, n_d, out, sat_upto, (gates, ys), prior = shape
    s_low = s_low or S_LOW
    k = n_p + 2 * n_d
    groups = parse_out(out)
    phi_in = n_p * PHI["P"] + n_d * PHI["D"]
    phi_out = sum(PHI[kind] for kind, _ in groups)
    s_max = math.ceil(phi_in - phi_out) - 1
    dec = len(gates)
    lb = s_low[k] - n_d - dec
    threshold = s_max + 1 + n_d + dec
    if lb > s_max:
        status = "closed"
    else:
        status = "closed_if_S%d_ge_%d" % (k, threshold)
    lo = max(lb, sat_upto + 1)
    window = [lo, s_max] if lo <= s_max else None
    return {
        "id": sid,
        "inputs": "+".join(["P"] * n_p + ["D"] * n_d),
        "outputs": out,
        "k": k,
        "n_d_in": n_d,
        "s_max": s_max,
        "sat_no_circuit_up_to": sat_upto,
        "dec": dec,
        "lb_sandwich": lb,
        "threshold": threshold,
        "status": status,
        "window": window,
        "prior": prior,
    }


def table(s_low=None):
    return [analyse(s, s_low) for s in SHAPES]


def main():
    rows = table()
    for shape, row in zip(SHAPES, rows):
        ok, bad = check_decoder(row["k"], parse_out(shape[3]), shape[5][0], shape[5][1])
        row["decoder_checked"] = ok
        if not ok:
            row["decoder_counterexample"] = bad
    counts = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    print(json.dumps({"facts": {"S5": 11, "S6_lower": 13, "S6_upper": S6_UPPER},
                      "counts": counts, "shapes": rows}, indent=1))


if __name__ == "__main__":
    main()
