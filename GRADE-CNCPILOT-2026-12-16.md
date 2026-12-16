# Grade: job cncpilot-v1, can cube and conquer close the open 14-gate SUM_6 cubes?

2026-12-16. Graded by AI agents working in MV2's name (MV2, Munim, Inc.) against the frozen plan
PLAN-CNCPILOT-2026-12-15.md, which was written and committed before the job ran (tag v0.2.21). Apache-2.0 (code) /
CC BY 4.0 (text). No human expert has checked this.

**Verdict line (verbatim):** `VERDICT A=HARD B=DEEPER control=CONTROL_OK cuber_A=march_cu@10 cuber_B=march_cu@10`

**Short answer.** Every check passed and no circuit was found. Splitting one open cube of each family 10 levels deep
with march_cu did not make it easy. In the U2* cube (A), 25 of 40 sampled sub-cubes still timed out at 300 s. In the
Case B cube (B), 17 of 40 timed out. size(SUM_6) is still somewhere from 14 to 16. As the plan said in advance, B now
goes 4 levels deeper (job cncdeep-v1, PLAN-CNCDEEP-2026-12-16.md) and A goes back to theory.

## Run

Sealed `python:3.12` container on MV2's Blade (AMD Ryzen 9 5900HX), 4 CPUs, 2 GB, 4 workers. Started
2026-12-15 23:36Z, finished 2026-12-16 01:03Z (5,246 s in total, 5,045 s in the main step). Peak memory 0.52 GB.
CaDiCaL 1.9.5 through PySAT 1.9.dev27. march_cu was built from github.com/marijnheule/CnC at commit
705b60c6491ef2b61988b3ce6ac674be1b90571d. Encoders and checkers came from tag v0.2.20, and every SHA-256 is in the
`CODE` line of `results/cncpilot-v1/stdout.txt`. Unit tests: 14 run, OK.

## Controls (all as expected: CONTROL_OK)

| control | instance | sub-cubes (march_cu depth 5) | result | expected |
|---|---|---|---|---|
| V3 | U2Star2(3,6,3) | 29 | 29 UNSAT | all UNSAT |
| V4 | U2Star2(4,9,3) | 32 | 2 SAT (c29, c31), both checked; 30 UNSAT | at least one checked SAT |
| K2-h03-s0 | Case B (3,6,3), h=3 slot 0 | 24 | 24 UNSAT | all UNSAT |
| K3-h07-s0 | CaseBX(4,10,3), h=7 slot 0 | 32 | 6 SAT, all checked; 16 UNSAT; 10 timeouts at 120 s | at least one checked SAT |

Each SAT model was lifted and checked on every input row by both of its family's independent checkers. The circuits
are in `results/cncpilot-v1/circuit-V4-c00029.*` and `circuit-K3-h07-s0-c00012.*`.

## Targets

| | A = U2* cube f00-m000 of U2Star2(5,12,3) | B = CaseBX(5,12,3) cube h=0 slot 0 |
|---|---|---|
| instance | 1,813 vars, 263,426 clauses | 1,755 vars, 260,523 clauses |
| march_cu depth 10 | 440 sub-cubes in 15.0 s | 874 sub-cubes in 59.6 s |
| sampled (seed 20261215) | 40 | 40 |
| answered within 300 s | 15 (all UNSAT) = 37.5%, 95% CI 24.2-53.0% | 23 (all UNSAT) = 57.5%, 95% CI 42.2-71.5% |
| timeouts | 25 | 17 |
| median / max solved time | 1.7 s / 236.2 s | 10.3 s / 230.0 s |
| projected CPU for the whole cube | >= 87,749.5 s (lower bound) | >= 139,272.8 s (lower bound) |
| verdict (frozen rule) | HARD (fewer than half answered) | DEEPER (at least half answered) |

The projection counts every timeout as exactly 300 s, so it is a floor. The true cost is higher, by an unknown factor.
As a floor for the whole family, assuming the other cubes are no easier: at least 13 x 87,750 s (about 13 CPU-days)
for U2* and at least 24 x 139,273 s (about 39 CPU-days) for Case B. Nothing so far bounds how much higher it could be.

**Where the hard part is.** The difficulty is very uneven across march_cu's first decisions:

- In B, sampled sub-cubes with literal -757 were answered 16 of 20 times, but those with +757 only 7 of 20.
- In A (every sampled sub-cube has -1601), sub-cubes with +1604 were answered 11 of 17 times, but those with -1604
  only 4 of 23.

These counts come from the per-sub-cube lines of `stdout.txt`. They suggest the remaining work sits in one branch of
each cube. They are counts from a sample, not a proof of anything.

**A timing irregularity.** Four B timeouts (c00152, c00264, c00274, c00289) were stopped only after 750-885 s of wall
time instead of about 300 s. The job's scheduling loop, or the whole container, seems to have been paused for several
minutes; the Blade was at full load. Under the frozen rules a timeout counts as 300 s either way, so the verdict does
not change. But timings on a shared, busy machine are noisy, and all times here are wall-clock.

## Predictions (frozen 2026-12-15)

| id | statement | p | outcome | Brier |
|---|---|---|---|---|
| R0 | march_cu builds and splits both targets | 0.65 | TRUE (the plain `make` was reported as failed; the permissive rebuild worked; cuber march_cu for A and B) | 0.1225 |
| R1 | tests pass on first run, CONTROL_OK, no bug | 0.80 | TRUE | 0.0400 |
| R2 | A is FEASIBLE | 0.12 | FALSE (HARD) | 0.0144 |
| R3 | B is FEASIBLE | 0.12 | FALSE (DEEPER) | 0.0144 |
| R4 | at least one of A and B is HARD | 0.55 | TRUE (A) | 0.2025 |
| R5 | a circuit is found | 0.01 | FALSE | 0.0001 |
| R6 | for A, march_cu finishes depth 10 within 1,500 s | 0.60 | TRUE (15.0 s) | 0.1600 |

All 7 went the more likely way. Mean Brier 0.079.

## What follows (from section 5 of the frozen plan)

- **B = DEEPER:** re-split the 17 sampled sub-cubes that timed out, 4 levels deeper, and measure again. This is
  pre-registered as job cncdeep-v1 in PLAN-CNCDEEP-2026-12-16.md. That job also runs a small exploratory re-split of
  6 of A's 25 timeouts; it carries no verdict.
- **A = HARD:** cube and conquer at this depth does not help on U2*. Shrinking that family needs new provable
  restrictions. The pair-substitution lemma P12 (THEORY-SUM6-PAIR-2026-12-15.md) is one such restriction; the job
  tpair-v1 that decides whether it applies is still waiting for a machine.

Nothing here claims a family is empty. The UNSAT sub-cubes are CaDiCaL answers without proof files, from a sample.

## Files

`results/cncpilot-v1/`: `stdout.txt` (every sub-cube line), `results-cncpilot.json`, `summary.json`, `tests.txt`,
`cubes-A-f00-m000.icnf`, `cubes-B-h00-s0.icnf` (the march_cu splits) and the two control circuits (`.txt` netlist and
`.json`).
