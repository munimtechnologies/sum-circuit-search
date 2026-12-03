# Grade of job circuit-cert-v1 (2026-12-03)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human has
checked this grade. Text CC BY 4.0. Graded verbatim by GRADING-PLAN-CERT-2026-12-03.md (fixed before
the result). Predictions X1-X7 were frozen on 2026-12-02 in CERT-PLAN.md.

Run: shared compute queue, host "tango", 1 CPU, 2 GB, 2026-12-03 12:12:32 to 15:01:22 UTC (job time
156.1 min). Result files: `results/circuit-cert-v1/results-cert.json` (unchanged), `summary.json`, and the
exported F(5,1)-at-11 CNF `f51_11_stagecore.cnf` (362,708 bytes, SHA-256 e7255e7bbe76b2df536de3ae97659bdc506c6d67675a9df947384c1e52999e79).

## V0 and T0

- V0: status ok, every step exit 0. `test_cert`: "Ran 15 tests ... OK", with no skips.
- T0: verdict is not TOOLS_FAILED. `cake_head` = 033aad53d1733bd4b8ca41cf6f1b5fb5d84f8de2, `cadical_version` =
  2.1.3, and `cake_sha256_check` reports `cake_lpr.S: OK`.
- Resource rule (G2): no record has a check rejected for "exhausted". The only rejection is the control
  that feeds cake_lpr an empty proof, which must be rejected ("c empty clause not derived at end of
  proof").
- Gap G1 did not bite. Every long record was saved, and the job finished inside its 400 minutes.

## Records (CaDiCaL 2.1.3, binary LRAT, checked by cake_lpr; proof cap 3 GiB)

| question | encoder | answer | solve s | proof bytes | check s |
|---|---|---|---|---|---|
| SUM_2 at most 1, SUM_3 at most 4, F(3,2) at most 4 | both | unsat_certified | <= 0.5 | <= 66,007 | 0.0 |
| SUM_2 at 2, SUM_3 at 5, F(3,2) at 5 | both | sat_verified | <= 0.5 | | |
| SUM_4 at most 8 | stagecore | **unsat_certified** | 158.1 | 415,240,560 | 24.1 |
| SUM_4 at most 8 | enc2 | proof_too_big | 624.3 | 3,224,174,592 | |
| F(4,1) at most 8 | stagecore | **unsat_certified** | 115.1 | 288,527,920 | 17.6 |
| F(4,1) at most 8 | enc2 | proof_too_big | 542.8 | 3,221,753,856 | |
| F(4,2) at most 8 | stagecore | **unsat_certified** | 78.5 | 225,138,676 | 13.4 |
| F(4,2) at most 8 | enc2 | **unsat_certified** | 409.2 | 2,238,183,796 | 197.7 |
| SUM_4 at 9, F(4,1) at 9 | both | sat_verified | <= 2.0 | | |
| SUM_5 at 11 (expected SAT) | stagecore | timeout | 1,200.1 | | |
| SUM_5 at 11 (expected SAT) | enc2 | proof_too_big | 460.7 | 3,224,883,200 | |
| SUM_5 at most 10 | stagecore | proof_too_big | 2,448.2 | 3,221,467,136 | |
| F(5,1) at most 10 | stagecore | proof_too_big | 2,988.7 | 3,221,602,304 | |

The brute-force cross-check (`brute.py`, no SAT) agrees on all 6 tiny cases, and every one is `complete`.
The PHP(3,2) control proof was verified. `encoder_conflicts` is empty, and `duality_agrees` and
`k1_consistent` are true.

## Predictions

| id | p | outcome | reading |
|---|---|---|---|
| X1 | 0.95 | held | `controls_ok` true; binary LRAT used |
| X2 | 0.97 | held | `brute_agrees` true; 6 of 6 brute records complete |
| X3 | 0.75 | failed | `known_small_values_certified` false: 17 of 18 known records at their expected status; SUM_4 at most 8 with enc2 passed the proof cap |
| X4 | 0.60 | failed | `size_f41` UNDECIDED (enc2 passed the proof cap), `size_f42` AT_LEAST_9_CERTIFIED |
| X5 | 0.98 | held | no encoder conflict; duality agrees |
| X6 | 0.30 | failed | SUM_5 at most 10: proof_too_big at 2,448 s |
| X7 | 0.25 | failed | F(5,1) at most 10: proof_too_big at 2,989 s |

Brier score: (0.0025 + 0.0009 + 0.5625 + 0.36 + 0.0004 + 0.09 + 0.0625) / 7 = **0.154** (constant 0.5:
0.25). Consistency checks: K1 true, C1 does not apply, and C2 agrees (F(4,1), F(4,2) at 8 unsat here, in
f51-direct-v1 and in sum6-lb-v1).

## What this allows us to say

The plan's full claim ("size(F(4,1)) = size(F(4,2)) = 9, every step certified by two encoders") needs X4,
which failed. What the run does establish, worded as the plan requires:
- **size(F(4,2)) = 9.** The lower bound is LRAT-certified by cake_lpr from **two** independent encoders.
  The upper bound is a 9-gate circuit verified on all 16 rows (sum6-lb-v1). F(4,2) = 2 + (number of ones
  among 4 bits), on 3 bits.
- **size(F(4,1)) >= 9 and size(SUM_4) >= 9**, LRAT-certified with **one encoder** (stagecore).
- By Lemma 0' (a hand proof, not machine-checked), size(F(5,1)) >= 11. This re-derives the known lower
  bound size(SUM_6) >= 13 with every computer step certified. It adds no new bound.
- A web search on 2026-12-03 found no published exact size for F(4,1) or F(4,2). These small values go in
  the release notes, not in an article.

## Measurements for the F(5,1)-at-11 certificate (plan section 4)

| record | proof rate (MB per solve-second) | check / solve |
|---|---|---|
| SUM_4 at 8, stagecore | 2.63 | 0.152 |
| F(4,1) at 8, stagecore | 2.51 | 0.153 |
| F(4,2) at 8, stagecore | 2.87 | 0.171 |
| F(4,2) at 8, enc2 | 5.47 | 0.483 |

Neither F(5,1) at 10 nor SUM_5 at 10 finished, so the plan's rate is not measured for them. Up to the cap
they averaged 1.08 and 1.32 MB/s. F(5,1) at 11 has run for more than 8,400 s without an answer
(f51-direct-v1). The projected proof is therefore above 1.08 MB/s x 8,400 s = 9.1 GB, more than the
plan's 5 GB. By the plan's rule, the certificate must be **cube-and-conquer** (one proof per cube, each
checked by cake_lpr, coverage checked separately). The cube split is pre-registered in
PLAN-F51-CUBES-2026-12-03.md. That first cube job decides the cubes without proofs, and certificates
follow per cube.
