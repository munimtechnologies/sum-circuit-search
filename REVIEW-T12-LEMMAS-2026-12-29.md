# Re-read of the lemmas behind size(2y + x0 + x1 + x2 + x3) = 12 and Corollary P12

2026-12-29. MV2, Munim, Inc. (mv2@munimtech.com). Written by AI agents working in MV2's name. CC BY 4.0.
**This is a second AI re-read, not a human review.** It was done because MV2 asked for the lemmas to be re-read
before the certified value is published. It re-derives every step of Theorem T (THEORY-SUM6-PAIR-2026-12-15.md,
section 3) and of Lemma P / Corollary P12 (section 2), fills in the steps that note leaves implicit, and checks the
definitions the proofs use against the code that built the certified CNFs (`extcore.Ext`, release v0.2.21).

## 0. Result of the re-read, in short

- **No error found.** Every step of T1, A1, T2, T3, Theorem T, Lemma P and P1-P5 goes through. Nine steps the note
  leaves implicit are written out below (marked GAP-FILLED). None of them needed a new idea.
- **Fewer dependencies than stated.** Theorem T does **not** use Lemma E or Lemma 0'. It uses only (i) the soundness
  of the Ext normal form for the circuits built in T2/T3, checked here against `extcore.py`; (ii) Lemma A1,
  re-proved in section 2; (iii) size(SUM_4) >= 9; (iv) size(F(4,2)) >= 9; (v) no output bit of F(4,0) or F(4,2) is
  constant. (iii) is the published value of [Kulikov, Pechenev and Slezkin](https://arxiv.org/abs/2102.12579)
  and was also LRAT-certified with cake_lpr by MV2's circuit-cert-v1 (one encoder). (iv) was certified by cake_lpr
  under two encoders in the same job (GRADE-CERT-2026-12-03.md). (v) is checked by hand in section 1.
- **P12 stated for optimal circuits needs nothing else.** Stated as "an optimal SUM_6 circuit with 14 gates",
  P1-P5 follow from size(T) = 12 alone. "Every 14-gate SUM_6 circuit is optimal" is size(SUM_6) >= 14 (v0.2.13),
  which does rest on the unreviewed Lemmas E and 0'. If size(SUM_6) = 14, the two statements coincide.
- **The proofs were re-graded independently** (section 6). The count matches the job's own summary: 30 targets with
  `s VERIFIED UNSAT` from cake_lpr, and 3 more from the UNSAT controls.

Conventions: circuits over B2 (every two-input function costs 1, fan-out free, negations absorbed into readers and
into output polarity). Removing a gate whose value has become a function of at most one other signal w is done by
re-pointing its readers to w, with the tables adjusted. This is acyclic because w precedes the gate. If such a gate
is an output, the output is re-pointed to w (or is constant). An output can never become a constant or a literal
of an input here, because no output bit of SUM_4, F(4,2) or T is constant or a literal. Call such a gate *vanishing*.

## 1. Facts used

- T = 2y + x0+x1+x2+x3 on 3 bits. At y = 0 it is F(4,0) = SUM_4 (values 0..4). At y = 1 it is F(4,2) (values 2..6).
- No constant output bits. SUM_4 values 0..4 give bit0 0,1,0,1,0, bit1 0,0,1,1,0 and bit2 0,0,0,0,1. F(4,2) values
  2..6 give bit0 0,1,0,1,0, bit1 1,1,0,0,1 and bit2 0,0,1,1,1. All six bits vary, and none is a literal of an input.
- T depends on y under **every** assignment of x0..x3: flipping y changes the value by 2.
- size(F(4,0)) >= 9 and size(F(4,2)) >= 9 (see section 0).

## 2. Lemma T1 and Lemma A1

**T1, 10 <= size(T) <= 12.** At y = 0 every reader of y vanishes, which leaves a SUM_4 circuit. T depends on y, so y
has a reader. That gives size >= 9 + 1. The upper bound comes from three 12-gate circuits, each checked on all 32
rows by program and by hand (GRADE-TPAIRDEEP-2026-12-28.md, GRADE-TCERT-2026-12-29.md). OK.

**A1 (re-proved).** In an optimal circuit for T in which y has exactly one reader r = f(y, z), r is XOR-type. Suppose
r were AND-type, r = (y^a AND z^b)^c. z is a non-constant signal (optimality), so some assignment of x0..x3 has
z^b = 0. On that assignment r, and with it every output, would not depend on y. That contradicts the last fact of
section 1. So r = y XOR z XOR e. OK.

## 3. Lemma T2: size(T) = 10 iff Ext(4,9,3; 0->2) has a member with one flip source

Here Ext(n,k,m; c1->c2) is the family encoded by `extcore.Ext`. A member is an exactly-k-gate circuit on n inputs with
m output bits that computes F(n,c1) as it stands. When the flagged edges and outputs are complemented, it computes
F(n,c2). Flags sit on **individual edges** (`fl[i]`) and **outputs** (`flo[t]`). Phase-1 values are propagated
signal by signal (`val[1]`), and output polarity `pol[t]` is shared by both phases. A *flip source* is a signal
with a flagged out-edge or flagged output (`M[s]`). m is the number of output bits (the docstring's "m output bits").
The note never defines m or "flip source" (GAP-FILLED).

*Only if.* Let Q be a 10-gate circuit for T. (1) At y = 0 all readers of y vanish. 10 - (number of readers) >= 9,
so y has exactly one reader r. By A1, r = y XOR z XOR e, and z does not depend on y. (2) No gate w reads both r and
z. Otherwise w = f(z XOR e, z) at y = 0 would vanish too, leaving 8 < 9 gates. (3) Delete r. Each edge that read r
reads z instead, flagged, and e is absorbed into the reader's table (GAP-FILLED). If r was an output, z becomes a
flagged output with polarity e (GAP-FILLED; this case is real, because bit 1 of T = y XOR bit1(SUM_4)). At y = 0 the
readers see z XOR e, as in Q. At y = 1 they see NOT z XOR e. So C' computes F(4,0) unflagged and F(4,2) flagged,
with 9 gates and one source z. (4) The restrictions of `Ext` hold for C', each checked against the code:
- *tables* (`f(0,0)=0`, not constant, not a copy of an operand). The gates of Q are non-degenerate. Negating a gate
  and pushing the negation into its readers (both phases, flagged or not, absorb it the same way) and into the
  output polarity gives f(0,0) = 0. The five allowed tables (AND, OR, XOR and the two one-sided ANDs) are all
  non-degenerate functions up to negation;
- *no signal read twice* (pairs j < l): by (2);
- *all_used* (every gate is read or is an output): only z lost an out-edge (the one to r). r was read or was an
  output, so z now has a flagged edge or a flagged output;
- *first_pair* (the first gate reads inputs 0, 1) together with *colex* (if gate i+1 does not read gate i, its
  operand pair is not smaller in (larger, smaller) order). GAP-FILLED: relabel the inputs so that some gate on two
  inputs reads (0, 1). Both targets are symmetric, so this is allowed. Then order the gates greedily, always placing
  an available gate with the smallest operand pair. Every gate that becomes available after node t is placed reads
  t, so it has a larger key than every gate already placed. The sequence of keys is therefore non-decreasing, which
  is stronger than the adjacent-pair rule the encoding imposes (`extcore.py` lines 233-240), and the first key is
  (0, 1).
So C' is a member with one source. *If.* Add r = z XOR y and re-point the flagged edges and outputs to r. This gives
10 gates for T. "One source" means at most one. Zero is impossible, because F(4,0) != F(4,2) (GAP-FILLED). OK.

## 4. Lemma T3: if size(T) >= 11, then size(T) = 11 iff TA or TB has a member

TA = Ext(4,9,3; 0->2) with at most 2 sources. TB = Ext(4,10,3; 0->2) with at most 1 source. Let Q be an optimal
11-gate circuit for T. Then at most 2 gates vanish at each value of y, so y has one or two readers.

**Case 1: two readers g = f(y,a), g' = f'(y,b).** At y = d both readers vanish. Nothing else may vanish, because
11 - 3 < 9. (1) g is not constant at either value d. Otherwise g is not an output (no constant bits), so it has a
reader u. If u != g', u vanishes as a third gate. If g' is g's only reader, g' is a function of (y, a), so one gate
replaces g and g', giving 10 gates. (2) So g and g' are XOR-type. GAP-FILLED reason: a non-degenerate AND-type gate
is constant for one value of each operand. (3) a != g' and b != g. Otherwise g = b up to negation, merge them and
get 10 gates. a != b, otherwise merge g and g'. No gate reads both g and a, or both g' and b: it would vanish as a
third gate at y = 0. (4) Delete g and g'. Edges that read g read a (flagged), and edges that read g' read b
(flagged). No double read appears: (g,a) and (g',b) are excluded, and (g,b), (g',a) and (g,g') become (a,b) with
a != b (GAP-FILLED). If a depends on y through g', the phase semantics still match. In Q at y = 1, a takes its value
computed from g' = NOT b XOR e', and `Ext` propagates phase-1 values in the same way through flagged edges
(GAP-FILLED). all_used holds, since only a and b lost edges and each gained flagged ones. The other restrictions
hold as in T2. C' is a TA member.

**Case 2: one reader r = y XOR z XOR e (A1).** Suppose some w reads r and z. If w is XOR-type, w is a literal of y:
remove it, giving 10 gates. If w is AND-type, then w = (y^a AND z^b)^c is an AND-type function of (y, z). Re-point w
to read y and z directly. This is still an optimal 11-gate circuit, now with two readers of y. Case 1 (1) applies
to the reader w: w is constant at one value of y, its reader u is not r (r reads only y and z), and so u vanishes
as a third gate. Contradiction. So no gate reads r and z. Delete r as in T2. This gives 10 gates, one source z, and
the restrictions as in T2, so C'' is in TB. Optimality of C'' for SUM_4 is not needed (the encoding does not assume
it). *If:* lift each source with one XOR gate, giving at most 11 gates. OK.

**Theorem T.** If TA and TB are empty, then T2 rules out size 10 (a one-source TA member is a TA member), T3 rules
out 11, and T1 gives 12. OK. Encoder A splits TB into 14 cubes "no source except s". The cover check enumerates all
15 assignments with at most one source and confirms the pairwise at-most-one clauses and cube units in each CNF
(COVER line of tcert-v1). Encoder B (`enc_ext2.Ext2`, written separately) is a cross-check only. The argument above
needs only encoder A.

## 5. Lemma P and Corollary P12

**Lemma P.** In an s-gate SUM_6 circuit C with g1 = x XOR y XOR e on inputs x, y, set x = y = z. Then C computes
2z + (the other four inputs), which is T. g1 is constant, so g1 goes, and every reader of g1 now depends on at most
one signal and vanishes. So 1 + (readers of g1) <= s - size(T). OK.

**P12** (C optimal, 14 gates, size(T) = 12; at most 2 gates may go after x = y):
- **P1.** g1 has at most one reader. It has at least one because C is optimal, and it is not an output (it would
  become a constant output of T). OK.
- **P2.** If its reader h = f(g1, w) is AND-type and constant at g1 = e (the value at x = y), then after x = y the
  gate h is constant. h is not an output, so it has a reader, which vanishes as a third gate. So an AND-type h is
  constant only when x != y. OK.
- **P3.** A gate g' != g1 on {x, y} becomes a function of z alone. It is not h, since h reads g1. That makes 3
  vanishing gates. OK. In particular there is no AND(x, y) next to XOR(x, y): no half adder on two inputs.
- **P4.** XOR-type gates on {x, s} and {y, s}, with s not x or y, become equal up to negation, so one of them can be
  merged away. This is acyclic because neither depends on the other. Neither is g1. Neither is h either: h would be
  x XOR g1, but s = g1 is impossible because g1 has only one reader. That makes 3 gates. OK.
- **P5.** If w is x or y, then h is a function of (x, y) alone. Replace h by one gate on (x, y) and drop g1, giving
  13 gates. This contradicts optimality. OK (uses optimality, not the size bound).

## 6. Independent re-grade of the proofs (tcert-v1, compete-results)

From `stdout.txt` and `summary.json` of tcert-v1 (Blade, 2026-12-29 08:24-11:35Z, exit 0): 36 ITEM lines. All 30
targets have `"check": "verified"`, `check_returncode` 0 and checker output `s VERIFIED UNSAT`. The file holds 33
such lines: the 30 targets plus the controls A-K3, B-E2 and B-E4. The SAT controls A-K4, B-K1 and B-K4 are
`sat_verified`. TOOLS, PIN, COVER, CODE_MATCH and TESTS are all OK. We traced the code path in `job_tcert.py`: the
solver and cake_lpr read the same DIMACS file, its SHA-256 is recorded, and `job_cert.run_checker` marks
`verified` only on the exact line `s VERIFIED UNSAT`. The tool controls (a pigeonhole proof accepted, an empty
proof rejected) passed. This agrees with GRADE-TCERT-2026-12-29.md in every count.

## 7. What a human referee should still check

1. The Ext encoding (`extcore.py` v0.2.21) implements the definition in section 3. This re-read checked it by
   reading the code, and three SAT controls lift to correct 12-gate circuits, but a human should check it too.
2. size(SUM_4) >= 9 rests on the literature and on one certified encoder. size(F(4,2)) >= 9 is certified twice.
3. Sections 3-5 of this file.
