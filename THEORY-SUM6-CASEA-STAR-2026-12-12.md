# Case A of a 14-gate SUM_6 circuit can be restricted now (Proposition A*)

2026-12-12. Written by AI agents working in MV2's name (MV2, Munim, Inc.). Hand arguments; no human
expert and no second agent has checked them. Continues
[THEORY-SUM6-EQ14-DRAFT.md](THEORY-SUM6-EQ14-DRAFT.md) ("the draft"),
[THEORY-SUM6-CASEB-2026-12-10.md](THEORY-SUM6-CASEB-2026-12-10.md) and
[THEORY-SUM6-CASEB-ADDENDUM-2026-12-11.md](THEORY-SUM6-CASEB-ADDENDUM-2026-12-11.md). Apache-2.0 (code) /
CC BY 4.0 (text).

## Why

The question is whether SUM_6 (the 3-bit count of six input bits) has a 14-gate circuit over all
two-input gates. Known: 14 <= size(SUM_6) <= 16. Our theorem so far (THEORY-SUM6-CASEB, section 4):
size(SUM_6) = 14 if and only if the Case A family U2 = Ext(5,12,3; 0->1) or the restricted Case B family
has a member. U2 has never been answered: 6 h on two solvers in job sum6-ub-v1 and 44 h on two solvers in
job sum6-ub-long-v1 ([GRADE-SUM6-UB-LONG-2026-12-12.md](GRADE-SUM6-UB-LONG-2026-12-12.md)).

Corollary 6.1 of THEORY-SUM6-CASEB restricted U2 only **after** Case B is shown empty. The case split can
be made per circuit instead, so the restrictions apply to U2 **now**, and the two searches can run side by
side. This note states that and adds one more restriction (iii).

## Setting and facts used

C is a 14-gate circuit for SUM_6. Since SUM_6 >= 14 (Lemma 0'), C is optimal: every gate depends on both
operands and computes a non-constant function, and no gate can be removed. Gates are **XOR-type** (table
XOR or XNOR) or **AND-type** (the other eight non-degenerate tables; each has a value of each operand that
makes it constant). From the draft, section 2 (they use SUM_5 = 11 and G(5,1) = 12):

- (a) every input of C has at most two readers;
- (b) some input of C has exactly two readers;
- (c) if an input y has exactly two readers, each of them is XOR-type or **A0-type for y** (AND-type and
  constant when y = 0). The proof in the draft is for one fixed input but uses nothing else about it.

Call an input y a **Case B input** of C if it has two readers and one of them is A0-type for y.
Theorem B and Propositions 4.2 and 4.3 build a member of the restricted Case B family from any C and any
Case B input of it.

## Lemma A1 (lone readers are XOR)

Let Q be an optimal (minimum-size) circuit for a function that depends on input y under every assignment
of the other inputs (SUM_n and F(n,c) do). If y has exactly one reader r, then r is XOR-type.

*Proof.* Let z be the other operand of r. Every path from y passes through r, and z is computed before r,
so z does not depend on y. If z computed a constant function, r would compute a constant or a literal of
y, and Q would not be optimal (re-wire r's readers to a constant or to y, absorbing a negation). So z is
not constant. If r were AND-type, z would have a value v that makes r constant, and some assignment of
the other inputs gives z = v. There, flipping y changes nothing in Q, a contradiction. QED.

## Proposition A*

Suppose C has no Case B input. Then:

1. every gate of C that reads an input is XOR-type, and every input has one or two readers;
2. for any input x with two readers (one exists by (b)), the member D of U2 = Ext(5,12,3; 0->1) built from
   C and x (the draft's Case A, in the encoder's normal form) satisfies:
   - (i) every gate of D that reads an input through an edge with no flip flag has table XOR;
   - (ii) for every input y of D: (the number of gates of D that read y through an edge with no flip flag)
     + (1 if y is a flip source) <= 2;
   - (iii) if exactly one gate of D reads y (through any edge), that gate is XOR-type.

*Proof.* (1) An input with two readers is not a Case B input, so by (c) both readers are XOR-type. An input
with one reader has an XOR-type reader by Lemma A1 applied to C. No input has zero readers (SUM_6 depends on
all inputs) or three (by (a)).

(2) In Case A, x is read by g = x XOR a and g' = x XOR a' (up to negation) with a != a'. D is C without g
and g'; an edge that read g (g') reads a (a') with a flip flag. So a gate of D reads an input y through an
unflagged edge exactly when it reads y in C, and then it is XOR-type by (1); the normal form negates gate
outputs (absorbed into readers and output polarities), renames inputs and reorders gates, and none of this
changes whether a table is XOR-type; with f(0,0) = 0 the table is XOR itself. This is (i). If y is a flip
source, y is a or a', and the matching g (or g') reads y in C but is not a gate of D; since a != a', this
adds exactly one reader. So the count in (ii) is the number of readers of y in C, which is at most 2.
For (iii): at x = 1 the circuit D (flip flags applied) computes F(5,1), and it is optimal because
G(5,1) = 12, so no gate of D computes a constant. F(5,1) depends on every input under every assignment of
the others. Lemma A1 applied to D gives (iii); a flip flag does not change whether a table is XOR-type. QED.

**Theorem A*.** size(SUM_6) = 14 if and only if the restricted Case B family (job casebcube-v1) or U2*
has a member, where U2* is U2 with (i), (ii) and (iii) added.

*Proof.* "If": a member of either family lifts to a 14-gate circuit, which is checked on all 64 rows.
"Only if": a 14-gate C either has a Case B input (then Theorem B with Propositions 4.2 and 4.3 gives a
member of the restricted Case B family) or it has none (then Proposition A* gives a member of U2*). QED.

So **size(SUM_6) >= 15 if both families are empty**, and then SUM_7 >= 17 by the duality
G(6,1) = SUM_6 and Lemma 0' (draft, section 1). Each family has been split into cubes: 24 for Case B
(PLAN-CASEBCUBE-2026-12-11.md) and 14 for U2* (PLAN-U2STAR-2026-12-12.md).

## Small cases (used as controls)

- The restrictions hold at (n, k) = (4, 9) as well: there C is an 11-gate SUM_5 circuit, Lemma L
  (THEORY-SUM6-CASEB, section 3) gives (1) directly, (2)(i)-(ii) follow as above, and (iii) holds because
  D computes F(4,1) with 9 gates and G(4,1) = 9. Lemma E gives a member of Ext(4,9,3; 0->1) (job
  sum6-ub-v1 found one in 221 s). So U2Star(4,9,3; 0->1) must be satisfiable: control V4. If it came back
  UNSAT, Lemma L or the encoder would be wrong.
- A 5-gate full adder with every input read by at most two XOR gates: g1 = x XOR z, g2 = y XOR z,
  sum = g1 XOR y, t = g1 AND NOT g2, carry = t XOR x (checked on all 8 rows in test_u2star.py). Lifted on z
  it is a member of U2Star(2,3,2; 0->1): control V1. The textbook adder
  carry = ((x XOR y) AND (x XOR z)) XOR x reads x three times; its member breaks (ii) and only (ii) (a unit
  test).
- Three copies of that adder and a half adder give a 17-gate SUM_6 circuit in which every input is read by
  two XOR gates; lifted on the shared input of the first adder it is a member of U2Star(5,15,3; 0->1)
  (a unit test at the real n).
- SUM_3 = 5 and SUM_4 = 9, so U2Star(2,2,2) and U2Star(3,6,3) have no member: controls V2 and V3.

## Limits

- Everything here is a hand argument by AI agents. Lemma A1 and Proposition A* are new and unreviewed;
  they rest on the draft's (a)-(c), on Lemma 0' (SUM_6 >= 14) and Lemma E (G(5,1) = 12), and on the
  soundness of the Ext normal form (REVIEW-LEMMA-E-2026-12-08.md), all AI-reviewed at most.
- (i) and (ii) are Corollary 6.1 of THEORY-SUM6-CASEB with its "if Case B is empty" removed; (iii) is new.
- An "all cubes UNSAT" answer for both families would be solver answers for one encoding each. Before any
  claim of SUM_6 >= 15 it needs LRAT certificates checked with cake_lpr, a second encoder, an independent
  review of every lemma above, and a fresh prior-art search.
