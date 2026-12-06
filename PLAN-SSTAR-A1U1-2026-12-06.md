# Plan: certify the last s* layer answer, A1 -> U1 at <= 8 gates (job sstar-a1u1-v1)

Part of [sum-circuit-search](README.md), by MV2 of Munim, Inc. (mv2@munimtech.com).
Made with AI agents working in MV2's name; no human has checked this yet.
Licence: Apache-2.0 (code), CC BY 4.0 (text). Frozen 2026-12-06 (~06:30 UTC), before the job
has run anywhere.

## Why

[GRADE-SSTARCERT-2026-12-06.md](GRADE-SSTARCERT-2026-12-06.md): 80 of the 81 inequalities behind
"layered s* circuits with two carry wires need 3.5n - 7 gates" are certified by cake_lpr. The
missing one, "no layer A1 -> U1 with at most 8 gates", is the one the bound needs: with only a
bound of 8 on A1 -> U1, the cycle A1 -> U1 -> J1 -> A1 allows 20/3 gates per layer.

## The job (`job_a1u1.py`, `test_a1u1.py`)

- Uses `job_sstarcert.py` (in this repository) and the four files `fetch_pinned.py` downloads at
  commit 1220676b1a404740f9914ccbbc4412e349eb351b. The main CNF is built exactly as in
  sstar-cert-v1 (`build_cnf(A1 -> U1, s = 8, "stagecore")`), so its SHA-256 must equal that job's
  record for A1_U1_8_stagecore.
- Tools as in sstar-cert-v1: CaDiCaL rel-2.1.3 with binary LRAT, cake_lpr 033aad5; only
  "s VERIFIED UNSAT" counts. One checker at a time.
- **Controls, in order:** (1) the tool controls of job_cert.py (a pigeonhole proof verifies, an
  empty proof is rejected); (2) A1 -> U1 at s = 9 must be SAT and the decoded layer correct on every
  row (search 4's minimum is 9); (3) cube-and-conquer on U0 -> A1 at s = 4 (certified whole in
  sstar-cert-v1): the 3 most frequent variables give 8 cubes, all must be verified UNSAT and cover
  every assignment. If a control fails, the main step does not run.
- **Main (A1 -> U1, s = 8), 4 workers:** the whole instance with an 8-hour limit, and in parallel
  16 cubes on the 4 most frequent variables (1-hour limit each). A cube that times out (or whose
  proof passes 3 GB, or whose check times out) is split once more on the next 2 most frequent
  variables (4 children, 1 hour each). The instance counts as **certified** if the whole instance
  is verified, or if every leaf cube is verified and `covers()` confirms by brute force that the
  leaves partition all assignments of their variables. Budget 960 minutes; the job stops as soon
  as one route certifies.
- Where it runs: the Inspiron (systemd user unit `mv2-sstar-a1u1-v1`, CPUWeight=1), because the
  sealed queue is full. Results: `out/results-a1u1.json`.

## Predictions (frozen before the run)

- **V0 (85%).** All three controls pass (`controls_ok` true). If V0 fails, nothing below is graded.
- **M1 (97%).** No main call is SAT.
- **M2 (65%).** Verdict `CERTIFIED`.
- **M3 (40%).** The whole instance is verified within its 8-hour limit.
- **M4 (45%).** All 16 first-level cubes are verified without any further split.
- **R1 (95%).** The main CNF's SHA-256 equals sstar-cert-v1's record for A1_U1_8_stagecore.

## After the run

- `CERTIFIED`: all 81 inequalities are certified, so mu* >= 7 and the layered bound 3.5n - 7 are
  certified (still only for layered circuits with two carry wires, and resting on the reduction in
  THEORY-SSTAR.md, which no human expert has checked).
- `NOT_CERTIFIED`: the bound stays conditional on this one answer; the next step is sized from
  the measured cube times. A SAT answer would contradict search 4 and would be re-checked before
  anything is said.
- The sealed copy of sstar-cert-v1 on the Blade (started 2026-12-06 05:21 UTC) may certify the same
  instance first; either certificate suffices, both are reported.
- Graded in a new file, GRADE-SSTAR-A1U1-<date>.md. This file is not changed after the run.
