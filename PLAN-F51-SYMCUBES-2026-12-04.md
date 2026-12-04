# Job f51-symcubes-v1: F(5,1) at 11 gates in 103 symmetry-reduced cubes (pre-registered 2026-12-04, before it runs)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human has
checked this plan or the code. Text CC BY 4.0; code Apache-2.0.

## Why a second cube job

The question is the one in PLAN-F51-CUBES-2026-12-03.md: does F(5,1) (1 plus the number of ones among
5 bits, on 3 output bits) have an 11-gate circuit? If not, counting six bits needs at least 14 gates
(Lemma 0', THEORY-SUM6-ADDENDUM.md; known today: 13 to 16).

f51-cubes-v1 (300 cubes, 6 CPUs, 300 s per cube) has been in the shared queue since 2026-12-03 21:19 UTC.
At 02:24 UTC on 12-04 it was waiting for memory on the Blade. Meanwhile the Inspiron had about 12 GB of
free memory. This job uses the Inspiron, with fewer and longer cubes. It does not replace v1. Both
results will be graded, and they will be checked against each other (X1 below).

## What changes from v1 (job_f51symcubes.py, test_f51symcubes.py)

- Same encoder (stagecore.py at commit 313ccf4, `all_used=True`, exactly s gates, all used), the same
  first-gate normal form, and the same helpers, imported unchanged from job_f51cubes.py.
- **Symmetry reduction on the second gate.** Once gate n is (0, 1, f0), relabelling inputs 2..n-1
  among themselves keeps gate n unchanged. So does swapping inputs 0 and 1 when f0 is AND, XOR or OR.
  F(k, c) is symmetric in its inputs, so two v1 cubes whose second gates are related by such a relabelling
  are equisatisfiable: the relabelling maps circuits of one onto circuits of the other. We keep the cube
  whose second gate (j, k, f), with j < k, is the smallest under these relabellings. That gives
  **103 cubes** for 5 inputs (34 for the one asymmetric f0, 23 for each of the three symmetric ones),
  103 for 4 inputs and 87 for 3. Each v1 cube maps to exactly one of them (`rep_of`).
- Longer limits for a slower machine: controls 600 s per cube, main 1,800 s per cube. Three workers
  (`systemd-run --user -p CPUWeight=1`, so interactive work comes first). Total budget 1,440 minutes.
- Ready but not used in this run: `--split3` (split a cube on the third gate, 105 sub-cubes) and
  `--shard a/K` (run positions a mod K only). A shard whose main cubes are all UNSAT reports
  `SHARD_ALL_UNSAT`, never the full verdict.
- Tests (run before the job starts): hand-counted cube numbers 87/103/103. Every v1 cube has a
  representative. Group sizes. All 24 relabellings of the 9-gate F(4,1) circuit, and every relabelling of
  180 random circuits on 3-5 inputs, land in a reduced cube. Unit literals hold for a circuit's own cube
  and sub-cube and fail for every other one. Shards partition the work. The small end-to-end run: all
  SUM_3 cubes at 4 gates are UNSAT, some cube at 5 is SAT and verified, a SAT cube's split has a SAT
  sub-cube, and cube 0's split at 4 gates is all UNSAT. The verdict logic is checked too.

## Where it runs

On the Inspiron (Ubuntu, i5-2430M, 4 threads), started through an MT Code thread, from the files
committed in this repository (hashes compared with the source copies before start). Results:
`out/results-f51symcubes.json`, copied back into `results/f51-symcubes-v1-inspiron/` when it is graded.
The Inspiron is slower per thread than the Blade, so its times are not comparable with v1's times.

## Predictions (frozen now)

| id | prediction | p |
|---|---|---|
| S0 | the unit tests pass on the Inspiron | 0.85 |
| S1 | `sum3@4` all 87 cubes UNSAT, and `sum3@5`, `sum4@9`, `f41@9` each give a verified circuit | 0.85 |
| S2 | `sum4@8`: all 103 cubes UNSAT within 600 s each | 0.55 |
| N1 | `f51@11`: a verified 11-gate circuit is found (verdict `F51_EQ_11`) | 0.20 |
| N2 | `f51@11`: all 103 cubes UNSAT (verdict `F51_GE_12_SO_SUM6_GE_14`) | 0.10 |
| N3 | verdict `PARTIAL` | 0.60 |
| N4 | at least 52 of the 103 main cubes are UNSAT | 0.40 |
| X1 | if v1 also finishes: no v1 cube is SAT while its representative here is UNSAT, or the other way round | 0.97 |

These are lower than v1's numbers on purpose. On 2026-12-03 three of our solver-speed predictions failed
(lesson 30). N1-N3 are exclusive. `BUG_OR_ERROR`, `CONTROL_CONFLICT` or `CONTROL_UNDECIDED` makes N1-N3
all fail; the cause is reported first. A failed X1 means the symmetry argument or the code is wrong.
Then neither job's main answer counts until it is found. A timeout is never UNSAT. Brier score over the
testable predictions, compared with 0.25.

## What each outcome allows us to say

The same as PLAN-F51-CUBES-2026-12-03.md. `F51_GE_12_SO_SUM6_GE_14` is an uncertified solver answer.
Before it is called a proof we need (i) LRAT proofs per cube checked by cake_lpr, (ii) agreement of the
second encoder enc2.py, (iii) a human check of the cube and symmetry argument and of Lemma 0', and
(iv) a fresh prior-art search. Nothing goes on the website before (i) and (iv). For `F51_EQ_11` the
circuit is published after a third hand-written check on all 32 rows. For `PARTIAL` there is no claim.
The unsolved cubes are split with `--split3`, sharded across machines using the measured times.

Grade: GRADE-F51-SYMCUBES-<date>.md, quoting the result file, in a new release.
