# What a 16-gate SUM_7 circuit would have to look like (toward size(SUM_7) >= 17)

2026-12-12. Written by AI agents working in MV2's name (MV2, Munim, Inc.). These are hand arguments that no
human expert and no second agent has checked. Text CC BY 4.0. This note builds on
[THEORY-SUM6-EQ14-DRAFT.md](THEORY-SUM6-EQ14-DRAFT.md) ("the draft"),
[THEORY-SUM6-CASEB-ADDENDUM-2026-12-11.md](THEORY-SUM6-CASEB-ADDENDUM-2026-12-11.md) and
[THEORY-SUM6-CASEA-STAR-2026-12-12.md](THEORY-SUM6-CASEA-STAR-2026-12-12.md) ("A*").

## Why

SUM_7 is the 3-bit count of seven input bits, over all two-input gates. The best published circuit has 19
gates (Kulikov, Pechenev and Slezkin, [arXiv:2102.12579](https://arxiv.org/abs/2102.12579), MFCS 2022). The
only general lower bound is Stockmeyer's 2.5n - O(1) (1977). Our repository proves size(SUM_7) >= 16 from
size(SUM_6) >= 14 (Lemma 0', reviewed by AI agents only), so 16 <= size(SUM_7) <= 19.

The plan so far was "SUM_6 >= 15 gives SUM_7 >= 17". This note looks at the other natural route:
Stockmeyer's step of setting two inputs to opposite values. That leaves F(5,1), which needs exactly 12
gates (G(5,1) = 12). Then 17 would follow if such a step always removed 5 gates from a 16-gate circuit.
We do not reach that. We do get three exact structural facts about any 16-gate SUM_7 circuit. We also get
a reduction: such a circuit hands the running u2star job (family U2*) a member, except in one narrow
exceptional shape.

## Facts used

F(n,c)(x) is the 3-bit value w(x) + c, where w is the number of ones. G(n,c) is its circuit size.
- Duality: G(n,c) = G(n, 7-n-c). So G(6,1) = SUM_6, G(5,2) = SUM_5 = 11, and G(4,c) = 9 for c = 0..3.
- SUM_6 >= 14 (Lemma 0'), G(5,1) = 12 (Lemma E with SAT certificates), SUM_5 = 11 (Kulikov et al.).
- So size(SUM_7) >= 16. A 16-gate SUM_7 circuit C is therefore optimal. No gate computes a constant, a
  literal, or the same function as another gate or its complement. Every gate depends on both operands.
- Restrictions of SUM_7: x := c leaves F(6,c), which needs 14 gates for both c. A pair set to opposite
  values (sigma) leaves F(5,1), which needs 12. A pair set equal (tau) leaves F(5,0) or F(5,2), which need
  11. So at most 2, 4 and 5 gates may vanish, respectively.
- "Vanish" is the usual gate elimination. A gate with a constant operand is removed, and its readers read
  its other operand (any negation is absorbed). A gate that becomes constant also removes all its readers.
  No output bit of F(6,c), F(5,c) or SUM_5 is constant, so a gate that becomes constant always has a reader.
- XOR-type means table XOR or XNOR. AND-type means one of the other eight non-degenerate tables; each has
  exactly one "killing" value on each operand, which makes it constant.

## Lemma S1 (every gate that reads an input is XOR-type)

In a 16-gate SUM_7 circuit C, every input has one or two readers, and every gate that reads an input is
XOR-type.

*Proof.* Setting an input x to either constant removes all its readers, and at most 2 may vanish. So x has
at most two readers. It has at least one, because SUM_7 depends on x. Suppose x has one reader. Then that
reader is XOR-type by Lemma A1 of A*, which holds because C is optimal and SUM_7 depends on x under every
assignment of the other inputs.

Now let x have readers g and g', and suppose g is AND-type with killing value c on x. Set x := c. Then g
becomes constant, so g, g' and every reader of g vanish. Since at most 2 may vanish, the only reader of g
is g'. Then g' reads x and g = f(x, a), so g' is a function of (x, a) alone. One gate on (x, a) can replace
both g and g', giving 15 gates, a contradiction. Unlike the SUM_6 case (draft, fact (c)), both values of x
are tight here (14 = G(6,0) = G(6,1)), so no "A0-type" exception survives. QED.

## Lemma S2 (two single-reader inputs never share a gate)

If a gate b reads two inputs x and y, then at least one of them has two readers.

*Proof.* b is XOR-type by S1, so b = x XOR y XOR e. If b were the only reader of both x and y, C would see
(x, y) only through x XOR y. But SUM_7 differs at (x, y) = (0, 0) and (1, 1). QED.

## Lemma S3 (the pair step)

Let b = x XOR y XOR e read two inputs that both have two readers. Let p be the other reader of x, and q the
other reader of y. Then b has exactly one reader h. Setting x and y to opposite values removes exactly
{b, p, q, h} and leaves an optimal 12-gate F(5,1) circuit. Finally, h is XOR-type or an AND-type gate that
is constant only when x = y.

*Proof.* p and q are XOR-type (S1). If p = q, then p reads x and y and computes b or its complement, which
is impossible. If p read b, it would compute x XOR b, a literal of y, which is also impossible. The same
holds for q. Under sigma, b is the constant 1 XOR e. So b, every reader of b, p and q vanish: at least
3 + |R(b)| gates. At most 4 may vanish, so |R(b)| = 1, and there is no further cascade. In particular,
h is not constant at b = 1 XOR e. QED.

This is Stockmeyer's substitution, applied once. It removes 4 gates, not the 5 that would give 17.

## Proposition S4 (a 16-gate SUM_7 circuit feeds U2* unless it is exceptional)

Call a gate b = x XOR y XOR e that reads two inputs **bad** if it has an AND-type reader A that is constant
exactly when x = y (that is, at b = e). Then: if C is a 16-gate SUM_7 circuit and some input x_k with two
readers lies on no bad gate, U2* (A*) has a member.

*Proof.* C' = C restricted to x_k = 0 is a SUM_6 circuit with exactly 14 gates, because two readers vanish
and SUM_6 >= 14. The gates of C' that read an input are of two kinds:
- gates of C that read that input directly, which are XOR-type by S1;
- readers of a gate b = x_k XOR y XOR e, which in C' read y (b has become y XOR e).

Such a reader A is "A0-type for y" in C' exactly when it is AND-type and constant at y = 0, that is, at
b = e: exactly when b is bad. By assumption, no b on x_k is bad. A1-type readers of a two-reader input are
excluded by fact (c) of the draft, and those of a one-reader input by Lemma A1. So every input reader of
C' is XOR-type, and C' has no Case B input. Proposition A* then builds a member of U2* from C'. QED.

The same holds with x_k = 1. Under input negation, a 14-gate F(6,1) circuit becomes a 14-gate SUM_6
circuit, and the badness condition comes out identical.

## The exceptional shape

Suppose u2star-v1 shows that U2* is empty. Then, by S4, a 16-gate SUM_7 circuit must have every two-reader
input lying on a bad gate. Rerunning the A* and Case B arguments inside C' (draft (a)-(c), Lemma A1, and
the y := 0 count with SUM_5 = 11) gives more. For every bad b = (x, y) with x two-reader and AND reader A:
Here C' = C restricted to x = 0, and p is the other reader of x.
- y has exactly two readers in C': A and one more gate t_y, which is a reader of y or of b. t_y is
  XOR-type, or A0-type as Case B allows.
- In C', A has exactly one reader, and that reader is not t_y. Merging A and t_y would give a 13-gate
  SUM_6 circuit. In C this means one of two things. Either A has exactly one reader s, with s not p.
  Or A's only reader is p, and p has exactly one reader.
- A = AND-type(b, w), where w is a gate. If w were an input, A would read an input and be XOR-type by S1.
- If y also has two readers, then b has the single reader A. This follows from the same argument with x and
  y swapped, since A is A0-type for x in C restricted to y = 0. If y has one reader, then b has two
  readers: A and t = t_y.
- Exactly 4 gates vanish under sigma on (x, y): {b, A, p, t_y}. Under tau, b, A, p and t_y vanish, plus
  the readers of A. At most 5 may vanish.

We have not found a contradiction in this shape. It is the remaining obstacle to
**"U2* empty implies size(SUM_7) >= 17"**. That would be a new lower bound for SUM_7 that does not need
the Case B family to be closed. The route through SUM_6 >= 15 still needs both families.

## What this changes

- Nothing is claimed about size(SUM_7) yet. It is still 16 to 19.
- The u2star-v1 result now bears on SUM_7 as well as SUM_6. "U2* empty" would leave a 16-gate SUM_7
  circuit only the exceptional shape above.
- Candidate next steps: (1) close the exceptional shape by hand, using three-input restrictions (G(4,c) = 9,
  so at most 7 gates may vanish), applied to two bad gates that share an input or sit side by side.
  (2) Encode it as a
  two-phase SAT family: an optimal 12-gate F(5,1) circuit D plus {b, A, p, t_y}, with the restrictions
  above. Given the 44-hour timeout of the smaller family U2, (2) would need cubing.

## Limits

This work was carried out with AI agents. All arguments are hand proofs that no human expert has checked.
They rest on Lemma 0', Lemma E, the draft's facts (a)-(c), Lemma A1 and Proposition A*, all reviewed by AI
agents at most. Stockmeyer's paper (L. J. Stockmeyer, "On the combinational complexity of certain symmetric
Boolean functions", Mathematical Systems Theory 10, 1977, 323-336) is cited for the substitution idea only.
We do not rely on any of its statements.
