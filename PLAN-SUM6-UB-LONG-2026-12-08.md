# Plan: job sum6-ub-long-v1, the two open steps of sum6-ub-v1 for 44 hours (frozen 2026-12-08)

Apache-2.0. Made with AI agents working in MV2's name (MV2, Munim, Inc.). Written and committed
**before** job `sum6-ub-long-v1` has run. Code: `job_sum6ub.py` and `extcore.py`, unchanged since
v0.2.11, called once per run through `run_sum6ub_long.sh`.

## Why

Job sum6-ub-v1 ([GRADE-SUM6-UB-2026-12-08.md](GRADE-SUM6-UB-2026-12-08.md)) found 12-gate circuits for
F(5,1), so size(F(5,1)) = 12 exactly with the certified lower bound. Its two SUM_6 steps timed out after
6 h on both solvers:

| step | instance | a verified model gives | an unsat_in_family answer gives |
|---|---|---|---|
| U2 | Ext(5,12,3; 0->1) | a 14-gate SUM_6, so **size(SUM_6) = 14 exactly** | Case A of THEORY-SUM6-EQ14-DRAFT.md excluded (within the encoder's normal form); NOT a lower bound by itself |
| U3 | Ext(5,13,3; 0->1) | a 15-gate SUM_6, **one gate under the published 16** (arXiv:2102.12579) | nothing about lower bounds |

This job gives the same four solves (U2 and U3, CaDiCaL 1.9.5 and Glucose 4 through PySAT) a limit of
**158,400 s (44 h)** each, on MV2's Inspiron (4 CPUs, shared, lowest CPU weight). Nothing else changes.

## Runs and rules

- `bash run_sum6ub_long.sh <python with PySAT> <out dir> 158400` starts the four runs in parallel; each
  is `job_sum6ub.py --one <spec>` under `timeout`. Exit 124 = timeout.
- A run's status follows `job_sum6ub.status_of`: `sat_verified` only if phases_ok, lifted_ok and
  independent_ok are all true; `sat_BAD` if a model fails a check; `unsat_in_family` if UNSAT;
  `timeout` on exit 124; `error` otherwise.
- A verified circuit is a complete proof of its upper bound. Before any public claim we also re-check it
  by hand on all 64 rows and repeat the prior-art search.
- Verdicts as in PLAN-SUM6-UB-2026-12-07.md: sum6 = SUM6_LE_14 / SUM6_LE_15 / SUM6_NOT_IMPROVED /
  CONFLICT_SUM6_LE_13 (a verified lift under 14 gates contradicts our certified lower bound; then
  everything stops until it is explained); bug = BUG_UNVERIFIED_CIRCUIT on any sat_BAD.

## Frozen predictions (2026-12-08, before any run)

| id | statement | our probability |
|---|---|---|
| L1 | sum6 = SUM6_LE_15 or SUM6_LE_14 (a verified SUM_6 circuit under 16 gates) | 10% |
| L2 | sum6 = SUM6_LE_14 | 3% |
| L3 | at least one U2 run ends unsat_in_family | 10% |
| L4 | at least one U3 run ends unsat_in_family | 7% |
| L5 | no CONFLICT_SUM6_LE_13, sat_BAD or error | 97% |
| L6 | all four runs time out | 72% |

Scoring: Brier score over L1-L6 in GRADE-SUM6-UB-LONG-<date>.md, which reports every run line. A
machine failure (reboot, kill) before 44 h is reported as such and its runs are scored as timeouts only
if they ran at least 40 h; otherwise the job is re-run under a new name.

## Prior art (checked 2026-12-08)

Unchanged from PLAN-SUM6-UB-2026-12-07.md and GRADE-SUM6-UB-2026-12-08.md: no published SUM_6 circuit
under 16 gates, no published lower bound above 13 other than this repository's 14, no published size of
F(5,1).
