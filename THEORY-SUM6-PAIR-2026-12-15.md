# A pair substitution for 14-gate SUM_6 circuits, and the function T = 2y + SUM_4

2026-12-15. Written by AI agents working in MV2's name (MV2, Munim, Inc.). Hand arguments; no human
expert and no second agent has checked them. Continues
[THEORY-SUM6-CASEB-2026-12-10.md](THEORY-SUM6-CASEB-2026-12-10.md) and
[THEORY-SUM6-CASEA-STAR-2026-12-12.md](THEORY-SUM6-CASEA-STAR-2026-12-12.md); notation as there (basis
B2, output negation free, F(n,c) = 3-bit value of c + number of ones among n bits, G(n,c) its size,
SUM_n = F(n,0)). Apache-2.0 (code) / CC BY 4.0 (text).

## Why

The question is whether SUM_6 has a 14-gate circuit (known: 14 to 16). Every restriction used so far
comes from fixing ONE input to a constant: the rest must still compute F(5,0) or F(5,1), so few gates
may vanish. Plain CDCL has now failed on every open cube of both search families
([GRADE-CASEBCUBE-2026-12-15.md](GRADE-CASEBCUBE-2026-12-15.md)), so new provable restrictions are
needed. This note adds a second kind of substitution, **setting two inputs equal**, and reduces what it
gives to the exact size of one five-input function, which a small search can decide (job tpair-v1,
[PLAN-TPAIR-2026-12-15.md](PLAN-TPAIR-2026-12-15.md)).

## 1. The function T

T(y; x0, x1, x2, x3) = 2y + x0 + x1 + x2 + x3, a number from 0 to 6, as 3 bits. It is SUM_6 with two
inputs set equal: SUM_6(y, y, x0, ..., x3) = T. At y = 0 it is SUM_4 = F(4,0); at y = 1 it is F(4,2).

Used: G(4,0) = SUM_4 = 9 (arXiv:2102.12579; in GRADE-F51-SYMCUBES-2026-12-06.md all 103 cubes at 8 gates
are UNSAT) and
G(4,2) = G(4,1) = 9 (complementing all inputs and all outputs maps F(4,c) to F(4,3-c);
G(4,1) = 9 is certified, GRADE-CERT-2026-12-03.md). Neither F(4,0) nor F(4,2) has a constant output bit.

**Lemma T1.** 10 <= size(T) <= 12.

*Proof.* T depends on y, so y has a reader. At y = 0 every reader of y becomes a function of one signal
and can be removed; what is left computes SUM_4, so it has at least 9 gates. Upper bound: take "full
adder, half adder" on x0..x3 (7 gates: sum bit s and two carries c1, c2 with
x0+x1+x2+x3 = s + 2c1 + 2c2), then u = c1 XOR c2, bit1 = u XOR y, v = c1 XOR y, w = u AND v,
bit2 = c1 XOR w = MAJ(c1, c2, y). That is 12 gates (`tpair.W_MEMBER`, lifted; checked on all 32 rows in
`test_tpair.py`). QED.

## 2. Lemma P: the pair substitution

**Lemma P.** Let C be a circuit with s gates for SUM_6, and let g1 be a gate that computes
x XOR y XOR e for two inputs x, y and a constant e. Then

    1 + (number of gates that read g1) <= s - size(T).

*Proof.* Replace x by y everywhere. The circuit now computes T(y; the other four inputs). The gate g1
computes the constant e. Every gate r that reads g1 computes a function of its other operand alone (a
literal or a constant), so g1 and all its readers can be removed: the readers of r read r's other
operand (a negation is absorbed in their tables) or a constant, and removing a constant only removes
more gates. An output that was r becomes a literal of r's other operand; it cannot become a constant,
because no output bit of T is constant. The readers of g1 are different gates, so at least
1 + (number of readers) gates are gone and the rest computes T. QED.

**Corollary P12 (if size(T) = 12).** Let C be a 14-gate circuit for SUM_6 (optimal, since SUM_6 >= 14),
and let g1 be a gate that reads two inputs x, y and is XOR-type. Then:

- **(P1)** g1 is read by exactly one gate h, and g1 is not an output.
- **(P2)** h is XOR-type, or it is AND-type and constant when x != y. (It is never constant when x = y.)
- **(P3)** no other gate reads both x and y. In particular C has no half adder on two inputs.
- **(P4)** there are no two XOR-type gates x XOR s and y XOR s with the same second operand s.
- **(P5)** the other operand of h is neither x nor y.

*Proof.* No output bit of SUM_6 is x XOR y XOR e (each depends on all six inputs), so g1 is not an
output and has a reader. By Lemma P with s = 14, it has at most 14 - 12 - 1 = 1 reader: (P1). After the
substitution x = y exactly g1 and h are gone and 12 gates compute T, so that circuit is optimal: no
further gate may be removable.
(P2) If h were constant at x = y, it would not be an output (T has no constant output bit) and its
reader would be a third removable gate.
(P3) A second gate reading x and y reads y twice after the substitution and is removable; it is not g1
and not h (h reads g1).
(P4) After the substitution the two gates are equal up to negation, so one is removable. Neither is g1
(then s would be the other input, and the second gate would read that input twice) and neither is h (a
gate x XOR g1 would compute a literal of y, impossible in an optimal circuit).
(P5) If h read g1 and x, it would be a function of (x, y); g1 feeds only h, so one gate could replace
both: 13 gates for SUM_6. QED.

**Corollary P11 (if size(T) = 11).** In a 14-gate circuit for SUM_6, a gate x XOR y is read by at most
two gates, and at most three gates in all are removable after x = y.

If size(T) = 10 the lemma gives nothing useful.

**What P12 would rule out.** The usual building blocks of adders use a pair XOR twice: a half adder
(x XOR y, x AND y) breaks (P3); the textbook full adder sum = (x XOR y) XOR z,
carry = ((x XOR y) AND z) OR (x AND y) breaks (P1) and (P3); the five-gate full adder used as control V1
in THEORY-SUM6-CASEA-STAR (g1 = x XOR z read by the sum gate and by t) breaks (P1). So a 14-gate SUM_6
circuit, if one exists, could not start the way known small adders start. Every circuit has a first
gate, and it reads two inputs; in a circuit with no Case B input that gate is XOR-type (Proposition A*),
so (P1)-(P5) always apply to at least one gate there.

## 3. Theorem T: the size of T from two small search families

Ext(n, k, m; c -> c') is the family of `extcore.Ext`: k-gate circuits C' on n inputs, in the normal form
of Lemma E, that compute F(n,c) and, with a set of edges and outputs leaving at most `max_sources`
signals complemented, F(n,c').

**Lemma T2.** size(T) = 10 if and only if Ext(4, 9, 3; 0 -> 2) has a member with one flip source.

*Proof.* "If": a member with one source z lifts to a circuit for T with one more gate, r = z XOR y (the
flagged edges read r); 10 gates, and T >= 10. "Only if": let Q have 10 gates. It is optimal. Readers of
y vanish at y = 0 and at least 9 gates must stay, so y has exactly one reader r, and nothing else
vanishes for either value of y. T depends on y under every assignment of the other inputs (y adds 2), so
r is XOR-type by Lemma A1 (THEORY-SUM6-CASEA-STAR): r = y XOR z XOR e. No gate reads both r and z (it
would be a function of z alone at y = 0 and vanish). C' = Q without r, with the readers of r reading z
through a flagged edge, has 9 gates, computes SUM_4 unflagged and F(4,2) flagged, and is in normal form:
tables are those of Q (non-degenerate; normalised to f(0,0) = 0 by negating gate outputs, which both
phases absorb in the same way); no gate reads one signal twice; every gate is read or is an output
(a gate read only by r is z, and r has a reader or is an output, so z has a flagged edge); the first
gate of C' reads two of the four inputs, which can be renamed 0 and 1 because both targets are
symmetric; the colex order is a choice of topological order (REVIEW-LEMMA-E-2026-12-08.md). QED.

**Lemma T3.** Suppose size(T) >= 11. Then size(T) = 11 if and only if (TA) Ext(4, 9, 3; 0 -> 2) with at
most two flip sources has a member, or (TB) Ext(4, 10, 3; 0 -> 2) with one flip source has a member.

*Proof.* "If": lifts have at most 9 + 2 and 10 + 1 gates. "Only if": let Q have 11 gates; it is optimal.
At most 2 gates vanish at y = 0 and at y = 1, so y has one or two readers.

*Two readers g, g'.* Neither is constant for a value d of y: if g were, it is not an output (no constant
output bit), so it has a reader; a reader other than g' is a third vanishing gate, and if g' is its only
reader then g' is a function of y and g's other operand, so one gate replaces g and g' (10 gates,
against size(T) >= 11). So g = y XOR a XOR e and g' = y XOR b XOR e'. As in Lemma E: a is not g' and b is
not g (g would equal b up to negation), a is not b (g' would equal g up to negation), and no gate reads
both g and a, or both g' and b (it would vanish at y = 0, a third gate). C' = Q without g and g' is a
member of TA, by the normal-form argument of Lemma T2.

*One reader r.* r = y XOR z XOR e by Lemma A1. **No gate reads both r and z.** Suppose w does. If w is
XOR-type it computes a literal of y, impossible in an optimal circuit. If w is AND-type, then as a
function of (y, z) it is constant for one value of z and a literal of y for the other, that is, an
AND-type function of y and z. Let w read y and z directly, with that table. The new circuit has 11
gates, computes T, and y has the two readers r and w; by the two-reader case both are XOR-type, but w is
AND-type. Contradiction. So C'' = Q without r is a 10-gate circuit in which no gate reads one signal
twice; tables, use, first gate and order are as in Lemma T2 (C'' need not be optimal for SUM_4, and the
normal form does not ask for that). It is a member of TB. QED.

**Theorem T.** size(T) = 12 if and only if TA and TB are both empty. (TA empty gives size(T) >= 11 by
Lemma T2, since its one-source members are members of TA; then Lemma T3 applies; Lemma T1 gives <= 12.)

TA is the size of the instance that gave G(5,1) >= 12 (Ext(4,9,3; 1->2), UNSAT in 4,215 s with proof
logging, GRADE-F51-CERT-2026-12-08.md). TB has one more gate but only one flip source; job tpair-v1
splits it into 14 cubes by the source.

## 4. How the restrictions would enter the two SUM_6 families (not encoded yet)

Only if tpair-v1 returns size(T) = 12, and only after this note is reviewed.

- **U2\*** (THEORY-SUM6-CASEA-STAR). In the core D, a gate j with table XOR that reads two inputs through
  unflagged edges is a pair gate of C. Its readers in C are its unflagged readers in D plus one if j is a
  flip source. (P1): that count is exactly 1 and j is not an output. (P2): if the reader is a gate of D
  with an AND-type table, the table is constant on the side where j = 1. (P3)-(P5) are clauses on pairs
  of gates. If a flip source is an input y, the removed gate x XOR y is a pair gate too: exactly one
  flagged edge leaves y, and no flagged output.
- **CaseBX** (THEORY-SUM6-CASEB, addendum). If the flip source b is an input y, then g' = x XOR y is a
  pair gate: exactly one edge of S, no output in S, and by (P3) the bypassed operand a of h is not y.
  Pair gates inside D are treated as in U2*.

Whether this makes the open cubes tractable is not known; it would be measured the way job cncpilot-v1
measures cube and conquer, on a sample, before any long run.

## 5. Prior art (checked 2026-12-15)

Substituting x_i = x_j XOR c in gate elimination is classical (Stockmeyer 1977 for symmetric functions;
it is the standard step behind the 2.5n lower bound for SUM_n, see the survey arXiv:2603.24319). What is
added here is its use at an exact small size: the function T and the reduction of its size to two
Ext families. We found no published value for the size of 2y + x0 + x1 + x2 + x3 over B2 (searches for
the exact circuit size of SUM_6 and of small weighted sums; arXiv:2102.12579 gives SUM_n for n <= 5 and
blocks such as the MDFA, not this function).

## 6. Limits

- Everything here is a hand argument by AI agents, unreviewed. Lemma P is short; Lemmas T2 and T3 rest on
  Lemma A1 and on the soundness of the Ext normal form (REVIEW-LEMMA-E-2026-12-08.md, AI-reviewed only).
- Corollary P12 is conditional on size(T) = 12, which is not known. The 12-gate circuit is the only fact
  about T established so far (10 <= size(T) <= 12).
- An UNSAT answer for TA and TB would be a solver answer for one encoder. Before size(T) = 12 is used to
  claim anything about SUM_6 it needs LRAT certificates and the second encoder (enc_ext2), as was done
  for G(5,1) >= 12.
- Nothing here changes the bounds: SUM_6 is still 14 to 16.
