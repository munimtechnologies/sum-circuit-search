# Grade: job cncdeep-v1. Do the hard Case B sub-cubes fall when split 4 levels deeper?

Graded 2026-12-23 by AI agents working in MV2's name (MV2, Munim, Inc.), against the frozen plan
PLAN-CNCDEEP-2026-12-16.md, which was committed before the job ran (tag v0.2.23). Apache-2.0 (code) / CC BY 4.0
(text). No human expert has checked this.

**Verdict line (verbatim):** `VERDICT A_explore=HARD2 B=DEEPER2 budget_stop=False closed_A_explore=1/6 closed_B=9/17 control=CONTROL_OK`

**Short answer.** Every check passed and no circuit was found. Splitting the 17 hard Case B sub-cubes 16 ways closed
9 of them, exactly the frozen DEEPER2 threshold of 9. The other 8 still have children that time out at 300 s. The
projected cost of the whole Case B cube rose from at least 139,273 to at least 447,310 CPU seconds, and that figure is
still a lower bound. In the exploratory U2* sample, only 1 of 6 sub-cubes closed. size(SUM_6) is still somewhere from
14 to 16.

## Run

The job ran in a sealed `python:3.12` container on MV2's Blade (AMD Ryzen 9 5900HX), with 6 CPUs, 3 GB and 6
workers. It started 2026-12-17 05:40Z and finished 07:29Z: 6,513 s in total, 5,717 s in the main step. Peak memory was
0.72 GB. The solver was CaDiCaL 1.9.5 through PySAT 1.9.dev27. march_cu was built from github.com/marijnheule/CnC at
commit 705b60c6491ef2b61988b3ce6ac674be1b90571d (the plain `make` failed; the permissive rebuild worked, as in the
pilot). All 13 fetched files matched the pilot's SHA-256 hashes (`FETCH fetched=13 failed=0 differ_from_pilot=0`).
Unit tests: 11 run, OK. Every hash is in the `CODE` line of `results/cncdeep-v1/stdout.txt`.

## Checks

| check | result |
|---|---|
| instances (V4, K3-h07-s0, A, B): vars, clauses, CNF SHA-256 equal to the pilot's | 4 of 4 equal |
| parent check: march_cu depth 10 again, copied literals compared | B 17/17, A 6/6 matching |
| control V4 c29 (want SAT), 16 children | FOUND: d07 gives a checked circuit, the other 15 are UNSAT |
| control V4 c28 (want UNSAT), 16 children | CLOSED: 16 UNSAT |
| control K3-h07-s0 c12 (want SAT), 16 children | FOUND: d12 and d14 give checked circuits; 10 UNSAT, 4 time out at 120 s |
| control K3-h07-s0 c3 (want UNSAT), 16 children | CLOSED: 16 UNSAT |
| verdict | CONTROL_OK, no bug, no error, no budget stop |

## B: the 17 timed-out sub-cubes of CaseBX(5,12,3) cube h=0 slot 0

march_cu split every parent itself (it never fell back to the simple splitter) into 9 to 16 children, 254 in all. Of
these, 218 were answered (all UNSAT) and 36 timed out at 300 s.

| parent | children | answered | state | cost (s) |
|---|---|---|---|---|
| c00046 | 16 | 13 | OPEN | 2,366.78 |
| c00111 | 9 | 1 | OPEN | 2,401.38 |
| c00123 | 16 | 16 | CLOSED | 578.74 |
| c00152 | 16 | 16 | CLOSED | 361.66 |
| c00264 | 16 | 16 | CLOSED | 692.47 |
| c00274 | 16 | 16 | CLOSED | 219.64 |
| c00289 | 16 | 16 | CLOSED | 766.53 |
| c00290 | 16 | 16 | CLOSED | 445.63 |
| c00336 | 16 | 16 | CLOSED | 192.62 |
| c00337 | 16 | 16 | CLOSED | 333.19 |
| c00364 | 16 | 16 | CLOSED | 838.50 |
| c00421 | 16 | 14 | OPEN | 1,103.47 |
| c00459 | 16 | 15 | OPEN | 675.84 |
| c00650 | 14 | 8 | OPEN | 2,136.76 |
| c00670 | 16 | 7 | OPEN | 3,455.76 |
| c00730 | 9 | 5 | OPEN | 1,486.83 |
| c00824 | 14 | 11 | OPEN | 1,142.03 |

The frozen summary was 9 closed and 8 open (Wilson 95% interval for the closed share: 0.31 to 0.74). The mean parent
cost was 1,129.28 s. The projected cost of the whole cube is 874/40 x (1,274.04 + 17 x 1,129.28) = 447,310.4 CPU s.
That is a lower bound, because the open parents count each timeout as exactly 300 s. The frozen verdict is
**DEEPER2**: at least half the parents closed, but not all.

**Where the hard part is (exploratory; not a frozen prediction).** Closures follow march_cu's first literals. Among
the parents that start with +757 and -1581 and -1598, all 7 closed. Among the +757 +1581 parents, 2 of 4 closed. Among
the +757 -1581 +1598 parents, 0 of 2 closed. Among the four -757 parents, none closed. Overall, +757 parents closed 9 of
13 times and -757 parents 0 of 4 times (under random placement of the 9 closures, a 0-of-4 split has probability 0.03).
In the pilot, -757 was the easy branch (16 of 20 sampled sub-cubes answered). The few -757 sub-cubes that resisted are
now the hardest. The plan expected the opposite direction ("-757 easy, +757 hard"). This is a pattern in a sample,
not a result.

## A (exploratory, no verdict): 6 of the 25 timed-out U2* sub-cubes (seed 20261216)

Parents c00068, c00210, c00281, c00289, c00298 and c00335 were split into 81 children: 54 were answered (all UNSAT)
and 27 timed out. Only c00298 closed. The rule gives HARD2, and the projected cost is at least 548,720.6 CPU s for
the cube. U2* stays hard under cube and conquer at this depth, as the pilot found.

## Predictions (frozen 2026-12-16)

| id | statement | p | outcome | Brier |
|---|---|---|---|---|
| D0 | tests pass, all four instance hashes equal, CONTROL_OK, no bug | 0.78 | TRUE | 0.0484 |
| D1 | march_cu (not the simple splitter) splits all 17 B parents | 0.85 | TRUE | 0.0225 |
| D2 | at least one of the 17 B parents is CLOSED | 0.80 | TRUE (9) | 0.0400 |
| D3 | at least 9 of the 17 are CLOSED (DEEPER2 or better) | 0.40 | TRUE (exactly 9) | 0.3600 |
| D4 | all 17 are CLOSED | 0.08 | FALSE | 0.0064 |
| D5 | B is FEASIBLE | 0.04 | FALSE | 0.0016 |
| D6 | a circuit is found in A or B | 0.01 | FALSE | 0.0001 |
| D7 | (A) at least one of the 6 A parents is CLOSED | 0.40 | TRUE (c00298) | 0.3600 |
| D8 | no budget stop: every child is started | 0.80 | TRUE | 0.0400 |
| D9 | parent check matches 17/17 (B) and 6/6 (A) | 0.85 | TRUE | 0.0225 |

Eight of the ten went the more likely way. D3 and D7, both given 0.40, came true. Mean Brier score: 0.0902. The
forecasts were somewhat pessimistic about how much one extra 16-way split helps.

## What follows

The frozen plan (section 5) says that after **DEEPER2**, a recursive version (re-split every child that times out,
up to 2 more levels) is measured on a few parents before any long run. That measurement is **deferred, not
dropped**, for one reason. The cheaper job tpairdeep-v1 (PLAN-TPAIRDEEP-2026-12-23.md) decides whether size(T) = 12
for T = 2y + x0 + x1 + x2 + x3. If it does, Corollary P12 (THEORY-SUM6-PAIR-2026-12-15.md) adds five restrictions
(P1-P5) to both SUM_6 families. Those restrictions would change the instances, and any cost measured now would
describe an encoding that is about to be replaced. If tpairdeep-v1 does not give size(T) = 12, the recursive
measurement runs on the current encoding as planned, starting with the 8 open B parents.

Rough budget, for scale only: if all 24 Case B cubes cost what this one projects, Case B needs at least 24 x 447,310
CPU s, which is about 124 CPU-days. Since that is a lower bound, plain cube and conquer on the current encoding would
take months on MV2's machines. New restrictions matter more than more CPU.

Nothing here claims a family is empty. The UNSAT sub-cubes are CaDiCaL answers without proof files.

## Files

`results/cncdeep-v1/`: `stdout.txt` (every child line), `results-cncdeep.json`, `summary.json`, `tests.txt` and the
control circuits (`circuit-V4-c00029-d07.*`, `circuit-K3-h07-s0-c00012-d12.*`, `circuit-K3-h07-s0-c00012-d14.*`).
