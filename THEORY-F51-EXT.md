# Lemma E: an 11-gate F(5,1) circuit is a 9-gate F(4,1) circuit with two flipped wires (added 2026-12-05)

Apache-2.0. Made with AI agents working in MV2's name (MV2, Munim, Inc.). No human expert has checked
this proof yet. Written and committed **before** job `f51-ext-v1` (PLAN-F51-EXT-2026-12-05.md) has run.

## Why

THEORY-SUM6-ADDENDUM.md (Lemma 0') gives size(SUM_6) >= size(F(5,1)) + 2, so **"F(5,1) has no circuit
of 11 gates" proves size(SUM_6) >= 14** (published bounds: 13 <= size(SUM_6) <= 16). That one question
also closes 11 open blocks of search 2 (THEORY-ENC2-OPEN46.md) and, through the same hinge, the
one-column barrier (THEORY-BLOCKS.md, Theorem 3). Direct SAT attacks on F(5,1) at 11 gates have not
finished: f51-direct-v1 (3 h with rules, 2.3 h plain) and all 300 cubes of f51-cubes-v1 timed out
(GRADE-F51-2026-12-03.md, GRADE-F51-CUBES-2026-12-05.md). This note turns the 5-input, 11-gate
question into an equivalent 4-input, 9-gate one.

Notation as in THEORY-SUM6.md: F(k, c) is the binary value of c + (number of ones among k bits), 3
output bits, basis B2 (all two-input gates), outputs may be negated for free. G(k, c) = size(F(k, c)).
Facts used: G(4,2) >= 9 (f42@8 UNSAT, LRAT-certified, GRADE-CERT-2026-12-03.md); G(4,1) = G(4,2) by
duality (THEORY-SUM6-ADDENDUM.md); a 9-gate F(4,1) circuit exists (job_f51.py, F41_NINE); so
G(4,1) = G(4,2) = 9 and, by Lemma 0', G(5,1) >= 11. Also size(SUM_4) = 9, size(SUM_5) = 11
(Kulikov, Pechenev, Slezkin, arXiv:2102.12579; both re-derived by our own jobs).

## Lemma E

Let n >= 2 and c >= 0 with n + c + 1 < 8, and let s be an integer with
(i) G(n-1, c) >= s - 2, (ii) G(n-1, c+1) >= s - 2, (iii) G(n, c) >= s, (iv) no output bit of
F(n-1, c) or of F(n-1, c+1) is constant (true for SUM_4, F(4,1), F(4,2), SUM_5 and F(5,1), the only
cases used below: their values run over 0..4, 1..5, 2..6, 0..5 and 1..6).
Let C be a circuit of exactly s gates computing F(n, c). Then C has an input x such that:

1. x is read by exactly two gates g, g', and both are XOR-type: g = x XOR a XOR e, g' = x XOR b XOR e'
   with constants e, e' and signals a != b, neither of which is g or g';
2. setting x = 0 and deleting g and g' (every edge or output that read g now reads a, with the
   constant e absorbed into the reader or the output polarity; the same for g' and b) leaves an
   (s-2)-gate circuit C' computing F(n-1, c);
3. complementing exactly those redirected edges and outputs turns C' into a circuit computing
   F(n-1, c+1) (this is C at x = 1).

Conversely, from any circuit C' with k gates on n-1 inputs and any set of its edges and outputs that
leave at most two signals a, b, such that C' computes F(n-1, c) and the complemented version
computes F(n-1, c+1), inserting g = a XOR x and g' = b XOR x gives a circuit of at most k + 2 gates for
F(n, c) (the lifted circuit; extcore.lift builds it and the job checks it on every row).

**Proof.** C is optimal by (iii), so every gate is non-degenerate (depends on both its operands),
reads two different signals, and is read by a gate or is an output. Set an input x to a constant d:
each gate reading x becomes a function of one signal and can be removed (negations move into the
readers or the output polarity); a gate that becomes constant can be removed together with every
gate that reads it. What is left computes F(n-1, c+d), so by (i) and (ii) **at most 2 gates can
disappear, for d = 0 and for d = 1.**

*An input of fan-out 2 exists.* The first gate of C in topological order reads two inputs x, y.
If both had fan-out 1, then with all other inputs 0 the outputs would depend on (x, y) only through
that gate's single bit, but c + x + y takes three values with three different binary codes
(c + 2 < 8). So x (say) is read by at least two gates; fixing x removes all of them, so exactly two:
N(x) = {g, g'}.

*Both readers are XOR-type.* Suppose g is not: then g is constant for some value d of x. With x = d,
g' and g go, and g is not an output (by (iv), no output bit of F(n-1, c+d) is constant). So g has a
reader h, which reads the constant and goes
too. If h != g', three gates go: impossible. If h = g' and h is g's only reader, then g' reads x and
g, and g reads x and some h0, so g' is a function of (x, h0) alone: replacing g and g' by one gate on
(x, h0) gives s - 1 gates for F(n, c), against (iii). So g, and likewise g', is XOR-type:
g = x XOR a XOR e and g' = x XOR b XOR e'.

*a and b.* a = g' would make g = x XOR (x XOR b XOR e') XOR e a function of b alone, so g would be
degenerate; likewise b != g. If a = b then g' = g XOR e XOR e', a duplicate of g or of its negation,
and deleting g' (redirecting its readers) gives s - 1 gates: impossible. So a != b.

*C'.* At x = 0, g = a XOR e and g' = b XOR e'. Redirect their readers and outputs to a and b,
absorbing e and e'. The result C' has s - 2 gates and computes F(n-1, c); no other gate changed. At
x = 1, g = NOT a XOR e and g' = NOT b XOR e', which is C' with exactly the redirected edges and outputs
complemented; it computes F(n-1, c+1). The converse is direct evaluation. QED.

**What C' also satisfies** (these are the extra clauses of extcore.Ext; each holds for every C' of
the lemma when s - 2 = G(n-1, c), which is the case in all uses below):
- C' is an optimal circuit for F(n-1, c), so its gates are non-degenerate and may be normalised
  (f(0,0) = 0); complementing an edge commutes with moving a negation into the reader.
- No gate of C' reads one signal twice (otherwise it is degenerate and C' could shrink).
- Every gate of C' is read or is an output (a gate read only by g in C is read in C' by g's readers).
- Symmetry: F(n-1, c) and F(n-1, c+1) are both symmetric, so inputs may be renamed together; the first
  gate of C' reads inputs 0 and 1. Gates may be reordered topologically; the lexicographically least
  order makes the operand pairs of consecutive independent gates non-decreasing (colex). Both hold at
  once because (0, 1) is the least pair (argument in extcore.Ext's docstring and PLAN).

## Uses

| instance | (n, c, s) | conditions (i)-(iii) | meaning of the reduced question |
|---|---|---|---|
| **B (main)** | (5, 1, 11) | G(4,1) = 9, G(4,2) = 9, G(5,1) >= 11 | 9 gates on 4 inputs: F(4,1), and F(4,2) after flipping wires from <= 2 signals. **UNSAT <=> G(5,1) >= 12 => size(SUM_6) >= 14** |
| A3 (control, must be SAT) | (5, 0, 11) | SUM_4 = 9, G(4,1) = 9, SUM_5 = 11 | 11-gate SUM_5 circuits exist, so the reduced question must be SAT |
| A4, A5 (controls) | (5, 0, 10), (5, 1, 10) | reduced at 8 gates | UNSAT (SUM_4 and F(4,1) need 9) |
| C (only if B is SAT) | (6, 0, 13) | SUM_5 = 11, G(5,1) = 11, SUM_6 >= 13 | 11 gates on 5 inputs: SUM_5 and, flipped, F(5,1). UNSAT <=> size(SUM_6) >= 14 |

For B, the reduced instance has 4 inputs, 9 gates and 2 x 16 rows (about 710 variables) instead of
5 inputs, 11 gates and 32 rows; the choice of x (5 ways) and the two XOR gates are gone.

## What is new, and limits

Prior art (searched 2026-12-05): gate elimination by fixing inputs is classical (Schnorr 1974;
Stockmeyer 1977; Golovnev, Hirsch, Knop, Kulikov, TCS 2018); exact SAT synthesis of small circuits is
standard (Kulikov, Pechenev, Slezkin, arXiv:2102.12579; Knuth TAOCP 7.1.2). We found no work that
turns the equality case of one gate-elimination step into an exact two-phase SAT instance on one input
fewer, and no published lower bound for size(SUM_6) above 13 or for size(F(5,1)) above 11. A recent
public question (alexanderskulikov/circuit_improvement issue 13, 2026-12-02) concerns single-output
six-input symmetric functions, not SUM_6.

Limits: the proof is hand-written by AI agents and unchecked by a human expert; an UNSAT answer from B
is a solver answer until a checked proof certificate (LRAT) exists; the conclusion rests on the
certified G(4,2) >= 9, on duality, and on this lemma.
