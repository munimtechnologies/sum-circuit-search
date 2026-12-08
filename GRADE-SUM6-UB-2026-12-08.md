# Grade: job sum6-ub-v1 (upper-bound search through the Lemma E construction), 2026-12-08

Apache-2.0 (code) / CC BY 4.0 (text). Made with AI agents working in MV2's name (MV2, Munim, Inc.).
Plan and frozen predictions: [PLAN-SUM6-UB-2026-12-07.md](PLAN-SUM6-UB-2026-12-07.md), committed before
the job ran. Results file: [results/sum6-ub-v1-2026-12-08.json](results/sum6-ub-v1-2026-12-08.json).
No human expert has checked this grade.

## 1. What ran, and one change from the plan

- **Machine change.** The plan named a sealed container on Tango (4 CPUs). That container waited for
  memory for over a day, so the same frozen code ran on MV2's Inspiron (Ubuntu, 4 slow CPUs, 15 GB) as a
  systemd user unit at the lowest CPU weight, shared with other work. Before the start, the SHA-256 of
  `job_sum6ub.py`, `test_sum6ub.py`, `extcore.py` and `test_extcore.py` (fetched from `main`) matched the
  committed copies, and the 29 unit tests passed. Limits were unchanged (A3 + U1: 2 h; U2 + U3: 6 h).
- Start 2026-12-08T02:21:37Z, finish 08:35:59Z, `DONE` = `exit=0`, `stderr.txt` empty.
- All numbers below are the job's own printed lines, read back verbatim by a read-only thread.

| step | instance | solver | seconds | status | lifted gates |
|---|---|---|---|---|---|
| A3 (control) | Ext(4,9,3; 0->1) | cadical195 | 221.4 | sat_verified | 11 |
| U1 | Ext(4,10,3; 1->2) | cadical195 | 612.5 | sat_verified | 12 |
| U1 | Ext(4,10,3; 1->2) | glucose4 | 856.4 | sat_verified | 12 |
| U2 | Ext(5,12,3; 0->1) | cadical195 | 21600.7 | timeout | - |
| U2 | Ext(5,12,3; 0->1) | glucose4 | 21602.6 | timeout | - |
| U3 | Ext(5,13,3; 0->1) | cadical195 | 21604.5 | timeout | - |
| U3 | Ext(5,13,3; 0->1) | glucose4 | 21605.8 | timeout | - |

`VERDICT control=CONTROL_OK f51=F51_LE_12 sum6=SUM6_NOT_IMPROVED`

Every `sat_verified` model passed all three checks: the two phases of C' (`phases_ok`), the lift by
`extcore.computes_offset`, and the independent evaluator `check_circuit` in `job_sum6ub.py`.

## 2. Frozen predictions

| id | statement | p | outcome | (p - o)^2 |
|---|---|---|---|---|
| P0 | control = CONTROL_OK | 0.95 | held | 0.0025 |
| P1 | f51 = F51_LE_12 (12-gate F(5,1) within 2 h) | 0.55 | held | 0.2025 |
| P2 | no CONFLICT / CONTRADICTS / BUG verdict | 0.97 | held | 0.0009 |
| P3 | a SUM_6 circuit under 16 gates | 0.15 | did not happen | 0.0225 |
| P4 | sum6 = SUM6_LE_14 | 0.04 | did not happen | 0.0016 |
| P5 | some U3 run ends unsat_in_family within 6 h | 0.10 | did not happen | 0.0100 |
| P6 | both U2 runs time out | 0.80 | held | 0.0400 |

Mean Brier score over P0-P6: 0.28 / 7 = **0.040**. Our main uncertainty was P1 (55%).

## 3. Hand check of the two 12-gate F(5,1) circuits

F(5,1) is the 3-bit binary value of 1 + x0 + x1 + x2 + x3 + x4 (values 1..6), LSB first. Output
negation is free, as everywhere in this repository (and `NOT g6` could equally be absorbed into g6 as
XNOR, since g6 feeds no gate). Netlists as printed by the job (`out/circuit-U1-*.txt`):

```
U1-glucose4                     U1-cadical195
g0 = XOR(x2, x4)                g0 = XOR(x1, x4)
g1 = XOR(x3, x4)                g1 = XOR(x0, g0)
g2 = XOR(x0, x1)                g2 = XOR(g1, x4)
g3 = XOR(x2, g1)                g3 = XOR(x2, x3)
g4 = OR(g0, g1)                 g4 = OR(g0, g2)
g5 = XOR(x0, g3)                g5 = XOR(g1, g3)
g6 = XOR(g2, g3)                g6 = XOR(g1, g4)
g7 = OR(g2, g5)                 g7 = XOR(x2, g5)
g8 = XOR(g3, g7)                g8 = OR(g3, g7)
g9 = OR(g4, g7)                 g9 = AND(g4, g8)
g10 = XOR(g4, g8)               g10 = XOR(g6, g8)
g11 = XOR(g9, g10)              g11 = XOR(g1, g9)
out0 = NOT g6, out1 = g10,      out0 = NOT g5, out1 = g10,
out2 = g11                      out2 = g11
```

**U1-glucose4.** Split the inputs into a triple T = {x2, x3, x4} with s1 = x2 + x3 + x4 and a pair
{x0, x1} with s2 = x0 + x1, so the target is 1 + s1 + s2. Then
- g3 = q = x2 XOR x3 XOR x4 (parity of s1); g4 = (x2 XOR x4) OR (x3 XOR x4) = 1 iff s1 is 1 or 2;
- g6 = x0 XOR x1 XOR q = parity of all five, so out0 = NOT parity = LSB of 1 + S. Correct on all rows.
- g7 = (x0 XOR x1) OR (x0 XOR q) = 0 iff x0 = x1 = q. So g7 = 1 when s2 = 1; when s2 = 0, g7 = q;
  when s2 = 2, g7 = NOT q. It depends on the inputs only through (s1, s2).
- out1 = g10 = g4 XOR g8 = g4 XOR q XOR g7.
- out2 = g11 = g9 XOR g10 = (g4 OR g7) XOR g4 XOR g7 XOR q = (g4 AND g7) XOR q.

Both outputs depend only on (s1, s2), so the twelve classes cover all 32 rows. Target: bit1 of 1 + S
is 1 iff S is 1, 2 or 5; bit2 is 1 iff S is 3, 4 or 5.

| s1 | q | g4 | s2 | g7 | out1 | out2 | S | 1 + S | want (bit1, bit2) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0, 0 |
| 0 | 0 | 0 | 1 | 1 | 1 | 0 | 1 | 2 | 1, 0 |
| 0 | 0 | 0 | 2 | 1 | 1 | 0 | 2 | 3 | 1, 0 |
| 1 | 1 | 1 | 0 | 1 | 1 | 0 | 1 | 2 | 1, 0 |
| 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 3 | 1, 0 |
| 1 | 1 | 1 | 2 | 0 | 0 | 1 | 3 | 4 | 0, 1 |
| 2 | 0 | 1 | 0 | 0 | 1 | 0 | 2 | 3 | 1, 0 |
| 2 | 0 | 1 | 1 | 1 | 0 | 1 | 3 | 4 | 0, 1 |
| 2 | 0 | 1 | 2 | 1 | 0 | 1 | 4 | 5 | 0, 1 |
| 3 | 1 | 0 | 0 | 1 | 0 | 1 | 3 | 4 | 0, 1 |
| 3 | 1 | 0 | 1 | 1 | 0 | 1 | 4 | 5 | 0, 1 |
| 3 | 1 | 0 | 2 | 0 | 1 | 1 | 5 | 6 | 1, 1 |

All twelve classes match, so the circuit computes F(5,1) on all 32 rows.

**U1-cadical195** is the same design with relabelled inputs: the triple is {x0, x1, x4} (g1 = its
parity pA, g4 = (x1 XOR x4) OR (x0 XOR x1) = 1 iff its count is 1 or 2), the pair is {x2, x3}, g5 is the
parity of all five (out0 = NOT g5), g8 = (x2 XOR x3) OR (x3 XOR pA) = 0 iff x2 = x3 = pA (the role of
g7 above), out1 = g10 = pA XOR g4 XOR g8 and out2 = g11 = pA XOR (g4 AND g8). The same table applies, so
it is also correct on all 32 rows.

The design in words: four gates encode the count of three bits as (parity, "count is 1 or 2"), which
determines it; four gates add the pair and the parity; four gates produce bits 1 and 2.

## 4. What it means

- **size(F(5,1)) = 12 exactly.** Upper bound: the two circuits above (each checked by two independent
  programs and by hand). Lower bound: G(5,1) >= 12 from Lemma E and the two-encoder certified UNSAT of
  job f51-cert-v1 ([GRADE-F51-CERT-2026-12-08.md](GRADE-F51-CERT-2026-12-08.md)). Lemma E and Lemma 0'
  are hand proofs reviewed so far only by AI agents. We found no published size for this function
  (searches in section 6).
- **SUM_6 stays at 14 to 16.** U2 (a 14-gate SUM_6 of the Lemma E lift shape) and U3 (15 gates) timed out
  on both solvers after 6 h. A timeout proves nothing in either direction.
- The A3 control again found an 11-gate SUM_5 circuit through the lemma (now in 221 s on the slower,
  shared Inspiron).

## 5. Next

- Pre-registered long run of U2 and U3 (same frozen code, 44 h each):
  [PLAN-SUM6-UB-LONG-2026-12-08.md](PLAN-SUM6-UB-LONG-2026-12-08.md).
- [THEORY-SUM6-EQ14-DRAFT.md](THEORY-SUM6-EQ14-DRAFT.md): duality G(n,c) = G(n,7-n-c), so
  G(6,1) = SUM_6, and the two shapes (Case A = the U2 family, Case B) any 14-gate SUM_6 circuit must have.
  Unreviewed draft.

## 6. Prior art for the exact value of F(5,1) (searched 2026-12-08)

- Web: 'exact circuit size sum of five bits plus one / 1 + x1 + ... + x5 binary counter 12 gates B2':
  arXiv:2102.12579 (SUM_5 = 11, a 16-gate SUM_6), arXiv:2509.13966 (asymptotic 4.5n - 2m upper bounds, a
  12-gate FA+FA+HA SUM_5, no exact small values; abstract re-read), this repository. No exact size of
  1 + SUM_5 found.
- Earlier searches (PLAN-SUM6-UB-2026-12-07.md, GRADE-F51-CERT-2026-12-08.md) found no published size of
  F(5,1) and no SUM_6 circuit under 16 gates.
