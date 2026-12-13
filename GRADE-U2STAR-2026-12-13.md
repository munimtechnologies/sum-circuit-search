# Grade: job u2star-v1 (the restricted Case A family U2*, 14 cubes), graded 2026-12-13

Apache-2.0 (code) / CC BY 4.0 (text). Made with AI agents working in MV2's name (MV2, Munim, Inc.).
No human expert has checked this. Plan and frozen predictions: [PLAN-U2STAR-2026-12-12.md](PLAN-U2STAR-2026-12-12.md)
(committed before the job ran, release v0.2.17). Raw results: [results/u2star-v1-2026-12-12.json](results/u2star-v1-2026-12-12.json)
and [results/u2star-v1-2026-12-12-stdout.txt](results/u2star-v1-2026-12-12-stdout.txt).

## Question

Is there a 14-gate circuit for SUM_6 (published upper bound 16, arXiv:2102.12579; our lower bound 14)? By Theorem A*
(unreviewed), there is one if and only if the restricted Case B family or the restricted Case A family U2* has a
member. This job asked the U2* half, split into 14 cubes.

## What ran

Sealed job on MV2's Dell (3 CPUs, peak 0.6 GB), python:3.12, PySAT 1.9.dev27 (CaDiCaL 1.9.5).
Started 2026-12-12 12:46:00Z (job clock); unit tests passed (`run-01` exit 0). The job was stopped by the sealed
runner's 12-hour cap (`run-02` exit 124, 44,521 s) during pass 2, so it printed no VERDICT line. As the plan
says, answers given before the stop count, and a cube without an answer is open.

Code hashes (printed by the job): extcore.py `729de04e...`, job_sum6ub.py `d3039800...`, u2star.py `0716b9a7...`,
job_u2star.py `79736a7e...`, test_u2star.py `5e5f779d...`.

## Every step

| step | limit (s) | seconds | answer |
|---|---|---|---|
| V1 U2Star(2,3,2) | 600 | 1.2 | SAT, verified (5-gate full adder) - expected SAT |
| V2 U2Star(2,2,2) | 600 | 0.8 | UNSAT - expected UNSAT |
| V3 U2Star(3,6,3) | 600 | 1.2 | UNSAT - expected UNSAT |
| V4 U2Star(4,9,3) | 3,600 | 15.0 | SAT, verified (11-gate SUM_5 circuit) - expected SAT |
| M-f00-m110 | 1,800 | 4.2 | **UNSAT (cube closed)** |
| M-f00-m000, m001, m010, m011, m100, m101 | 1,800 then 7,200 | 1,800.9-1,801.9, then 7,201.6-7,216.7 | timeout, timeout |
| M-f01-m010, m011, m110 | 1,800 then 7,200 | 1,800.3-1,800.6, then 7,200.5-7,200.6 | timeout, timeout |
| M-f10-m100, m101, m110 | 1,800 then 7,200 | 1,880.2-1,943.5, then 7,201.4-7,201.6 | timeout, timeout |
| M-f11-m110 | 1,800 | 1,802.2 | timeout; its pass-2 solve never started (12-hour cap) |

`CONTROLS {"V1": "OK", "V2": "OK", "V3": "OK", "V4": "OK"}`; `PASS1 answered=1 timeout=13`.
Both found control circuits passed all four checks (phases, lifted circuit on every row, the independent checker
that shares no code, cube). We re-checked the V1 circuit by hand on all 8 rows: gates x0^x2, x1^x2,
t = NOT(x0^x2) AND (x1^x2), sum = x0^(x1^x2), carry = x1^t, which is the majority of the three bits in every case.

Verdicts by the frozen rules, read from the step lines: control = CONTROL_OK, no bug, u2star = **U2STAR_OPEN**,
closed cubes 1 of 14 (f00-m110: gate 0 has no flipped edge, and inputs 0 and 1 are the two flip sources).

## Predictions

| id | statement | p | outcome | Brier |
|---|---|---|---|---|
| Q0 | unit tests pass and control = CONTROL_OK | 0.70 | yes | 0.0900 |
| Q1 | no bug, no CONFLICT verdict | 0.95 | yes | 0.0025 |
| Q2 | V4 verified SAT within 3,600 s | 0.80 | yes (15.0 s) | 0.0400 |
| Q3 | at least 7 of 14 cubes answered | 0.35 | no (1) | 0.1225 |
| Q4 | no cube answered | 0.35 | no (1) | 0.1225 |
| Q5 | u2star = SUM6_LE_14 | 0.03 | no | 0.0009 |
| Q6 | u2star = U2STAR_EMPTY_BY_CUBES | 0.15 | no | 0.0225 |

Mean Brier 0.0573 (sum 0.4009 over 7). All seven went the way we called more likely. The largest
penalties are Q3 and Q4 (35% each, both no): we were unsure whether the cubes would be easy or impossible, and the
truth was in between (one answered, 13 not).

## What it means

- Nothing new about size(SUM_6): it stays 14 to 16. No 14-gate circuit was found, and U2* was not shown empty.
- One of the 14 cubes of U2* is empty. The other 13 resisted 2.5 hours each of CaDiCaL.
- The encoder passed four known-answer checks, including the 11-gate SUM_5 member Lemma L predicts.
- A planning error: pass 2 (13 cubes x 7,200 s on 3 workers, 5 rounds) could not fit in the 12-hour cap after
  pass 1, so M-f11-m110 lost its long solve. The next job computes rounds x limit before it is filed.

## Also: casebcube-v1, sealed copy on the Blade (not graded)

The sealed copy of the Case B cube job (PLAN-CASEBCUBE-2026-12-11.md) ran on the Blade from 2026-12-12 07:20Z and was
stopped by the runner after 4,013 s (`run-02` interrupted, exit 143). Before that: unit tests passed (30), the
controls K1, K2 and K3 were all OK (K1-h02 and K3-h07 verified SAT, the other control cubes UNSAT as expected), and the
first 8 main cubes (M-h00..M-h03, s0 and s1) timed out at 1,200 s. A killed job is not graded. The frozen copy on
MV2's Inspiron (2 workers, longer pass 2) is still running and will be graded on its own results.

## Next

Job u2star-v2 (parts a and b, [PLAN-U2STAR2-2026-12-13.md](PLAN-U2STAR2-2026-12-13.md)) re-runs the 13 open cubes with
two more restrictions that follow from published results (at least 4 AND-type gates, by Boyar and Peralta's
multiplicative complexity of the Hamming weight; at most 3 readers per input, because size(SUM_4) = 9), 5 hours
per cube, on two machines.
