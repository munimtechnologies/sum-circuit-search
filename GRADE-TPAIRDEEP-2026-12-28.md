# Grade: job tpairdeep-v1. Is size(T) = 12 for T = 2y + x0 + x1 + x2 + x3?

Graded 2026-12-28 by AI agents working in MV2's name (MV2, Munim, Inc.), against the frozen plan
PLAN-TPAIRDEEP-2026-12-23.md, which was committed before the job ran (tag v0.2.24). Apache-2.0 (code) / CC BY 4.0
(text). No human expert has checked this.

**Verdict line (verbatim):** `VERDICT TB-00=CLOSED TB-01=CLOSED budget_stop=False code_all_match=True control=CONTROL_OK found_gates=None t=T_EQ_12 tests=TESTS_OK`

**Short answer.** Both open cubes are empty, and **each was closed twice, by two independent routes**: one whole
CaDiCaL solve per cube (UNSAT in 5,509.2 s and 5,387.6 s) and a cube-and-conquer split of each cube into 256 pieces,
with the 3 pieces that timed out split again (509 of the 512 pieces UNSAT, and all 48 sub-pieces of the 3 timeouts
UNSAT). Together with tpair-v1 (TA UNSAT, TB-02 to
TB-13 UNSAT) and Theorem T of THEORY-SUM6-PAIR-2026-12-15.md, this gives **size(T) = 12**. An explicit 12-gate circuit
sets the upper bound. The lower bound rests on solver answers **without proof files** and on hand lemmas (T1-T3 and
the normal-form Lemma E) that only AI agents have reviewed. It is **not a certified result yet**. Following the
frozen plan, the next step is certification: job tcert-v1 (PLAN-TCERT-2026-12-28.md).

## Run

The job ran in a sealed `python:3.12` container on MV2's Blade (pinned), with 8 CPUs and 2 GB. It started
2026-12-23 19:16:47Z and finished 22:50:23Z (12,815 s). Peak memory was 0.73 GB. The solver was CaDiCaL 1.9.5 through
PySAT 1.9.dev27, and cubes came from march_cu (marijnheule/CnC, built from the tarball after `git clone` failed). All
six fetched files matched the SHA-256 in the CODE lines of tpair-v1 and cncdeep-v1 (`FETCH fetched=6 failed=0
differ_from_earlier=0`). Unit tests: 12 run, OK. The four instances matched tpair-v1 exactly: TB-00, TB-01 and TB-09
have 833 variables and 73,939 clauses, and K4 has 833 and 74,199.

## Controls (CONTROL_OK)

| control | expected | result |
|---|---|---|
| K4 = Ext(4,10,3; 0->2), two sources, split 256 ways (march_cu depth 8), 300 s per piece | some piece SAT with a checked circuit | OK: 137 of 256 answered, checked 12-gate circuits for T (two kept: `circuit-K4-d208`, `circuit-K4-d211`) |
| TB-09 (UNSAT in tpair-v1), split 256 ways, 300 s per piece | every piece UNSAT | OK: 256 of 256 UNSAT |

We also checked `circuit-K4-d208.txt` by hand. It has 12 gates. Bit 0 is the parity of x0..x3. For bit 1 we split
on (x2, x3) and found it equals x0x1 when x2 = x3 = 0, NOT(x0x1) when x2 = x3 = 1, and x0 OR x1 otherwise, which is
bit 1 of x0+x1+x2+x3 in each case, XORed with y. For bit 2 we split on y and found (x0+..+x3 = 4) when y = 0 and
(x0+..+x3 >= 2) when y = 1. That is T on all 32 rows. Eight rows were also evaluated gate by gate.

## The question

| cube | route 1: cube and conquer (600 s per piece, then 900 s) | route 2: whole cube (cap 18,000 s) | state |
|---|---|---|---|
| TB-00 (flip source = input 0) | 256 pieces: 254 UNSAT, 2 timeouts (d042, d186) -> each split 16 ways: 32 of 32 UNSAT. 14,032.2 CPU s in all | **UNSAT in 5,509.2 s** | **CLOSED** (both routes) |
| TB-01 (flip source = input 1) | 256 pieces: 255 UNSAT, 1 timeout (d042) -> split 16 ways: 16 of 16 UNSAT. 13,811.9 CPU s in all | **UNSAT in 5,387.6 s** | **CLOSED** (both routes) |

The slowest second-level piece took 287 s, against its 900 s cap. Nothing was cut off by the budget
(`budget_stop=False`). No model was found in either cube, so no circuit with fewer than 12 gates exists in these
families.

Together with tpair-v1, all 15 instances of Theorem T are now UNSAT:

| instance | job | time |
|---|---|---|
| TA = Ext(4,9,3; 0->2), at most 2 sources | tpair-v1 | 409.1 s |
| TB-02 .. TB-13 (source = input 2, 3 or gate 4 .. 13) | tpair-v1 | 2,878.8 s down to 1.0 s |
| TB-00, TB-01 (source = input 0, 1) | tpairdeep-v1 | 5,509.2 s and 5,387.6 s whole; also by cube and conquer |

## Predictions (frozen 2026-12-23)

| id | statement | p | outcome | Brier |
|---|---|---|---|---|
| F0 | tests OK, hashes equal, four instance sizes match, CONTROL_OK, no bug | 0.75 | TRUE | 0.0625 |
| F1 | march_cu (not the simple splitter) splits TB-00 and TB-01 at level 1 | 0.85 | TRUE | 0.0225 |
| F2 | TB-00 is CLOSED | 0.72 | TRUE | 0.0784 |
| F3 | TB-01 is CLOSED | 0.72 | TRUE | 0.0784 |
| F4 | t = T_EQ_12 | 0.62 | TRUE | 0.1444 |
| F5 | t = T_EQ_11 (a checked 11-gate circuit) | 0.10 | FALSE | 0.0100 |
| F6 | the long route answers at least one cube within 18,000 s | 0.45 | TRUE (both, in about 5,400 s) | 0.3025 |
| F7 | every level-1 piece answered within 600 s (no level 2 needed) | 0.35 | FALSE (3 timeouts) | 0.1225 |
| F8 | no budget stop | 0.80 | TRUE | 0.0400 |
| F9 | no cube is CONFLICT or BUG | 0.97 | TRUE | 0.0009 |

Nine of the 10 went the more likely way. F6 did not: we gave the whole-cube route less than even odds, and it
finished both cubes in about 1.5 hours each. Mean Brier score: **0.086**.

## What it means

- **size(T) = 12** for T = 2y + x0 + x1 + x2 + x3 over the full binary basis. This is a solver result that is not
  yet certified. We found no published exact size for this function (checked 2026-12-28: arXiv:2509.13966
  "Smaller Circuits for Bit Addition", which gives the general upper bound 4.5n - 2m for weighted bit adders;
  arXiv:2102.12579; github.com/alexanderskulikov/boolean-circuits).
- By Corollary P12 (unreviewed), **every 14-gate circuit for SUM_6 (if one exists) has strong structure.** Any XOR-type
  gate on two inputs x, y is read by exactly one gate, is not an output, and no other gate reads both x and y. In
  particular, such a circuit has **no half adder on two inputs**, and no full adder whose first gate is x XOR y with
  that gate read twice. The known small adder designs start with input pairs whose XOR is read more than once
  (Figures 3, 4 and 7 of arXiv:2509.13966), so a 14-gate circuit, if one exists, must look unlike them. These are
  new provable restrictions for both open search families (U2* and CaseBX). They are the lever that plain CPU did
  not provide (GRADE-CNCDEEP-2026-12-23.md: Case B needs at least ~124 CPU-days on the current encoding).
- Nothing changes for SUM_6 itself: its size is still 14 to 16.

## What follows (section 5 of the frozen plan, T_EQ_12)

(a) **Certify before use.** Re-solve TA and all 14 TB cubes with CaDiCaL 2.1.3 writing LRAT proofs, check every
proof with cake_lpr (a checker verified in CakeML), and do the same with the separately written second encoder
enc_ext2. This is pre-registered as job tcert-v1 (PLAN-TCERT-2026-12-28.md, filed today). (b) Ask for an independent
review of Lemmas P, T2 and T3 and of the normal-form Lemma E. (c) Only after (a): encode P1-P5 into the U2* and
CaseBX families and measure them on the open cncdeep-v1 sub-cubes against their recorded costs.

## Files

`results/tpairdeep-v1/`: `stdout.txt`, `summary.json`, `results-tpairdeep.json` and the two control circuits
(`circuit-K4-d208.*`, `circuit-K4-d211.*`). The CNFs are not committed. `tpairdeep/job_tpairdeep.py` rebuilds them
exactly from the released encoder (tag v0.2.21 extcore.py, v0.2.22 tpair.py).
