# The sandwich bound on search 1's 22 open shapes (post-hoc note, 2026-12-02)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name;
no human has checked this note yet. Text CC BY 4.0, code Apache-2.0.

**Status: post-hoc.** This note was written after search 1's result
(results/sum-circuit-search-v1/GRADE-2026-12-02.md) and before search 1b
(job `sum-open-shapes-v1`, SEARCH1B.md) or any SUM_6 job returned. It is not part of
any frozen prediction. Every number below is recomputed by `open22_sandwich.py`;
`test_open22_sandwich.py` checks each decoder on every output pattern a correct block
can produce, and checks the table in `results/open22-sandwich/open22.json`.

## The bound

THEORY-BLOCKS.md, Lemma 1: put one pairing XOR in front of each pair input of a block
B on k input units, and a decoder of DEC(out) gates behind its outputs. The result
counts k bits in binary. So

    size(B) >= size(SUM_k) - #D_in - DEC(out).

B is profitable (could lower 4.5n) only if size(B) <= s_max. So the shape is closed as
soon as

    size(SUM_k) >= T := s_max + 1 + #D_in + DEC(out).

THEORY-BLOCKS.md computed DEC only for "reduced" outputs (one plain bit at weight 0 plus
one carry group at weight 1). Here we give an explicit decoder for every one of the 22
open shapes, including outputs with two groups at weight 0, a pair at weight 0, or a
group at weight 2. One fact makes several decoders cheap: the count is at most k = 6,
so a weight-2 bit and a carry into weight 2 are never both 1, and a pair at weight 2
never holds 2. An OR (or nothing at all) then replaces an adder.

Facts used: size(SUM_5) = 11 (exhaustive; Knuth, TAOCP 7.1.2; Kulikov, Pechenev and
Slezkin, arXiv:2102.12579), 13 <= size(SUM_6) <= 16 (lower bound: one gate-elimination
step, THEORY-SUM6.md Lemma 0; upper bound: arXiv:2102.12579).

## Result

| shapes | how many | which (ids in open22.json) |
|---|---|---|
| closed now | 4 | 9 (already in the grade, note 1), and new: 8, 13, 17 |
| closed if size(SUM_6) >= 14 | 10 | 3, 7, 15, 18, 20, 21, 22 (THEORY-BLOCKS.md Theorem 3) and new: 5, 11, 14 |
| closed by this bound only if size(SUM_6) = 16 | 8 | 1, 2, 4, 6, 10, 12, 16, 19 |

**The three new closures** (6 plain inputs, so #D_in = 0):

- P x6 -> P@0 + P@1 + P@1 + P@2 (s_max 8). Decoder: y0 = a, y1 = b XOR c,
  y2 = d OR (b AND c). 3 gates, so size(B) >= 13 - 3 = 10 > 8.
- P x6 -> P@0 + D@1 + P@2 (s_max 9). Decoder: y0 = a, y1 = x,
  y2 = d OR (p AND NOT x). 2 gates, so size(B) >= 11 > 9.
- P x6 -> P@0 + P@1 + D@2 (s_max 9). The pair at weight 2 holds at most 1, so its
  XOR wire is the top bit: no decoder gates. Any such block is itself a SUM_6 circuit,
  so size(B) >= 13 > 9.

All three need only size(SUM_6) >= 12 (fix one input to 0 and remove one gate it
feeds), which follows from size(SUM_5) = 11 alone. So, with search 1, **no one-column
P/D block on at most 6 input wires with any of these three output shapes beats 4.5n**,
and 18 of the 22 open shapes remain open.

**Ten shapes hinge on the 6-bit question.** For each of the 10 shapes with T = 14 the
sandwich bound with size(SUM_6) >= 13 already gives size(B) >= s_max. So such a block
could be profitable only with exactly s_max gates, and it would then give a 13-gate
SUM_6 circuit. If counting 6 bits needs 14 gates (the question of jobs `f51-direct-v1`
and `sum6-lb-v1`), all 10 close at once and the whole 6-wire one-column barrier rests
on the 8 shapes in the last row.

**The last 8** have a pair at weight 0 or two groups at weight 0 in their outputs, and
our decoders cost 5 to 7 gates. These decoders are upper bounds, not proved minimal; a
cheaper decoder would lower T. For now these 8 need the SAT solver (search 1b).

## Windows: the sizes still possible

Combining search 1's "no circuit up to" with the sandwich bound (size(SUM_6) >= 13),
a profitable block for 16 of the 18 open shapes would need exactly s_max gates. Only
P x6 -> P@0 + P@0 + D@1 (sizes 8-9) and P x6 -> D@0 + D@1 (sizes 8-10) keep a wider
window. The column `window` in open22.json lists them.

## What this means for search 1b (recorded before it returned)

Search 1b reruns 17 shapes, including the three closed here. Its frozen predictions
(SEARCH1B.md) are unchanged and will be graded as written. Theory now implies that
those three shapes are never profitable, so if search 1b reports a profitable circuit
for any of them, that would point to a bug in the encoder or in this note, and it
would be checked before anything else.

## Limits

The sandwich bound and the decoders are checked by exhaustive truth tables, but the
SAT answers they are combined with are not proof-certified yet (CERT-PLAN.md). The
lower bound size(SUM_6) >= 13 is our own elementary argument (THEORY-SUM6.md); the
three new closures do not depend on it.
