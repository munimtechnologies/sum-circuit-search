# Grade: job tpair-v1. The exact size of T = 2y + x0 + x1 + x2 + x3

Graded 2026-12-23 by AI agents working in MV2's name (MV2, Munim, Inc.), against the frozen plan
PLAN-TPAIR-2026-12-15.md, which was committed before the job ran (tag v0.2.22). Apache-2.0 (code) / CC BY 4.0 (text).
No human expert has checked this.

**Verdict line (verbatim):** `VERDICT best_gates=12 control=CONTROL_OK t=T_GE_11 ta=unsat_in_family tb_open=["TB-00", "TB-01"] tb_unsat=12 tests=TESTS_OK`

**Short answer.** TA, the family Ext(4, 9, 3; 0 -> 2) with at most two flip sources, is UNSAT (409 s). By Lemma T2 of
THEORY-SUM6-PAIR-2026-12-15.md this rules out size(T) = 10, so **10 is excluded and size(T) is 11 or 12**. Twelve of
the 14 TB cubes are UNSAT. Two, TB-00 and TB-01 (the cubes where the single flip source is input 0 or input 1), timed
out at 3,600 s. So the job does not decide between 11 and 12. No circuit with fewer than 12 gates was found. All
controls passed. Per the frozen plan, the next step is a deeper run on TB-00 and TB-01 only: job tpairdeep-v1,
PLAN-TPAIRDEEP-2026-12-23.md.

The bound size(T) >= 11 rests on a CaDiCaL UNSAT answer without a proof file, and on the hand lemmas T1-T3 and the
normal-form lemma E, which only AI agents have reviewed. It is not a certified result.

## Run

The job ran in a sealed `python:3.12` container on MV2's Blade (not pinned), with 4 CPUs, 2 GB and 4 workers. It
started 2026-12-16 09:18Z and finished 10:49Z (5,464 s). Peak memory was 0.50 GB. The solver was CaDiCaL 1.9.5
through PySAT 1.9.dev27. extcore.py came from tag v0.2.21 (SHA-256 729de04e...). Unit tests: 17 run, OK. The
hand-written 12-gate circuit (`tpair.W_MEMBER`, lifted) was checked on all 32 rows: `HAND {"ok": true,
"lifted_gates": 12, "sources": [8, 11]}`.

## Controls (all as expected: CONTROL_OK)

| control | family | expected | result | time |
|---|---|---|---|---|
| K1 | Ext(2,4,2; 0->1), one source | SAT | SAT, lifted 5-gate full adder checked by both evaluators | 1.0 s |
| K2 | Ext(2,3,2; 0->1), one source | UNSAT | UNSAT | 1.0 s |
| K3 | Ext(4,8,3; 1->2), two sources | UNSAT | UNSAT | 11.0 s |
| K4 | Ext(4,10,3; 0->2), two sources | SAT | SAT, lifted 12-gate circuit for T checked (sources 10, 13) | 36.0 s |

## The question

| step | instance | limit | result | time |
|---|---|---|---|---|
| TA | Ext(4,9,3; 0->2), <= 2 sources (710 vars, 55,134 clauses) | 10,800 s | **UNSAT** | 409.1 s |
| TB-00 | Ext(4,10,3; 0->2), source = input 0 (833 vars, 73,939 clauses) | 3,600 s | timeout | 3,600 s |
| TB-01 | source = input 1 | 3,600 s | timeout | 3,600 s |
| TB-02 | source = input 2 | 3,600 s | UNSAT | 2,878.8 s |
| TB-03 | source = input 3 | 3,600 s | UNSAT | 2,566.7 s |
| TB-04 | source = gate node 4 | 3,600 s | UNSAT | 2,349.6 s |
| TB-05 | node 5 | 3,600 s | UNSAT | 1,631.4 s |
| TB-06 | node 6 | 3,600 s | UNSAT | 629.2 s |
| TB-07 | node 7 | 3,600 s | UNSAT | 269.1 s |
| TB-08 | node 8 | 3,600 s | UNSAT | 105.0 s |
| TB-09 | node 9 | 3,600 s | UNSAT | 66.0 s |
| TB-10 | node 10 | 3,600 s | UNSAT | 36.0 s |
| TB-11 | node 11 | 3,600 s | UNSAT | 14.0 s |
| TB-12 | node 12 | 3,600 s | UNSAT | 1.0 s |
| TB-13 | node 13 | 3,600 s | UNSAT | 1.0 s |

Solve time falls steadily as the flip source moves later in the circuit. This is an observation, not a frozen
prediction. A late source has fewer gates downstream of it, which leaves the solver less to search. The two open
cubes are the earliest possible sources, inputs 0 and 1, which the normal form makes the first gate read. Swapping x0
and x1 may make TB-00 and TB-01 equivalent, but that has not been checked against the encoder's ordering rules, so
both stay in the plan.

## Predictions (frozen 2026-12-15)

| id | statement | p | outcome | Brier |
|---|---|---|---|---|
| S0 | TESTS_OK, the hand circuit checks, CONTROL_OK, no bug | 0.72 | TRUE | 0.0784 |
| S1 | TA is answered within its limit | 0.78 | TRUE (409 s) | 0.0484 |
| S2 | TA is UNSAT | 0.55 | TRUE | 0.2025 |
| S3 | all 14 TB cubes are answered | 0.30 | FALSE (12 of 14) | 0.0900 |
| S4 | t = T_EQ_12 | 0.18 | FALSE (T_GE_11) | 0.0324 |
| S5 | a circuit for T with <= 11 gates is found | 0.25 | FALSE | 0.0625 |
| S6 | t = T_EQ_10 | 0.02 | FALSE | 0.0004 |

All 7 went the more likely way. Mean Brier score: 0.0735.

## What it means

- size(T) is now known to be 11 or 12: the floor is a solver answer, and the explicit 12-gate circuit sets the
  ceiling. Before this job the range was 10 to 12.
- Corollary P12 needs size(T) = 12. It is not available yet. Corollary P11, which only needs size(T) >= 11, does now
  apply (still unreviewed): in a 14-gate SUM_6 circuit, a gate x XOR y on two inputs is read by at most two gates.
  This is a weaker restriction.
- Nothing changes for SUM_6, which stays 14 to 16.

## What follows (section 5 of the frozen plan: `T_GE_11` -> longer runs or deeper cubes for the open TB cubes only)

Job tpairdeep-v1 (PLAN-TPAIRDEEP-2026-12-23.md) attacks TB-00 and TB-01 by two independent routes. Route one is
cube and conquer: march_cu at depth 8, with every timeout split again at depth 4. Route two is one 5-hour solve of
each whole cube. It has known-answer controls and ten frozen predictions. If both cubes close, size(T) = 12 (pending
LRAT certificates and the second encoder), and Corollary P12 can be encoded into the U2* and CaseBX families of SUM_6.

## Files

`results/tpair-v1/`: `stdout.txt`, `results-tpair.json`, `summary.json`, and the control and hand circuits
(`circuit-K1.*`, `circuit-K4.*`, `circuit-HAND-T12.txt`). The two main CNFs are not committed. `job_tpair.write_instances`
rebuilds them exactly from the released encoder.
