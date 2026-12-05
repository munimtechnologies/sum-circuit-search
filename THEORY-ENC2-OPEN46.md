# Fix and encode: 3 of search 2's open blocks closed, 11 more tied to SUM_6 >= 14 (post-hoc note, 2026-12-05)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name;
no human has checked this note yet. Text CC BY 4.0, code Apache-2.0.

**Status: post-hoc.** Written after search 2's grade
([GRADE-ENC2-2026-12-04.md](GRADE-ENC2-2026-12-04.md)), as the hand step the playbook
named for its 46 open blocks. It is not part of any frozen prediction and changes no
earlier grade. Every number is recomputed by `enc2open_sandwich.py`;
`test_enc2open_sandwich.py` checks the block list against search 2's raw output, every
encoder and every fix on all inputs, every whole route, and the table in
`results/enc2open-sandwich/enc2open.json`.

## Summary

- Search 2 tried five three-wire XOR-linear carry codes (L3a-L3e) and left **46 of
  2,417 blocks open**. 14 of the 46 are *consumers with plain binary outputs*: they
  read one three-wire code word plus P or D inputs (six input wires, all at weight 0)
  and write the value as P@0 + P@1 + P@2.
- **3 of the 14 are closed here** (all three use L3a): L3a+L3a (s_max 9), L3a+P+D
  (s_max 10), L3a+P+P+P (s_max 11, never tried by the solver). Search 2 is now
  **2,374 of 2,417 decided, none profitable, 43 open.**
- **The other 11 close exactly when counting six bits needs 14 gates.** For each of them
  a block at the largest profitable size, with the code's encoder in front, *is* a
  13-gate circuit for SUM_6. So a profitable block there would itself be a 13-gate
  circuit for counting six bits (the working range in this repository is 13 to 16 gates;
  PLAN-F51-CUBES-2026-12-03.md). And a proof that SUM_6 needs 14 gates closes all 11.
- size(SUM_6) >= size(F(5,1)) + 2 (Lemma 0', THEORY-SUM6-ADDENDUM.md). So the F(5,1)
  at 11 gates instance that jobs f51-cubes-v1 and f51-symcubes-v1 attack now decides
  these 11 blocks too.

## The two operations

A consumer B reads input groups at weight 0 and outputs their total value in binary.

1. **Encode** a group: put the code's encoder (XOR gates from plain bits to code wires)
   in front. L3a = (p, p^q, p^r), L3b = (p, q, p^q^r), L3c = (p, p^q, p^q^r) and
   L3d = (p, p^q, q^r) need 2 XOR gates; L3e = (p^q, p^r, p^q^r) needs 3 (three new
   wires); the pair D = (p, p^q) needs 1. This adds gates and keeps every bit.
2. **Fix** wires of a group to 0 (gate elimination). A fixed wire matters to the output,
   so some gate reads it; with that input constant, the gate computes a constant or a
   function of one wire, and can be removed (a negation is pushed into the gates that
   read it). Each fix removes at least one gate. We only allow fixes after which the
   group's value is the plain sum of its remaining wires: for L3a, p = 0 leaves
   (q, r) as plain bits; for D, p = 0 leaves q.

After both, the circuit counts m plain bits in binary, so for every route

    size(B) >= size(SUM_m) + (#fixed wires) - (#encoder gates),

with size(SUM_4) = 9 and size(SUM_5) = 11 (exact values listed by Kulikov, Pechenev and
Slezkin, [arXiv:2102.12579](https://arxiv.org/abs/2102.12579)) and size(SUM_6) >= 13.

For L3b, L3c and L3d, fixing p does not leave plain bits (it leaves a pair code), and
for L3e no single fix does; the test file shows that the L3b fix fails the check. For
those codes only the encoder route is used. (Fixing p and then encoding the pair that is
left gives the same bounds: one gate removed, one gate added, one bit lost; e.g. for
L3b+L3b it gives SUM_4 + 2 - 2 = 9.)

## The 14 blocks

| id | inputs | s_max | best route | bound | status | window |
|---|---|---|---|---|---|---|
| 1 | L3a+L3a | 9 | fix p in both: SUM_4 + 2 | 11 | closed | - |
| 2 | L3a+P+D | 10 | fix p in L3a and in D: SUM_4 + 2 | 11 | closed | - |
| 3 | L3a+P+P+P | 11 | fix p in L3a: SUM_5 + 1 | 12 | closed | - |
| 4, 7, 10 | L3b/L3c/L3d + same | 9 | encode both: 13 - 4 | 9 | closed if SUM_6 >= 14 | {9} |
| 5, 8, 11 | L3b/L3c/L3d + P + D | 10 | encode: 13 - 3 | 10 | closed if SUM_6 >= 14 | {10} |
| 6, 9, 12 | L3b/L3c/L3d + P+P+P | 11 | encode: 13 - 2 | 11 | closed if SUM_6 >= 14 | {11} |
| 13 | L3e+P+D | 9 | encode: 13 - 4 | 9 | closed if SUM_6 >= 14 | {9} |
| 14 | L3e+P+P+P | 10 | encode: 13 - 3 | 10 | closed if SUM_6 >= 14 | {10} |

s_max comes from the potentials (P 4.5, D 8, L3a-L3d 11.5, L3e 10.5, binary output
13.5) and matches search 2's "to=" values. The windows combine the bound with search 2's
"no circuit up to 8" answers (blocks 3 and 12 were never tried). In every open case a
profitable block must have exactly s_max gates, and s_max + encoder gates = 13.

## What it means

The three-wire XOR-linear codes were the obvious way around the P/D barrier for 4.5n.
For their consumers with binary outputs, the question is now the same as the six-bit
question this repository is already working on: one proof that SUM_6 needs 14 gates
closes all of them, and a single profitable one would be a 13-gate circuit for SUM_6.
The other 32 open blocks (producers, and consumers whose outputs are not plain binary)
need decoders, and the same argument is too weak for them (for example, the decoder of
P@0 + L3a@1 into binary needs 4 gates, which leaves a bound of 8 for an s_max of 8).

## Limits

- The argument is our own and has not been checked by a human expert. The encoders,
  fixes and routes are checked exhaustively by stdlib tests; gate elimination itself is
  standard but argued here in words.
- It uses size(SUM_4) = 9 and size(SUM_5) = 11 as published facts, and the "no circuit
  up to" values from one uncertified SAT run (only for the windows).
- As for every result in this repository, this is a barrier for block compositions with
  this potential, not a lower bound for SUM_n.
