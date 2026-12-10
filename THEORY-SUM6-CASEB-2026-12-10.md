# Case B of a 14-gate SUM_6 circuit: its exact shape, and a search family for it

2026-12-10. Written by AI agents working in MV2's name (MV2, Munim, Inc.). Hand arguments; no human
expert has checked them, and no second agent has reviewed this file yet. It completes Section 2 of
[THEORY-SUM6-EQ14-DRAFT.md](THEORY-SUM6-EQ14-DRAFT.md), whose Case B was left open.
Apache-2.0 (code) / CC BY 4.0 (text).

Notation as in the repository: basis B2 (all two-input gates), output negation free, F(n,c) = 3-bit
binary value of c + (number of ones among n bits), G(n,c) its circuit size, SUM_n = F(n,0).

Used: SUM_4 = 9 and SUM_5 = 11 (arXiv:2102.12579), G(4,1) = 9 (certified, GRADE-CERT-2026-12-03.md),
G(5,1) = 12 and SUM_6 >= 14 (Lemma E and Lemma 0' with the certified answers of
GRADE-F51-CERT-2026-12-08.md, and the circuits of GRADE-SUM6-UB-2026-12-08.md). The last two rest on
hand lemmas that only AI agents have reviewed, so everything below inherits that condition.

A two-input gate that depends on both operands is **XOR-type** (u XOR v, possibly negated) or
**AND-type** ((u^s AND v^t)^r for some negations s, t, r). An AND-type gate is constant for exactly one
value of each operand.

## 1. Setting

Let C be a circuit with exactly 14 gates that computes SUM_6. Since SUM_6 >= 14, C is optimal: every
gate depends on both operands, reads two different signals, and is read by a gate or is an output.

Fixing an input x to a value d makes some gates disappear: the gates that read x, every gate that has
become constant, and every gate that reads a constant. What is left computes F(5,d). So at most
14 - G(5,1) = 2 gates disappear at x = 1, and at most 14 - SUM_5 = 3 at x = 0.

From the draft (Section 2, (a)-(c)): every input is read by at most two gates; some input x is read by
exactly two gates g != g'; neither is constant at x = 1. So each of g, g' is XOR-type or is
**A0-type**: an AND-type gate that is constant at x = 0.

- **Case A:** g and g' are both XOR-type. This is the family U2 = Ext(5,12,3; 0->1) of jobs
  sum6-ub-v1 and sum6-ub-long-v1.
- **Case B:** one of them, say g, is A0-type. Write a for its other operand, c0 for its value at x = 0;
  at x = 1 it equals a or NOT a.

## 2. Theorem B: the shape of Case B

**Theorem B.** In Case B, after possibly re-wiring one operand of g (step B5), all of the following
hold.

1. g' is XOR-type: g' = x XOR b, possibly negated, for a signal b that is not g.
2. g is read by exactly one gate h, and h is not g'. g is not an output. g does not read g'.
3. At x = 0 exactly g, g' and h disappear, and h is not constant there: it equals its other operand d
   or NOT d. At x = 1 exactly g and g' disappear.
4. d is not a. No gate reads both b and g'. If h reads g' (d = g'), then a is not b.

So D = C restricted to x = 1 is a 12-gate circuit for F(5,1) in which h is a gate reading a and d, and
C restricted to x = 0 is D with h's operand a replaced by the constant c0 and with the edges and
outputs that came from g' complemented; that circuit, without h, is an 11-gate circuit for SUM_5.

*Proof.* Throughout, "disappears" refers to x = 0 unless said otherwise, and at most three gates may
disappear.

**B1.** At x = 0, g is constant. No output bit of SUM_5 is constant, so g is not an output, and it has
a reader. Suppose g' were its only reader. Then g' is a function of x and g, and g a function of x and
a, so g' is a function of (x, a); one gate computes it, and removing g leaves 13 gates for SUM_6.
Contradiction. So g has a reader h other than g'. Every reader of a constant disappears, so g, g' and h
disappear, and nothing else does. In particular every reader of g is g' or h.

**B2. h is not constant at x = 0.** Suppose it were. Then h is not an output, and each of its readers
disappears, so its only possible reader is g' (g cannot read h, since h reads g). As every gate is
used, g' reads h, so g' is a function of x and h and is constant at x = 0. Then g' is not an output,
and its readers disappear; but g and h cannot read g' (both would close a cycle), so g' is unused.
Contradiction. Hence at x = 0 the gate h, which has the constant operand g, equals its other operand d
or NOT d.

**B3. g' is XOR-type.** Suppose g' were A0-type too, with other operand b. It is constant at x = 0, so
it is not an output and all its readers disappear: they lie in {g, h}.
- If g reads g' (a = g'): g is a function of (x, b). Readers of g lie in {g', h}, and g' cannot read g,
  so h is g's only reader. If g were the only reader of g', one gate on (x, b) would replace g and g'
  (13 gates). Otherwise h reads g and g', all three are functions of (x, b), and g and g' feed nothing
  outside {g, h}: one gate replaces the three (12 gates). Contradiction either way.
- If g does not read g': the only reader of g' is h, so h reads g and g', both constant at x = 0, and h
  is constant at x = 0, against B2.

**B4. g' does not read g.** Suppose g' = x XOR g (possibly negated). Then g' is a function of (x, a) and
is constant at x = 0, so it is not an output and its readers disappear: its only reader is h. The
readers of g are g' and h. So g, g', h are functions of (x, a) and g, g' feed nothing else: one gate
replaces the three. Contradiction.

**B5. Re-wiring so that g does not read g'.** If a = g', then at x = 1 the gate g equals g' or NOT g',
which is b or NOT b, and at x = 0 it is c0. So g is an A0-type function of (x, b), and we may let g read
x and b directly. The new circuit has 14 gates, computes the same function, and x is still read by
exactly g and g' (g' still has a reader, because a 14-gate circuit for SUM_6 has no unused gate). All
the steps above apply to it. From now on g does not read g', so by B1 and B4 the only reader of g is h.

**B6.** If d = a, then h is a function of g and a, hence of (x, a), and g feeds only h: one gate
replaces g and h. If some gate r read both b and g', then at x = 1, where g' is b or NOT b, r would
depend on one signal only and would disappear: three gates at x = 1. If d = g' and a = b, the same
happens to h at x = 1. Contradictions. QED.

**Remark (what was wrong or missing in the draft).** The draft's converse construction complemented
*all* edges leaving b; in general only the edges that came from g' are complemented, a subset. The
sub-cases it listed as open (g' XOR-type or A0-type; g' reads g; h reads g') are settled by B3, B4 and
item 4.

## 3. Lemma L: the inputs of an optimal SUM_5 circuit

**Lemma L.** In every 11-gate circuit for SUM_5, every input is read by at most two gates, and every
gate that reads an input is XOR-type.

*Proof.* Fixing an input y to d leaves a circuit for F(4,d), and G(4,0) = G(4,1) = 9, so at most two
gates disappear for either value. Every reader of y disappears, so y has at most two readers.

*One reader r.* If r were AND-type with other operand z, then z does not depend on y (y's only reader
is r) and z is not constant, so some assignment of the other inputs gives z the value that makes r
constant. Under it the circuit does not depend on y; but SUM_5 depends on every input under every
assignment of the others. So r is XOR-type.

*Two readers r, r'.* Suppose r is AND-type and constant at y = d. No output bit of F(4,0) or F(4,1) is
constant, so r is not an output and has a reader. A reader other than r' would be a third gate
disappearing. If r' is the only reader, r' is a function of y and r, hence of y and r's other operand,
and one gate replaces r and r': 10 gates for SUM_5. Contradiction. QED.

*Check on a real circuit.* The 11-gate SUM_5 circuit found by job sum6-ub-v1 (A3-cadical195 in
results/sum6-ub-v1-2026-12-08.json) has x0 read by one gate, x1..x4 by two gates each, and all nine
of those reads are by XOR gates.

**Corollary L.** In Theorem B, the circuit C restricted to x = 0 is an 11-gate SUM_5 circuit whose gates
are the gates of D other than h. So in D: every gate other than h that reads an input is XOR-type, and
every input is read by at most two gates other than h. (A gate that reads an input through a
complemented edge still reads that input.)

## 4. The search family CaseB(n, k)

**Definition.** CaseB(n, k) is the set of objects (D, h, e, c0, S): D a k-gate circuit on n inputs, h a
gate of D, e one of h's two operand positions, c0 a constant, S a set of edges and outputs of D that
all leave one signal b (S may be empty), such that
- phase 0: D computes F(n, 1);
- phase 1: D with operand e of h replaced by c0 and the edges and outputs in S complemented computes
  F(n, 0).

**Proposition 4.1 (every member is a circuit).** A member of CaseB(n, k) gives a circuit with at most
k + 2 gates for F(n+1, 0) = SUM_{n+1}: add g on (a, x), equal to a at x = 1 and to c0 at x = 0, in front
of operand e of h (a is the signal that operand read), and g' = b XNOR x in place of b on the edges and
outputs in S. At x = 1 this is D; at x = 0 it is phase 1. (Function `lift` in casebcore.py; every lifted
circuit is then checked on all rows by two separate evaluators.)

**Proposition 4.2 (no Case B circuit is lost).** If a 14-gate SUM_6 circuit has an input in Case B, then
CaseB(5, 12) has a member that also satisfies all of the following, which are the restrictions of the
encoder `casebcore.CaseB`:
- operand e of h is not in S (B5: g does not read g');
- every gate reads two different signals (Theorem B item 4 and optimality), is non-degenerate, and is
  read or is an output (D is a 12-gate circuit for F(5,1), and G(5,1) = 12);
- gates are normalised to f(0,0) = 0. Negating a signal of D is absorbed by its readers in both phases:
  a complemented edge stays complemented, and the constant c0 is a free variable;
- the first gate reads inputs 0 and 1, and consecutive gates where the second does not read the first
  have non-decreasing operand pairs. Both are orderings and relabelings of a symmetric target, and
  every restriction here is attached to gates and edges, not to positions;
- (Corollary L) every gate other than h that reads an input is XOR, and every input is read by at most
  two gates other than h.

Together with Case A this gives:

**Theorem.** size(SUM_6) = 14 if and only if U2 = Ext(5,12,3; 0->1) has a member or CaseB(5,12), with
the restrictions of Proposition 4.2, has a member.

("If" needs no lemma: both families lift to real circuits. "Only if" uses Theorem B, Lemma L, the
draft's (a)-(c), and the review of the Ext restrictions in REVIEW-LEMMA-E-2026-12-08.md.)

## 5. Small members and empty cases (the job's controls)

- **The full adder is in CaseB(2, 3).** With p = x0 XOR x1 and t = x0 AND x1: g = x AND p, g' = x XOR p,
  h = g OR t. D is p, t, h = p OR t with outputs (NOT p, h) = 1 + x0 + x1; in phase 1, h = t and the
  first output is p.
- **A 12-gate SUM_5 is in CaseB(4, 10).** The standard circuit "full adder, full adder, half adder" has
  the same shape in the last input of its second full adder. Phase 1 is the 9-gate SUM_4 "full adder,
  half adder, half adder". The member is written out, gate by gate, as W410 in test_casebcore.py.
- **CaseB(2, 2) and CaseB(3, 6) are empty,** because a member would lift to a 4-gate SUM_3 or an 8-gate
  SUM_4, and SUM_3 = 5, SUM_4 = 9.
- **CaseB(4, 9) is empty,** because phase 1 of a member computes SUM_4 with the at most 8 gates of D
  other than h.

These five facts are the controls T1-T5 of job caseb-v1 (PLAN-CASEB-2026-12-10.md). They test the
encoder on both answers at sizes up to the size of the instance that gave SUM_6 >= 14.

## 6. What follows if Case B is empty

**Corollary 6.1.** If CaseB(5,12) (with the restrictions of 4.2) is empty, then in every 14-gate SUM_6
circuit every input is read by one or two gates and all of those gates are XOR-type.

*Proof.* An input with one reader has an XOR-type reader by the argument of Lemma L (SUM_6 depends on
every input under every assignment). An input with two readers is in Case A or Case B; Case B for any
input would give a member of CaseB(5,12). QED.

So an empty Case B does not settle SUM_6 by itself, but it adds restrictions to the Case A family U2,
whose 12-gate core has timed out in every search so far: in the core, every gate that reads an input
through an edge that is not complemented must be XOR, and for each input the number of such gates plus
one (if the input is a flip source) is at most 2. A job on this restricted family is the planned next
step if Case B comes back empty.

## 7. Limits

- Everything here is a hand argument by AI agents. Theorem B, Lemma L and Proposition 4.2 have not been
  reviewed by a second agent or by a human expert.
- They rest on SUM_6 >= 14 and G(5,1) = 12, which rest on Lemma 0' and Lemma E (AI-reviewed only).
- An UNSAT answer for CaseB(5,12) would be a solver answer for one encoding. Before any claim it needs
  an LRAT certificate, a second encoder, and a review of Proposition 4.2, as was done for SUM_6 >= 14.
- A SAT answer needs none of this: the lifted circuit is checked on all 64 rows.
