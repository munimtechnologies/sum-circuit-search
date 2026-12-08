# Review notes: Lemma E, Lemma 0' and the restrictions in extcore.Ext (2026-12-08)

Apache-2.0 (code) / CC BY 4.0 (text). Written by AI agents working in MV2's name (MV2, Munim, Inc.).
**This is not an expert review.** It records one more pass by an AI agent over the hand arguments that
size(SUM_6) >= 14 rests on (GRADE-F51-CERT-2026-12-08.md), so a human reviewer can see what was checked
and where to look hardest.

Notation: F(k,c) = 3-bit binary value of c + (number of ones among k bits); G(k,c) = its size over all
two-input gates, with free output negation.

## Lemma 0' (THEORY-SUM6-ADDENDUM.md): G(n,c) >= 2 + max(G(n-1,c), G(n-1,c+1)), c + n <= 7

1. The first gate of an optimal circuit (in a topological order) reads two distinct inputs x, y. If
   both had fan-out 1, everything would see (x, y) only through one bit, but with the other inputs at 0
   the pairs (0,0), (0,1), (1,1) must give the three distinct values c, c+1, c+2. So some input x has
   two or more readers.
2. Fixing x = d turns each reader into a constant or a literal of its other operand; both readers can be
   deleted (their readers rewired, negations absorbed into two-input gates or into free output negation).
   A deleted gate that was an output becomes a literal or constant output. For the functions used, no
   output bit of F(n-1, c+d) is constant (checked for F(4,1), F(4,2), F(5,0), F(5,1), F(6,0), F(6,1)).
3. So G(n-1, c+d) <= size - 2 for both d. Point checked: the two readers are distinct gates, and if one
   reads the other the argument still removes both.

## Lemma E (THEORY-F51-EXT.md), the case used: n = 5, c = 1, s = 11

Hypotheses: G(4,1) >= 9 and G(4,2) >= 9 (certified, GRADE-CERT-2026-12-03.md, and duality
G(k,c) = G(k, 7-k-c)); G(5,1) >= 11 (Lemma 0'); no output bit of F(4,1) or F(4,2) is constant (values
1..5 and 2..6: each of the three bits takes both values).

Steps checked in this pass:
- An 11-gate circuit C for F(5,1) is optimal, so every gate is non-degenerate, reads two different
  signals, and is used. Fixing any input deletes at most 2 gates (else G(4,1+d) <= 8).
- Some input x has exactly two readers g, g' (two or more by Lemma 0' step 1; three would delete 3).
- g is XOR-type. Otherwise g is constant for some d. It is then not an output (that output bit of
  F(4,1+d) would be constant), so it has a reader h, which also goes. If h is not g', three gates go.
  If h = g' is g's only reader, g' depends only on (x, a), and one gate replaces g and g'. Same for g'.
- a != g' (else g is a literal of b, so degenerate), b != g, and a != b (else g' = g or its negation,
  a duplicate).
- At x = 0, g = a XOR e and g' = b XOR e'. Rewiring their readers and outputs to a, b gives a 9-gate C'
  for F(4,1). At x = 1, exactly those rewired edges and outputs see the complement, so C' with those
  flips computes F(4,2). The flipped edges leave at most two signals (a and b). The converse holds by
  evaluation (add g = a XOR x, g' = b XOR x).
- A reader of g that also reads a would read a twice in C'. That would let C' be shortened to 8 gates,
  so it cannot happen (consistent with the no_double clause).

## Are the extra clauses of extcore.Ext sound for C'?

C' has 9 = G(4,1) gates, so it is optimal for F(4,1):
- **non-degenerate, normalised gates (f(0,0) = 0), no gate reads a signal twice, all_used:** these follow
  from optimality plus free negation. Pushing a gate's negation into its readers and outputs leaves the
  flip set unchanged, because a flip is a complement between the two phases, and the same negation is
  absorbed in both.
- **first_pair (gate 0 reads inputs 0 and 1) together with colex (consecutive gates i, i+1, where i+1 does
  not read i, have non-decreasing operand pairs in the pairs_for order):** F(4,1) and F(4,2) are
  symmetric, so the inputs (and with them the flip set) may be permuted so that some gate reading two
  inputs reads (0, 1). Then build the gate order greedily: always place the available gate (both operands
  already placed) whose operand pair comes first. The first gate placed has pair (0, 1). A gate that
  becomes available only after gate t is placed reads gate t, whose index is larger than any operand
  before it. By the prefix property of pairs_for, its pair therefore comes after every pair that uses
  only earlier signals. So the sequence of pairs never decreases, which is stronger than the clause asks.
  Reordering gates and renaming inputs keeps edges and flips, so the flip structure is preserved.

**Where a human reviewer should look hardest:** (1) whether "delete the readers of a fixed input"
can ever fail in the multi-output model (for example, when a reader is an output that becomes a literal
of an input; we believe free output negation and literal outputs make this harmless); (2) that both
encoders allow every place a and b can sit (inputs or gates, before or after each other); the SAT
controls (an 11-gate SUM_5 through the same lemma in each encoder, and agreement with G(4,1) = 9) test
this only on satisfiable cases.
