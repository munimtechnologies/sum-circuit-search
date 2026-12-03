# Grade of job sum6-lb-v1 (2026-12-03)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human has
checked this grade. Text CC BY 4.0. Graded verbatim by GRADING-PLAN-SUM6LB-2026-12-03.md (fixed before
the result). Predictions T0-T4, C5 and M6a-M6c were frozen on 2026-11-24 in THEORY-SUM6.md.

Run: shared compute queue, host "tango", 1 CPU, 1 GB, 2026-12-03 06:21:46 to 12:00:17 UTC (20,311 s).
Unit tests passed (`test_sum6rules`, exit 0). Result file: `results/sum6-lb-v1/results-sum6lb.json`
(unchanged), with `summary.json`.

## Runs (mode atmost unless named)

| run | limit (s) | seconds | status |
|---|---|---|---|
| SUM_4 at most 8 | 600 | 871.9 | timeout |
| F(4,1) at most 8 | 600 | 167.9 | unsat |
| F(4,1) at most 9 | 600 | 8.4 | sat_verified |
| F(4,2) at most 8 | 600 | 164.9 | unsat |
| F(4,2) at most 9 | 600 | 1.2 | sat_verified |
| SUM_5 at most 10 | 3,600 | 3,600.0 | timeout |
| F(5,1) at most 10 | 3,600 | 3,600.1 | timeout |
| F(5,1) at most 11 | 600 | 600.1 | timeout |
| SUM_5 at 11, rule set pruned0 | 1,200 | 94.7 | sat_verified |
| SUM_5 at 11, rule set pruned01 | 1,200 | 6.9 | sat_verified |
| SUM_6 at 13, rule set pruned0 | 10,800 | 10,800.1 | timeout |

`verdict`: **UNDECIDED_TIMEOUT**. `check5_ok`: true.

The SUM_4 run reports 871.9 s against its 600 s limit. The parent's timer fired late, probably because
the host was loaded or paused. It is a timeout either way and changes no reading.

## Predictions

| id | p | outcome | reading |
|---|---|---|---|
| T0 | 0.99 | failed | `sum4@8` timeout |
| T1 | 0.70 | held | `f41@8` unsat |
| T2 | 0.65 | held | `f42@8` unsat |
| T3 | 0.85 | failed | `sum5@10` timeout |
| T4 | 0.55 | failed | `f51@10` timeout |
| C5 | 0.95 | held | `check5_pruned0` and `check5_pruned01` sat_verified |
| M6a | 0.30 | failed | `sum6_13` timeout |
| M6b | 0.02 | failed | `sum6_13` timeout |
| M6c | 0.68 | held | `sum6_13` timeout |

Brier score over the nine (all testable): (0.9801 + 0.09 + 0.1225 + 0.7225 + 0.3025 + 0.0025 + 0.09 +
0.0004 + 0.1024) / 9 = **0.268**. That is worse than a constant 0.5 forecast (0.25). Most of the loss is
T0 and T3: we were confident the solver would re-prove the published sizes of SUM_4 and SUM_5 within 10 and
60 minutes, and it did not. In other runs on 2026-12-03 the same SUM_4 question took 158 s
(circuit-cert-v1) and 197 s (sum4-sandwich-v2), so the 600 s miss here reflects the machine as well as
the instance.

## Consistency checks

- K1 (Lemma 0'): `f41@8` unsat, `f51@10` timeout. No conflict.
- K2 (duality): `f41@8` and `f42@8` both unsat. No conflict.
- K3: `f41@9` and `f42@9` both sat_verified. No conflict.
- K4: `sum4@8` and `sum5@10` timed out. No conflict.
- K5: `check5_pruned0` sat_verified. No conflict.
- Cross-checks with f51-direct-v1: X1 (F(4,1), F(4,2) at 8 unsat in both) agrees. X2 (`f51@11` timeout
  here and in f51-direct's rule-free step) shows no conflict. X3 and X4 do not apply.
- Section 4 of the plan: `f51@11` is a timeout, so the extra reading does not apply.

## What this allows us to say

No claim on SUM_6. The plan allows a follow-up with the extra sound rules R3 and S'. This run files a
**rule-free** cube-and-conquer job for F(5,1) at 11 instead (PLAN-F51-CUBES-2026-12-03.md), because a
rule-free answer needs no hand-proved rules. The R3/S' follow-up stays available.
