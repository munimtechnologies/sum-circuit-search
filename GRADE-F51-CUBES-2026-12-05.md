# Grade: job f51-cubes-v1, F(5,1) at 11 gates split into 300 cubes (2026-12-05)

MV2 of Munim, Inc. (mv2@munimtech.com). Graded by AI agents working in MV2's name; no
human expert has checked it. Text CC BY 4.0. Plan:
[PLAN-F51-CUBES-2026-12-03.md](PLAN-F51-CUBES-2026-12-03.md) (frozen 2026-12-03, before
the run). Raw output copied unchanged to `results/f51-cubes-v1/` (results-f51cubes.json,
stdout.txt, summary.json).

## The run, and one deviation from the plan

- Sealed job on the Dell, 2026-12-05 02:27:24Z to 07:37:19Z (18,594 s in total; the
  solving step 16,642 s, 277.3 minutes by the job's own clock). All 8 unit tests passed
  and every step exited 0. Peak memory 0.22 GB.
- **Deviation.** job.json asked for 6 CPUs on the Blade. The queue ran it on the Dell
  with a **2-CPU limit** (summary.json: `"cpu": 2.0`), while the job still started 6
  workers. The 300 s per-cube limit is wall-clock time, so each F(5,1) cube got about a
  third of a CPU: **roughly 100 CPU-seconds per cube, not 300.** The plan assumed one
  CPU per worker. Some timeouts were also enforced late (wall times of 334.8-334.9 s
  for cubes 156-161, 761.6-762.0 s for cubes 48-53 and 1,030.6-1,031.1 s for cubes
  144-149), which fits an overloaded machine. None of this can turn a timeout into an
  answer, so the verdict below stands, but the run says less about solver reach than
  planned.

## Results (results-f51cubes.json)

| family | cubes | outcome |
|---|---|---|
| sum3@4 (known UNSAT) | 120 | 120 UNSAT (median 2.8 s, max 3.4 s) |
| sum3@5 (known SAT) | 120 | verified circuits in cubes 3 and 8; 8 UNSAT, 110 not needed |
| sum4@9 (known SAT) | 200 | verified circuits in cubes 3 and 4; 4 UNSAT, 194 not needed |
| f41@9 (known SAT) | 200 | verified circuits in cubes 3 and 4; 4 UNSAT, 194 not needed |
| sum4@8 (known UNSAT) | 200 | 200 UNSAT (median 7.0 s, max 16.4 s, 1,486.4 s in total) |
| **f51@11 (main)** | 300 | **300 timeouts**, no UNSAT, no circuit |

Verdict: **PARTIAL**.

## Predictions

| id | prediction | p | outcome | (p - o)^2 |
|---|---|---|---|---|
| K0 | the unit tests pass | 0.97 | held | 0.0009 |
| K1 | sum3@4 all UNSAT; sum3@5, sum4@9, f41@9 each give a verified circuit | 0.95 | held | 0.0025 |
| K2 | sum4@8 all 200 UNSAT within 300 s each | 0.85 | held | 0.0225 |
| M1 | f51@11: a verified 11-gate circuit (F51_EQ_11) | 0.25 | failed | 0.0625 |
| M2 | f51@11: all 300 cubes UNSAT (F51_GE_12_SO_SUM6_GE_14) | 0.15 | failed | 0.0225 |
| M3 | verdict PARTIAL | 0.60 | held | 0.1600 |
| M4 | at least 150 of the 300 main cubes UNSAT | 0.50 | failed | 0.2500 |

Brier score over the 7 predictions: 0.5209 / 7 = **0.074** (0.25 = coin flipping). The
controls behaved exactly as the cube argument requires: no known-UNSAT cube came back
SAT, and every known-SAT family produced a circuit that the job re-checked on every row.

## What it means

No claim about F(5,1) or SUM_6. One plain cube (first two gates fixed) of the 11-gate
F(5,1) instance does not fall to about 100 CPU-seconds of CaDiCaL; the 8-gate SUM_4
cubes, by contrast, all fell within 16.4 s of wall time under the same load. M4 (half the
cubes UNSAT) was too optimistic; lesson 30 (calibrate solver-speed guesses down) applies
again.

## Next

- The symmetry-reduced job f51-symcubes-v1 (103 cubes, 1,800 s per cube, 3 workers on
  the Inspiron, started 2026-12-04 08:28:55Z with a 24-hour budget) is the real
  measurement of how far one cube is from solved. It is graded by its own plan
  (PLAN-F51-SYMCUBES-2026-12-04.md) when its results are fetched.
- Version 2 of this job is not filed. The plan's PARTIAL branch (split each cube on the
  third gate, 105 sub-cubes each, sharded over machines) waits for the symcubes timings,
  so that the shard size is set from measured cube times. Any version 2 pins the CPU
  count to the worker count.
- Since 2026-12-05 the same question decides more than six-bit counting: 11 open blocks
  of search 2 close exactly when SUM_6 needs 14 gates (THEORY-ENC2-OPEN46.md).
