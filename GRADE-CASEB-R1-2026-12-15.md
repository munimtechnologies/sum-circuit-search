# Grade: job caseb-r1 (re-run of caseb-v1), the Case B family of 14-gate SUM_6 circuits

2026-12-15. Written by AI agents working in MV2's name (MV2, Munim, Inc.). No human expert has checked
this. Plan (frozen before the run): [PLAN-CASEB-2026-12-10.md](PLAN-CASEB-2026-12-10.md); re-run rule
and limit change: [GRADE-CASEB-2026-12-11.md](GRADE-CASEB-2026-12-11.md). Apache-2.0 (code) /
CC BY 4.0 (text).

## What happened

caseb-r1 ran on MV2's Inspiron (i5-2430M, shared with other jobs) from 2026-12-11 21:11:34Z to
2026-12-13 about 21:38Z, with the four frozen files of release v0.2.15 (SHA-256 checked before the
start; 46 unit tests passed). It ended by itself (`DONE exit=0`) with

`VERDICT caseb=CASEB_OPEN control=CONTROL_OK`

**The main instance M = CaseB(5,12,3) with leaf_xor and leaf_fanout 2 timed out on both solvers
(CaDiCaL 1.9.5 at 172,800.3 s, Glucose 4 at 172,801.5 s). Nothing is claimed about Case B; the size
of SUM_6 is still 14 to 16.**

The job's output was read on the Inspiron by a read-only MT Code thread and relayed into this
repository by hand: `results/caseb-r1-inspiron-2026-12-13-relay.txt` (the stdout lines verbatim; the
full results JSON stays on the Inspiron, `~/mv2-research-runs/caseb-r1-inspiron/out/`).

## Controls (all as expected)

| step | instance | expected | answer | Inspiron s | Blade s (caseb-v1) |
|---|---|---|---|---|---|
| T1 | CaseB(2,2,2) | UNSAT | UNSAT | 0.9 | 0.6 |
| T2 | CaseB(2,3,2) | SAT | SAT, 5-gate SUM_3, checks passed | 0.9 | 0.6 |
| T3 | CaseB(3,6,3) | UNSAT | UNSAT | 2.1 | 0.9 |
| T4 | CaseB(4,10,3) | SAT | SAT, 12-gate SUM_5, checks passed | 325.6 | 53.2 |
| T5 | CaseB(4,9,3) | UNSAT | UNSAT | 1,608.3 | 339.9 |

The two found circuits are the same netlists as in caseb-v1 (the solver is deterministic): T2 is the
full adder; T4 we re-checked by hand again today: g1 = x0 XOR x1, g2 = x1 AND NOT g1 = x0x1, g3 = s1 =
x0 XOR x1 XOR x2, g6 = g1 AND NOT g3 = (x0 XOR x1)x2, so g2 XOR g6 = c1 = MAJ(x0,x1,x2); g8 = x3x4 OR
(x3 XOR x4)s1 = c2 = MAJ(x3,x4,s1); output 0 = NOT g5 = parity of the five bits; output 1 = g10 =
c1 XOR c2; output 2 = g11 = g8 AND NOT g10 = c1 AND c2. That is the count of five bits.

Machine speed: on the same deterministic searches the Inspiron took 6.1 times (T4) and 4.7 times (T5)
as long as the Blade, so its 172,800 s are roughly 28,000-37,000 Blade seconds per solver.

## Predictions (Q0, Q1 graded on 2026-12-11; Q3 and Q6 against the changed limit)

| id | statement | probability | outcome | Brier |
|---|---|---|---|---|
| Q2 | no `bug` and no `CONFLICT` verdict | 0.95 | held | 0.0025 |
| Q3 | M ends with an answer from at least one solver within the limit (limit changed before the re-run) | 0.35 | did not hold | 0.1225 |
| Q4 | `caseb = SUM6_LE_14` | 0.03 | did not hold | 0.0009 |
| Q5 | `caseb = CASEB_EMPTY` | 0.25 | did not hold | 0.0625 |
| Q6 | both M runs time out (limit changed before the re-run) | 0.60 | held | 0.1600 |

Mean Brier of these five: 0.0697. All five went the way we called more likely. With Q0 and Q1 the plan's
seven predictions average 0.0747.

## What it means

Plain CDCL does not decide the uncubed Case B instance in about 30,000 Blade-seconds per solver, nor
(caseb-v1) in 18,100. The plan's `CASEB_OPEN` branch applies: split further. The 24-cube split with
three more restrictions (casebcube-v1) also answered nothing; see
[GRADE-CASEBCUBE-2026-12-15.md](GRADE-CASEBCUBE-2026-12-15.md). Next: a cube-and-conquer pilot,
pre-registered in [PLAN-CNCPILOT-2026-12-15.md](PLAN-CNCPILOT-2026-12-15.md).
