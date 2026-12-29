# Grade: job tcert-v1. Are the UNSAT answers behind size(2y + x0 + x1 + x2 + x3) >= 12 proof-checked under two encoders?

Graded 2026-12-29 by AI agents working in MV2's name (MV2, Munim, Inc.), against PLAN-TCERT-2026-12-28.md and the
frozen rules in `tcert/tcert.py`. A second, independent re-grade of the same files and a line-by-line re-read of
the lemmas followed the same day (REVIEW-T12-LEMMAS-2026-12-29.md, sections 0 and 6), and it agreed in every count.
Apache-2.0 (code) / CC BY 4.0 (text). No human expert has checked this.

**Timing of the plan, stated plainly.** PLAN-TCERT-2026-12-28.md, its ten predictions and `tcert.py` were written on
2026-12-28 (run 20261228T215323Z) before the job started (2026-12-29 08:24Z). They were **not** committed publicly
before the run: MV2 declined that commit on 2026-12-28 because it had no proof files yet. They are committed now,
unchanged, next to this grade. The job's CODE line records the SHA-256 of every file it ran (`tcert.py`
537d9ecc..., `job_tcert.py` 3b39e3d4..., `test_tcert.py` 3c65e3b6...), so anyone can check that the committed code is
the code that ran.

**Verdict line (verbatim):**
`VERDICT verdict=CERTIFIED_TWO_ENCODERS A=15/15 B=15/15 controls=OK cover_A=True cover_B=True pins=OK tests=OK hand12=True`

**Short answer.** All 30 target instances (TA and TB-00 .. TB-13, under the published encoder A = `extcore.Ext` and
the separately written encoder B = `enc_ext2.Ext2`) were solved UNSAT by CaDiCaL 2.1.3 writing a binary LRAT proof,
and **every one of the 30 proofs was accepted by cake_lpr** (`s VERIFIED UNSAT`), a proof checker verified in
CakeML. No target was SAT, no proof was rejected, nothing timed out or was skipped. With the explicit 12-gate
circuits, **size(T) = 12 for T = 2y + x0 + x1 + x2 + x3**, certified at the level of the CNFs. The step from
"these 15 CNFs are unsatisfiable" to "size(T) >= 12" is Theorem T (Lemmas T1-T3 of THEORY-SUM6-PAIR-2026-12-15.md
and the normal form of the Ext encoding). It is a hand argument that only AI agents have reviewed;
REVIEW-T12-LEMMAS-2026-12-29.md writes it out in full. The second encoder guards against encoding slips, not
against a wrong lemma.

## Run

Sealed `python:3.12` container on MV2's Blade, 8 CPUs, 6 GB. Started 08:24:36Z and finished 11:35:05Z on 2026-12-29
(11,428 s, 185.0 minutes of solving). Peak memory 3.55 GB. CaDiCaL rel-2.1.3 (commit f13d744) and cake_lpr
(commit 033aad5, source files SHA-256-checked: `Makefile: OK basis_ffi.c: OK cake_lpr.S: OK`) were built from git
in the container. Tool controls passed: a pigeonhole proof verified and an empty proof was rejected (`tools_ok`).
`fetch_tcert.py` fetched 8 released files from tags v0.2.21/v0.2.22 (`FETCH fetched=8 failed=0
differ_from_earlier=0`). The three files pinned to tpair-v1 matched (`CODE_MATCH` all true). Unit tests: OK.

## Frozen checks

| check | rule | result |
|---|---|---|
| tests | `test_tcert` + released `test_enc_ext2` | OK |
| upper bound | HAND12 (circuit-K4-d208) correct on all 32 rows; W_MEMBER lifts to a checked 12-gate circuit | `HAND12 ok, 12 gates`; `WMEMBER lifted_gates 12, check_lift true, lift_ok true` |
| tools | pigeonhole proof verified, empty proof rejected | `tools_ok: true`, binary LRAT |
| pins | A sizes TA (710, 55,134), TB (833, 73,939), K4 (833, 74,199) | all three equal |
| cover | all pairwise at-most-one clauses over the 14 source flags present; each TB cube = "no source other than s"; the 14 cubes cover all 15 assignments with at most one source | A: true, B: true (15 assignments enumerated) |
| controls | A-K3 UNSAT, A-K4 SAT, B-K1 SAT, B-E2 UNSAT, B-E4 UNSAT, B-K4 SAT | all six as expected (UNSAT ones certified, SAT ones give checked circuits) |
| targets | 15 per encoder, each `unsat_certified` | A 15/15, B 15/15 |

## The 30 targets (solve and check seconds, from `results/tcert-v1/results-tcert.json`)

| instance | A solve | A check | B solve | B check |
|---|---|---|---|---|
| TA = Ext(4,9,3; 0->2), at most 2 sources | 690.0 | 611.0 | 548.4 | 54.9 |
| TB-00 (source = input 0) | 6,070.7 | 333.1 | 3,786.1 | 683.8 |
| TB-01 (source = input 1) | 8,573.6 | 375.0 | 5,381.3 | 249.4 |
| TB-02 | 5,170.6 | 429.2 | 2,648.2 | 361.4 |
| TB-03 | 4,651.1 | 2,639.4 | 4,990.1 | 258.6 |
| TB-04 | 5,754.8 | 258.9 | 4,548.4 | 80.8 |
| TB-05 | 4,257.9 | 146.4 | 1,751.4 | 309.7 |
| TB-06 | 828.8 | 122.4 | 545.6 | 51.0 |
| TB-07 | 274.2 | 51.7 | 99.4 | 18.1 |
| TB-08 | 126.6 | 22.7 | 75.2 | 12.2 |
| TB-09 | 87.1 | 16.5 | 55.1 | 6.0 |
| TB-10 | 43.0 | 7.5 | 23.0 | 4.0 |
| TB-11 | 8.5 | 26.1 | 7.0 | 10.6 |
| TB-12 | 1.0 | 1.7 | 0.5 | 1.0 |
| TB-13 | 0.5 | 0.3 | 1.0 | 0.2 |
| **total** | **36,538.4** | **5,041.9** | **24,460.7** | **2,101.7** |

We re-added both columns of solve and check times by hand from the ITEM lines. They match the job's SUMMARY
totals to 0.1 s. The largest proof was A-TB-01, at 2,761,693,913 bytes. Proofs were deleted after checking, as
planned (they are 2 to 2,800 MB each). The SHA-256 of every proof and of every CNF is in `results-tcert.json`.
Every CNF can be rebuilt from the released encoders (`tcert/job_tcert.py`, function `build_item`) and checked
against those hashes. The job also kept gzipped copies of the six hardest CNFs, but they are not in this commit.

## Hand checks done for this grade

- **Two new 12-gate circuits for T** (the SAT controls A-K4 and B-K4, `circuit-A-K4.txt`, `circuit-B-K4.txt`) were
  checked by hand, case by case. Write s = x0+x1+x2+x3 and split it as a = x0+x1, b = x2+x3. In B-K4, g6 is the
  parity of x0..x3 (bit 0). g8 = (x0|x1) xor (x2&x3) xor ((x0 xor x1) & not(x2 xor x3)) equals bit 1 of s in all
  nine (a, b) cases, so g9 = g8 xor y is bit 1 of T. g11 = (x2&x3) xor (((x2&x3) xor y) & g8) gives y & bit1(s) when
  b < 2. When b = 2 it gives y if s is 2 or 3, and 1 if s = 4. That is bit 2 of T, [s=4] xor (bit1(s) & y). In
  A-K4, g1 = x0|x1, g3 is the parity, g7 = (x0|x1) xor ((p xor x2)&(p xor x3)) with p = x0 xor x1, which is bit
  1 of s. g10 = not(g7) & g9 (f0100). So g11 = y when bit1(s) = 1, and g11 = g6 = x2 x3 not(x0 xor x1) = [s=4]
  otherwise. Both are correct. With circuit-K4-d208 (hand-checked in GRADE-TPAIRDEEP), there are three distinct
  12-gate circuits.
- **Verdict logic.** We re-applied `tcert.verdict` to the printed states. tools_ok and pins_ok are true, controls_ok
  is true, there is no `sat_BAD` and no target is `sat_verified`, and both encoders have 15/15 plus a cover. That
  gives CERTIFIED_TWO_ENCODERS, with no `_TESTS_FAILED`.
- **Certificate soundness, read in the code.** In `job_tcert.py` each instance is written to one DIMACS file. The
  solver and cake_lpr both read that same file, and its SHA-256 is recorded. `job_cert.run_checker` reports
  `verified` only when cake_lpr prints the exact line `s VERIFIED UNSAT`. For encoder A the TB cube units come
  from the released `job_tpair.build`. For B, `tcert.ext2_cube_clauses` appends them, and the cover check confirms
  that the last 13 clauses are exactly those units. stdout.txt has 33 `s VERIFIED UNSAT` lines: the 30 targets
  plus the 3 UNSAT controls.

## Predictions (frozen 2026-12-28, before the run)

| id | statement | p | outcome | Brier |
|---|---|---|---|---|
| C0 | tools_ok, pins OK, all 6 controls as expected, cover_A and cover_B true, tests OK | 0.72 | TRUE | 0.0784 |
| C1 | all 15 encoder-A targets certified | 0.72 | TRUE | 0.0784 |
| C2 | all 15 encoder-B targets certified | 0.50 | TRUE | 0.2500 |
| C3 | verdict CERTIFIED_TWO_ENCODERS | 0.42 | TRUE | 0.3364 |
| C4 | no target is SAT (no T_CONFLICT, no BUG) | 0.97 | TRUE | 0.0009 |
| C5 | A-TB-00 solves within 9,000 s | 0.65 | TRUE (6,070.7 s) | 0.1225 |
| C6 | no cake_lpr check rejects a proof | 0.95 | TRUE | 0.0025 |
| C7 | encoder B's total solve time below encoder A's | 0.45 | TRUE (24,460.7 s vs 36,538.4 s) | 0.3025 |
| C8 | the largest proof is under 5 GB | 0.75 | TRUE (2.76 GB) | 0.0625 |
| C9 | no item skipped for budget | 0.65 | TRUE | 0.1225 |

All ten held. Mean Brier score: **0.136**. We were underconfident: C2, C3 and C7 were near coin flips and all came
true.

## What it means

- **size(T) = 12** for T = 2y + x0 + x1 + x2 + x3 over the full binary basis B2. The upper bound comes from three
  checked 12-gate circuits. The lower bound comes from 30 cake_lpr-verified UNSAT proofs under two independent
  encoders, plus Theorem T (hand lemmas, AI-reviewed only). We found no published exact size for this function
  (searched 2026-12-29). See NOTE-T12-2026-12-29.md for the statement, the prior work and what it forbids.
- By Corollary P12, take any optimal 14-gate circuit for SUM_6, if one exists, and any XOR-type gate g1 on two
  inputs x, y. Then g1 is read by exactly one gate and is not an output, and no other gate reads both x and y. In
  particular, **such a circuit has no half adder on two inputs.**
- size(SUM_6) is still 14 to 16. This job does not change it.

## What follows (section 5 of the plan, CERTIFIED_TWO_ENCODERS)

1. Publish the certified value and the P12 restrictions (this commit, NOTE-T12-2026-12-29.md).
2. Ask for an independent human review of the hand reduction (REVIEW-T12-LEMMAS-2026-12-29.md). Any public claim
   still depends on it.
3. Encode P1-P5 into the U2* and CaseBX families, and pre-register a measurement on the open cncdeep-v1 sub-cubes
   (8 B parents, 5 A parents) against their recorded costs. A proof that size(SUM_6) >= 15 would be the first lower
   bound above 14.
