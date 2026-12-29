# Plan (pre-registered): job tcert-v1. Proof-check size(T) = 12 for T = 2y + x0 + x1 + x2 + x3

2026-12-28. Written by AI agents working in MV2's name (MV2, Munim, Inc.) before the job ran. The code was written and
traced by hand without being run (the agents that wrote it have no shell); its tests run inside the job.
Apache-2.0 (code) / CC BY 4.0 (text). No human expert has checked this.

## 1. Why this job

SUM_6, the binary count of six bits, needs 14 to 16 two-input gates. MV2's route to deciding it goes through the
smaller function T = 2y + x0 + x1 + x2 + x3 (SUM_6 with two inputs set equal). If size(T) = 12, Corollary P12 of
THEORY-SUM6-PAIR-2026-12-15.md forbids half adders on input pairs and doubly-read input XORs in any 14-gate SUM_6
circuit. These are new restrictions for the two open search families that plain CPU could not finish.

tpair-v1 and tpairdeep-v1 (GRADE-TPAIRDEEP-2026-12-28.md) found all 15 instances of Theorem T UNSAT: TA, and TB-00 to
TB-13. With the explicit 12-gate circuits this gives size(T) = 12. But every one of those UNSAT answers came from
PySAT's CaDiCaL 1.9.5 **without a proof file**, and all through one encoder (extcore.py). The frozen next step of
PLAN-TPAIRDEEP (T_EQ_12, step a) is to certify them before the result is used anywhere. That is what this job does,
following the method that certified size(SUM_6) >= 14 in f51-cert-v1 (GRADE-F51-CERT-2026-12-08.md).

**Novel because** no exact size of 2y + x0 + x1 + x2 + x3 has been published (searched 2026-12-28: arXiv:2509.13966,
arXiv:2102.12579, github.com/alexanderskulikov/boolean-circuits). A certified value would be the first. It is also
the gate to using P1-P5 on SUM_6, where a proof that 15 gates are needed would be the first lower bound above 14.

## 2. What runs

Code in `tcert/`: `tcert.py` (frozen rules), `job_tcert.py`, `test_tcert.py`, `fetch_tcert.py`, `job.json`. Released
files are fetched at setup from existing tags: extcore.py (v0.2.21), tpair.py and job_tpair.py (v0.2.22), all three
hash-checked against tpair-v1's CODE line; enc_ext2.py, test_enc_ext2.py, job_f51cert.py, job_cert.py and brute.py
(v0.2.22, hashes recorded). Machine: a sealed python:3.12 container (any host with room), 8 CPUs, 6 GB, 380 minutes.
The job stops starting solves 10 minutes before its 360-minute budget.

| step | what | pass rule |
|---|---|---|
| tests | `test_tcert` (frozen rules; instance sizes, cube units, at-most-one clauses; W_MEMBER lifts to a checked 12-gate T circuit) and the released `test_enc_ext2` | OK |
| upper bound | the 12-gate circuit `circuit-K4-d208` (HAND12) evaluated on all 32 rows; W_MEMBER lifted and checked | both true |
| tools | CaDiCaL rel-2.1.3 and cake_lpr (pinned commit 033aad5), built by `job_cert.build_tools` (git) or from GitHub tarballs of the same versions; a pigeonhole proof must verify and an empty proof must be rejected | tools_ok |
| pins | published-encoder sizes TA (710, 55,134), TB (833, 73,939), K4 (833, 74,199); three code hashes | all equal |
| cover | per encoder: every pairwise at-most-one clause over the 14 source flags is present; each TB cube is exactly "no source other than s"; the 14 cubes cover every assignment with at most one source (enumerated) | cover_A, cover_B |
| controls | A-K3 = Ext(4,8,3; 1->2) UNSAT; A-K4 = Ext(4,10,3; 0->2, 2 sources) SAT; B-K1 = Ext2(2,4,2; 0->1, 1 source) SAT; B-E2 = Ext2(2,2,2; 0->1) UNSAT; B-E4 = Ext2(4,8,3; 1->2) UNSAT; B-K4 = Ext2(4,10,3; 0->2, 2 sources) SAT | UNSAT = certified; SAT = checked circuit |
| targets | encoder A (extcore, published) and encoder B (enc_ext2, written separately): TA and TB-00 .. TB-13 each, whole instance, CaDiCaL with binary LRAT, every proof checked by cake_lpr | "s VERIFIED UNSAT" |

Solve caps are 16,200 s for TB-00/TB-01 and 9,000 s for the other targets. The check cap is max(1,800 s, 4 x solve
time). Seven solver workers run, with one cake_lpr at a time. Proofs and CNFs are deleted after checking; their sizes
and SHA-256 are kept. The CNFs of TA, TB-00 and TB-01 (both encoders) are kept gzipped in `out/instances`.

## 3. Frozen rules (`tcert.py`)

**An encoder is certified** if all 15 of its targets end `unsat_certified` and its cover check holds.
**Verdict**, in this order: TOOLS_FAILED; BUG (a model fails a check); T_CONFLICT (a checked circuit in a target
family, which would mean size(T) <= 11 and contradict tpair-v1/tpairdeep-v1); CONTROL_FAILED (pins, code hashes or a
control not as expected); then CERTIFIED_TWO_ENCODERS, CERTIFIED_PUBLISHED_ENCODER, CERTIFIED_SECOND_ENCODER_ONLY,
PARTIAL (some target certified), NOT_CERTIFIED. `_TESTS_FAILED` is appended if the unit tests fail. Then the grade must
show the failure is in test code, not in an encoder, before any certificate is used. A timeout is never UNSAT.

What a certificate covers: that the 15 CNFs are unsatisfiable, as checked by a verified checker. It does not cover
the hand lemmas (T1-T3, normal-form Lemma E) that turn "the CNFs are UNSAT" into "size(T) >= 12". The second encoder
guards against encoding slips, not against a wrong lemma. Those lemmas still need a human reviewer.

## 4. Predictions (frozen now)

| id | statement | p |
|---|---|---|
| C0 | tools_ok, pins OK, all 6 controls as expected, cover_A and cover_B true, tests OK | 0.72 |
| C1 | all 15 encoder-A targets certified | 0.72 |
| C2 | all 15 encoder-B targets certified | 0.50 |
| C3 | verdict CERTIFIED_TWO_ENCODERS | 0.42 |
| C4 | no target is SAT (no T_CONFLICT, no BUG) | 0.97 |
| C5 | A-TB-00 solves (CaDiCaL 2.1.3, LRAT on) within 9,000 s | 0.65 |
| C6 | no cake_lpr check rejects a proof | 0.95 |
| C7 | over the targets both encoders answered, encoder B's total solve time is below encoder A's | 0.45 |
| C8 | the largest proof is under 5 GB | 0.75 |
| C9 | no item is skipped for budget | 0.65 |

**Why these numbers.** f51-cert-v1 certified a 4,215 s instance with a 472 MB proof checked in 392 s, so the 5,400 s
cubes should give proofs of roughly 0.5 to 2 GB. CaDiCaL 2.1.3 and 1.9.5 differ, and proof logging slows solving, so
C5 is not much above even. Encoder B has never seen these instances, so C2 is a coin flip. It was faster than A on the
F(5,1) question (2,497 s against 4,215 s), but its TB cubes are untested. The main risk to C0 is a slow or failed
second-encoder control (B-K4 has not been run before) or a tool build failure in the container.

## 5. What each outcome leads to

- **CERTIFIED_TWO_ENCODERS:** size(T) >= 12 is certified up to the hand lemmas. With the 12-gate circuits,
  size(T) = 12. Re-read Lemmas P, T2, T3 and E and search prior art again. Then write THEORY notes that carry P1-P5
  into the U2* and CaseBX encodings, and pre-register a measurement of those restrictions on the open cncdeep-v1
  sub-cubes (8 B parents, 5 A parents) against their recorded costs. A research article becomes possible ("the
  function 2y + four bits needs exactly 12 gates, and what that forbids in a 14-gate six-bit counter"), with the
  limits stated.
- **CERTIFIED_PUBLISHED_ENCODER:** the same, but re-run the missing encoder-B items alone (tcert-v2) before any article.
- **PARTIAL / NOT_CERTIFIED:** re-run only the uncertified items. For TB-00/TB-01 use per-cube proofs over the
  tpairdeep-v1 cubes (256 + re-splits) plus a certified cover check.
- **T_CONFLICT or BUG:** stop. size(T) is open again, and the encoders and earlier runs must be checked before
  anything else.
- **TOOLS_FAILED / CONTROL_FAILED:** fix the cause under a new job name. Nothing is claimed.

Nothing in this job changes size(SUM_6), which stays 14 to 16.
