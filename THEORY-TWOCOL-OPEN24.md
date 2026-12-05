# The sandwich bound on search 3's 24 open two-column shapes (post-hoc note, 2026-12-05)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name;
no human has checked this note yet. Text CC BY 4.0, code Apache-2.0.

**Status: post-hoc.** Written after search 3's grade
([GRADE-TWOCOL-2026-12-04.md](GRADE-TWOCOL-2026-12-04.md)), as the "next hand step" that
grade named. It is not part of any frozen prediction and changes no earlier grade.
Every number below is recomputed by `twocol24_sandwich.py`;
`test_twocol24_sandwich.py` checks each decoder on every output pattern a correct block
can produce, checks the shape list against search 3's raw `stdout.txt`, and checks the
table in `results/twocol24-sandwich/twocol24.json`.

## Summary

- **7 of the 24 open shapes are closed** by the argument below (ids 5, 9, 12, 14, 17,
  20, 22). With search 3, **1,932 of the 1,949 two-column shapes are now decided, and
  none is profitable.** 17 stay open.
- **9 of the 17 close at once if one small function needs 14 gates:** BA(5,1), the sum
  of five bits of weight 1 plus twice one bit of weight 2 (ids 2, 3, 4, 10, 11, 13, 21,
  23, 24). We know 12 <= size(BA(5,1)) <= 14.
- The other 8 (ids 1, 6, 7, 8, 15, 16, 18, 19) need either a better lower bound for
  BA(4,2) or BA(3,3), or the SAT solver.
- For 12 of the 17 open shapes a profitable block would need exactly s_max gates
  (window of one size). Ids 13 and 16 keep two sizes (8 or 9), and the binary ids 21,
  23, 24 keep two each.

## The bound for two columns

Search 3 asked about blocks B that read plain bits (P) and pairs (D = (p, p XOR q),
value p + q) at weights 0 and 1, and write P/D groups at weights 0, 1 and 2. With the
potential phi(P) = 9/2, phi(D) = 8 of search 1, B can lower the 4.5n bound only if
size(B) <= s_max = ceil(phi(in) - phi(out)) - 1.

Put one pairing XOR in front of each D input and a decoder of DEC gates behind the
outputs. The result computes, in binary,

    BA(a, b) = (sum of a bits of weight 1) + 2 (sum of b bits of weight 2),

where a counts the weight-0 input bits (a D input counts as two) and b the weight-1
input bits. This is THEORY-BLOCKS.md Lemma 1 with weighted inputs. So

    size(B) >= L(a, b) - #D_in - DEC(out)

for any lower bound L(a, b) <= size(BA(a, b)), and the shape is closed when
L(a, b) >= threshold = s_max + 1 + #D_in + DEC.

## Lower bounds for BA(a, b)

Facts: size(SUM_4) = 9 and size(SUM_5) = 11 (exact values listed by Kulikov, Pechenev
and Slezkin, [arXiv:2102.12579](https://arxiv.org/abs/2102.12579); SUM_4 = 9 was also
re-checked by our job sum4-sandwich-v2, an uncertified SAT run). Two operations on a
circuit for BA(a, b) give the bounds. Neither adds gates.

1. **Fix an input to 0 (gate elimination).** The input feeds some gate and is not
   itself an output. Fixing it turns that gate into a function of one wire, which can
   be removed. So the size drops by at least one.
2. **Identify two weight-0 inputs** (wire v := u). Then u + v = 2u, and u becomes a bit
   of weight 2. Gates that now read u twice are kept and counted, so the size does not
   grow.

| (a, b) | L | argument |
|---|---|---|
| (5, 1) | 12 | fix the weight-1 bit: SUM_5 remains, 11 + 1 |
| (4, 2) | 11 | fix both weight-1 bits: SUM_4 remains, 9 + 2 |
| (3, 3) | 10 | fix one weight-0 bit (one gate), identify the other two: the high outputs count 4 bits, 9 + 1 |
| (2, 4) | 11 | identify the two weight-0 bits: the high outputs count 5 bits |
| (1, 5) | 11 | fix the weight-0 bit: the high outputs count 5 bits |

The identification step is what closes id 20; without it L(2, 4) would be only 10.
The test file checks the arithmetic of both operations on every input.

## Decoders

The decoders are small adders. Two facts make some of them cheap. First, the block's
outputs encode a value of at most a + 2b, so two signals that would together exceed it
are never both 1, and an OR (or nothing) replaces an adder. Second, a pair at weight 2
in an output with value at most 7 holds at most 1, so its XOR wire is already the top
bit. The test file checks every decoder on every output assignment of value at most
a + 2b and fails if any value in 0..a + 2b is missing.

## The seven closures

| id | shape | (a, b) | DEC | size(B) >= | s_max |
|---|---|---|---|---|---|
| 5 | P x5 + P@1 -> P@0 + P@1 + P@1 + P@2 | (5, 1) | 3: y1 = g1 XOR g2, y2 = g3 OR (g1 AND g2) | 9 | 8 |
| 9 | P@0 + P@1 x5 -> P@0 + P@1 + P@2 + P@2 | (1, 5) | 2: half adder at weight 2 | 9 | 8 |
| 12 | P x5 + P@1 -> P@0 + D@1 + P@2 | (5, 1) | 2: unpair, OR into weight 2 | 10 | 9 |
| 14 | P x5 + P@1 -> P@0 + P@1 + D@2 | (5, 1) | 0: the weight-2 pair holds at most 1 | 12 | 9 |
| 17 | P x4 + P@1 x2 -> P@0 + P@1 + D@2 | (4, 2) | 1: unpair at weight 2 | 10 | 9 |
| 20 | P x2 + P@1 x4 -> P@0 + P@1 + D@2 | (2, 4) | 1: unpair at weight 2 | 10 | 9 |
| 22 | P@0 + P@1 x5 -> P@0 + P@1 + D@2 | (1, 5) | 1: unpair at weight 2 | 10 | 9 |

None of these blocks can have s_max or fewer gates, so none beats 4.5n.

## What remains

| status | ids | window of sizes still possible |
|---|---|---|
| closes if size(BA(5,1)) >= 14 | 2, 3, 4, 10, 11, 13, 21, 23, 24 | {8} for 2, 3, 4; {9} for 10, 11; {8, 9} for 13; {10, 11}, {11, 12}, {12, 13} for 21, 23, 24 |
| closes if size(BA(4,2)) >= 13 | 7, 16 | {8}; {8, 9} |
| closes if size(BA(4,2)) >= 15 | 6, 15 | {8}; {9} |
| closes if size(BA(3,3)) >= 13 | 1, 8, 18 | {8}; {8}; {9} |
| closes if size(BA(3,3)) >= 11 | 19 | {9} |

The windows combine the lower bound above with search 3's "no circuit up to" values.

**A new exact question.** Id 24 is BA(5,1) itself (s_max 13). So: does the function
"five bits plus twice a sixth bit" have a circuit of 13 gates or fewer? An upper bound of
14 comes from an 11-gate SUM_5 circuit (outputs s0, s1, s2) plus y1 = s1 XOR b,
y2 = s2 OR (s1 AND b): when s2 = 1 the count is 4 or 5, so s1 = 0. If 14 is optimal,
nine more shapes close and the two-column barrier rests on eight shapes. This is a
6-input, 3-output exact-synthesis instance of the same kind as F(5,1) at 11 gates
(jobs f51-cubes-v1 and f51-symcubes-v1), and the same cube-and-conquer code could be
pointed at it once those runs show what the solver can reach.

## Limits

- The argument is our own and has not been checked by a human expert. The decoders,
  the shape list and the table are checked by stdlib tests; the two operations on
  circuits (gate elimination and identifying inputs) are standard but are argued here
  in words, not machine-checked.
- It uses size(SUM_5) = 11 and size(SUM_4) = 9 as published facts.
- Search 3's "no circuit up to" values, used only for the windows, come from one
  uncertified SAT run.
- As for every result in this repository, this is a barrier for block compositions
  with the P/D potential, not a lower bound for SUM_n.
