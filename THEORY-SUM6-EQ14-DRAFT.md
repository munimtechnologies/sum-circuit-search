# DRAFT: what a 14-gate SUM_6 circuit must look like (equality case of Lemma 0')

Draft, 2026-12-08. Written by AI agents working in MV2's name (MV2, Munim, Inc.). Hand argument; no
human expert and no second agent has checked it. Section 1 is a one-line proof; Section 2 is incomplete
(Case B sub-cases are not all worked out). Apache-2.0 (code) / CC BY 4.0 (text).

Notation as in the repo: basis B2 (all two-input gates), output negation free, F(n,c) = 3-bit binary
value of c + (number of ones among n bits), G(n,c) its circuit size, SUM_n = F(n,0). Used: SUM_5 = 11
(arXiv:2102.12579), G(4,1) = G(4,2) = 9 (certified, GRADE-CERT-2026-12-03.md), G(5,1) = 12
(lower bound: Lemma E + f51-cert-v1; upper bound: GRADE-SUM6-UB-2026-12-08.md), SUM_6 >= 14 (Lemma 0').

## 1. Duality

For 0 <= c and n + c <= 7: G(n, c) = G(n, 7 - n - c).

Proof: with every input negated, (7 - n - c) + cnt(NOT x) = 7 - (c + cnt(x)), which is the bitwise
complement of the 3-bit value F(n,c)(x). Input negations are absorbed into the gates that read them (B2)
and output negation is free. QED.

Consequences: G(4,1) = G(4,2) (used before); G(5,2) = SUM_5 = 11; G(5,1) is self-dual;
**G(6,1) = SUM_6**. So Lemma 0' applied to SUM_7 gives SUM_7 >= min(G(6,0), G(6,1)) + 2 = SUM_6 + 2:
any proof of SUM_6 >= 15 would give SUM_7 >= 17 at once.

## 2. Structure of a 14-gate SUM_6 circuit

Let C have exactly 14 gates and compute SUM_6. Since SUM_6 >= 14, C is optimal: every gate depends on
both operands, reads two different signals, and is read by a gate or is an output; no two gates are
equal up to negation. Setting input x to d removes every gate reading x (plus every gate that becomes
constant and everything reading it) and leaves a circuit for F(5, d). Hence:
- d = 1 removes at most 14 - G(5,1) = 2 gates; d = 0 removes at most 14 - SUM_5 = 3 gates.

(a) Every input has fan-out <= 2 (fan-out 3 would remove 3 gates at d = 1).
(b) Some input x has fan-out exactly 2 (the first-gate argument of Lemma E, THEORY-F51-EXT.md).
Fix such an x with readers g != g'.
(c) Neither g nor g' is constant at x = 1. If g were, g is not an output (no output bit of F(5,1) is
constant: its values are 1..6), so g has a reader. A reader h != g' would be a third removed gate. If g'
is g's only reader, g' = phi(x, g) and g = psi(x, a), so g' is a function of (x, a); one gate replaces g
and g', giving 13 gates for SUM_6, a contradiction.
So each reader is XOR-type (g = x XOR a XOR e) or **A0-type**: g is constant at x = 0 and equals a
literal of its other operand a at x = 1 (an AND/OR-type gate whose controlling value of x is 0).

**Case A (both readers XOR-type).** At x = 0 nothing becomes constant and exactly g and g' go. So C|x=0
is a 12-gate SUM_5 circuit, and complementing the edges and outputs that came from g and g' turns it into
C|x=1, an optimal 12-gate F(5,1) circuit. This is the lift family of instance U2 = Ext(5,12,3; 0->1) of
job sum6-ub-v1, up to the encoder's symmetry breaking (REVIEW-LEMMA-E-2026-12-08.md argues it is sound
for Ext in general; it still has to be checked for this instance).

**Case B (some reader, say g, is A0-type).** At x = 0, g is constant and is not an output (SUM_5 has no
constant output bit). If g' were g's only reader, the merge argument of (c) gives 13 gates. So g has a
reader h != g'. Then g, g', h all go at x = 0, and at most 3 may go, so exactly these three go: g's
readers lie in {g', h}, and no other gate dies. Then:
- C|x=0 = C minus {g, g', h} is an 11-gate SUM_5 circuit, so an optimal one;
- C|x=1 = C minus {g, g'} is an optimal 12-gate F(5,1) circuit D in which h is a genuine gate;
- C|x=0 arises from D by bypassing h (its readers and outputs read a fixed literal of h's other operand,
  or of a literal of b if h reads g') and, if g' is XOR-type, complementing the edges and outputs that
  came from g'.
The sub-cases (g' XOR-type or A0-type; g' reads g or not; h reads g' or not) are NOT yet worked through
one by one; several collapse by merge arguments (example: g' = x XOR g XOR e' with h as its only reader
makes g, g', h all functions of (x, a), so one gate replaces three and C would have 12 gates).

Conversely (construction), a 12-gate F(5,1) circuit D with a gate h, an operand a of h and a signal b,
such that fixing a's edge into h to a constant c0 (h must stay non-constant) and complementing the edges
and outputs leaving b gives SUM_5, yields a 14-gate SUM_6 circuit: add g = an AND/OR-type gate of (x, a)
equal to a at x = 1 and to c0 at x = 0, feeding h in place of a, and g' = b XOR NOT x in place of b.

## 3. What this means

- size(SUM_6) = 14 iff the Case A family (U2) or the Case B family has a member.
- So a U2 "unsat_in_family" would NOT by itself give SUM_6 >= 15. With Case B excluded as well (and the
  symmetry breaking re-checked) it would, and then SUM_7 >= 17 by Section 1.
- Job sum6-ub-v1 (GRADE-SUM6-UB-2026-12-08.md): U2 timed out after 6 h on both solvers, so neither case
  is settled. A first hand probe of Case B on the found 12-gate F(5,1) circuit U1-glucose4, with b = the
  parity gate g6, found no gate h that works (h in g4, g5, g7, g8, g10 tried); this is a tiny fraction of
  the family and proves nothing.
- Case B is the more constrained family, because its phase 0 is an optimal SUM_5 circuit; a dedicated
  search (all optimal SUM_5 circuits of the Lemma E lift shape, plus one inserted gate and one flip
  source) is a planned next step.
