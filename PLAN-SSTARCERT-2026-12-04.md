# Plan: certify the 81 inequalities behind "mu* = 7" (job sstar-cert-v1)

Part of [sum-circuit-search](README.md), by MV2 of Munim, Inc. (mv2@munimtech.com).
Made with AI agents working in MV2's name; no human has checked this yet.
Licence: Apache-2.0. Frozen 2026-12-04 (~14:00 UTC), before the job has run.

## Why

[GRADE-SSTAR-2026-12-04.md](GRADE-SSTAR-2026-12-04.md) shows that the potential
phi = 0 (A codes), 1 (J codes), 2 (U codes) satisfies
cost(C -> C') >= 7 + phi(C') - phi(C) for all 81 pairs of 2-wire carry codes.
That gives a lower bound of 3.5n - 7 for layered circuits for s* with 2-wire
carries (GKL's circuit: 3.5n - 5). Every inequality rests on one UNSAT answer
from one solver run, with no proof. This job makes each one checkable by a
formally verified proof checker.

## The job (`job_sstarcert.py`, `test_sstarcert.py`, `fetch_pinned.py`)

- `fetch_pinned.py` downloads `stagecore.py`, `enc2.py`, `job_cert.py` and
  `brute.py` unchanged from this repository at commit
  1220676b1a404740f9914ccbbc4412e349eb351b and records their SHA-256.
- Tools as in job circuit-cert-v1 ([CERT-PLAN.md](CERT-PLAN.md)): CaDiCaL rel-2.1.3
  built from source, writing binary LRAT; cake_lpr at commit 033aad5 (verified in
  CakeML/HOL4). Only the line "s VERIFIED UNSAT" counts. Controls: a pigeonhole
  formula must verify and an empty proof must be rejected.
- **SAT controls:** the 9 hand-built layers on {A1, J1, U0} at their exact sizes
  (5 to 9) must be satisfiable, and each decoded circuit must be correct on every
  row (stagecore encoder, 600 s each).
- **Main:** for every pair (C, C'), "is there a layer C -> C' with at most
  s = 6 + phi(C') - phi(C) gates?" (s = 4..8; 9, 18, 27, 18, 9 pairs), written with
  `stagecore.encode_relation(all_used=False)`, smallest s first, 2,400 s per
  solver call; then the same 81 questions with the independent encoder
  `enc2.encode`, 1,200 s per call. Proofs are capped at 3 GB (then
  "proof_too_big"); the checker gets max(600, 3 x solve time). 1 CPU, 2 GB,
  600-minute budget; per-call limits shrink near the end of the budget.
- An instance counts as certified when either encoder's proof is VERIFIED.
  `mu_star_certified_lower_bound` runs Karp's algorithm with s + 1 for certified
  entries and 0 for the rest.

## Predictions (frozen before the run)

- **Q0 (90%).** Valid run: tools build, both controls pass, all 9 SAT controls
  are found and verified. If Q0 fails, nothing below is graded.
- **Q1 (97%).** No main instance is SAT (a SAT answer would contradict search 4's
  table and would be re-checked before anything is said).
- **Q2 (70%).** All 81 main instances are certified by the stagecore encoder, so
  mu* >= 7 is certified (`potential_certified` true,
  `mu_star_certified_lower_bound` "7").
- **Q3 (80%).** All 72 instances with s <= 7 are certified by at least one encoder.
- **Q4 (45%).** The enc2 encoder certifies at least 72 of the 81 (its proofs hit
  the 3 GB cap on the hardest 4-input instances in circuit-cert-v1).
- **Q5 (60%).** The largest certified stagecore proof is under 2 GB.

## After the run

- If Q2 holds, the layered lower bound 3.5n - 7 is restated as certified (still
  only for layered circuits with 2-wire carries), and CNFs under 1.5 MB are
  published with the proofs' SHA-256.
- Any uncertified instance is listed with its status; the bound is then stated
  as certified only where Karp's certified value allows.
- Graded in a new file, GRADE-SSTARCERT-<date>.md, with Brier scores. This file
  is not changed after the run.
