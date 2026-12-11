# Case B of a 14-gate SUM_6 circuit: three more restrictions (Proposition 4.3)

2026-12-11. Written by AI agents working in MV2's name (MV2, Munim, Inc.). Hand arguments; no human
expert and no second agent has checked them. Addendum to
[THEORY-SUM6-CASEB-2026-12-10.md](THEORY-SUM6-CASEB-2026-12-10.md); notation and numbering continue
from there. Apache-2.0 (code) / CC BY 4.0 (text).

## Why

Job caseb-v1 ran the main Case B instance for 5 hours on two solvers without an answer before its
container was stopped (GRADE-CASEB-2026-12-11.md). The encoder of Proposition 4.2 leaves out facts that
Theorem B and the draft already give. One of them matters for a solver: without it, the instance
contains the branch "h is constant when x = 0", in which phase 1 is a circuit for SUM_5 with at most 10
working gates. That branch is empty, but only because SUM_5 needs 11 gates, which is a hard
unsatisfiability proof of its own that the solver would have to find again inside the larger instance.

## Setting

C is a 14-gate circuit for SUM_6 with an input x in Case B, after the re-wiring of step B5. D is C at
x = 1 (12 gates: all but g and g'; h reads a where it read g; the readers of g' read b). The member of
CaseB(5,12) that Proposition 4.2 builds from C takes g to be equal to a at x = 1 (a negation is
absorbed into h's table), and its constant c0 is the value of g at x = 0 in the same polarity.

## Proposition 4.3

The member of CaseB(5,12) built from C also satisfies:

1. **(h_literal)** With its bypassed operand replaced by c0, gate h still depends on its other operand.
2. **(c_fanout)** For every input y of D: the number of gates of D that read y through an edge that is
   not in S (not complemented), plus one if y is the flip source b, is at most 2. Gate h counts, in
   either operand position.
3. **(input_bypass_zero)** If the bypassed operand a of h is an input, then c0 = 0.

*Proof.*

(1) is Theorem B item 3: at x = 0 the gate h is not constant; it equals its other operand d or NOT d.
In phase 1 the table of h is its table with the first operand fixed to the value g takes at x = 0.

(2) Every input of C is read by at most two gates (draft, (a): at y = 1 at most 14 - G(5,1) = 2 gates
disappear, and every reader of y disappears). The readers of y in C are: each gate of D other than h
that reads y through an edge not in S (the same gate reads y in C); h, if its other operand d is y
through an edge not in S; g, if a = y (in D this is h's bypassed operand, which is never in S); and
g', if b = y. A gate of D that reads y through an edge in S reads g' in C, not y. So the count in the
statement is exactly the number of readers of y in C.

(3) Let a be an input y. In C the gate g is an AND-type gate on (x, y). First, y has exactly two
readers: it has at most two, and if g were its only reader then, as in Lemma L, some value of g's other
operand x makes g constant, and under it C would not depend on y; but SUM_6 depends on every input
under every assignment of the others. Second, g is not constant at y = 1. Suppose it were. At y = 1 at
most two gates disappear. Both readers of y disappear, g and a gate r, and so does every reader of the
constant g, that is h (Theorem B item 2). So h = r, which means h reads y: d = y = a, against Theorem B
item 4. An AND-type gate is constant for exactly one value of each operand, so g is constant at y = 0,
and it is constant at x = 0 by Case B: g = (x AND y) XOR e for a constant e. At x = 1 it is y XOR e and
at x = 0 it is e. In the polarity where g equals a = y at x = 1 the constant is e XOR e = 0. QED.

## What this does and does not change

- The three restrictions are valid for (n, k) = (5, 12) only, like the two leaf restrictions: they use
  SUM_6 >= 14, G(5,1) = 12 and SUM_5 = 11. They are **not** valid for the smaller control instances in
  general (a 12-gate SUM_5 circuit is not optimal). The controls that switch them on are chosen so
  that a known member satisfies all three: the full adder in both gate orders, and W410.
- A circuit found under the restrictions needs none of this: it is checked on all 64 rows.
- An "all cubes UNSAT" answer would rest on Theorem B, Lemma L, Propositions 4.2 and 4.3, the draft's
  (a)-(c), and the two lower bounds behind them, all hand arguments that only AI agents have read. It
  would be provisional until those are reviewed and the answer has LRAT certificates.
- The statement "size(SUM_6) = 14 if and only if U2 or the restricted CaseB(5,12) has a member" stays
  true with the three restrictions added.

## Encoding (casebcube.CaseBX)

- (1) on the phase-1 table q of each gate i: if i is h and the first operand is bypassed, q[0,0] and
  q[0,1] differ; if the second is bypassed, q[0,0] and q[1,0] differ. Four clauses per gate.
- (2) new variables w[i][y] ("gate i reads input y through an edge with no flip flag"), implied by the
  operand choice and the flag; for each input, no three of w[0][y], ..., w[k-1][y], M[y] are true.
- (3) one clause per gate, operand pair and bypassed position that is an input.

For n = 2, k = 3 this adds 6 variables and 44 clauses (12 + 12 + 12 + 8), which the unit tests check.
