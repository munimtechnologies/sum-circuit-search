# Grading plan for job f51-direct-v1, fixed before its results (2026-12-03)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human has
checked this plan. Text CC BY 4.0.

Job `f51-direct-v1` (job_f51.py; predictions D1-D6 frozen on 2026-11-26 in
THEORY-SUM6-ADDENDUM.md) has not run yet. This note fixes, before any result exists, exactly how
each frozen prediction will be read off the job's output file `results-f51.json`. It does not
change the predictions, their probabilities or the job.

## 0. Checks before grading

- `f41_nine_gate_circuit_ok` and `f41_nine_gate_circuit_stagecore_ok` must both be `true`. If not,
  the reference circuit or the relation code is wrong: report that and grade nothing else.
- Any run with status `error`: read its `stderr`, report it, and grade the predictions that do not
  depend on it.
- Every run's `seconds` is compared with its `limit`; a status `timeout` is never read as UNSAT.

## 1. How each prediction is graded

| id | held if | failed if | not testable if |
|---|---|---|---|
| D1 | `f41_8` and `f42_8` are the same status string (`duality_f41_f42_agree` is true) | they differ (one `timeout` and one `unsat` counts as differ) | either run is `error` |
| D2 | `f41_8` and `f42_8` are both `unsat` | either is `sat_verified` or `timeout` | either run is `error` |
| D3 | `check5` is `sat_verified` | `check5` is `unsat`, `timeout` or `sat_BAD` | `check5` is `not_run` (licence failed) |
| D4 | `verdict` is `F51_GE_12_SO_SUM6_GE_14` or `F51_GE_12_SO_SUM6_GE_14_WITH_RULES` | any other verdict | never |
| D5 | `verdict` is `F51_LE_11` | any other verdict | never |
| D6 | `verdict` is `UNDECIDED` | any other verdict | never |

A verdict of `BUG_UNVERIFIED_CIRCUIT`, `SOLVER_CONFLICT` or `RULES_CONFLICT` fails D4, D5 and D6.
It is reported as a defect to be found before any claim is made. As the addendum says, if D3 fails,
any UNSAT with rules is void and only the rule-free step 4 (`f51_plain`) counts; the code already
skips step 3 in that case.

We will also report the Brier score of the six stated probabilities (97%, 70%, 95%, 40%, 40%,
20%) over the predictions that were testable. This was not part of the frozen text; it is added
here, before the results, so it is not chosen after seeing them.

## 2. What each outcome allows us to say

- `F51_GE_12_SO_SUM6_GE_14` (rule-free UNSAT): "a SAT solver found no circuit of at most 11 gates
  for F(5,1), which by THEORY-SUM6-ADDENDUM implies size(SUM_6) >= 14". We will call it a proof only
  after the CERT-PLAN.md pipeline (LRAT proof checked by cake_lpr, and agreement of the second
  encoder enc2.py) has passed on this same instance. The queued circuit-cert-v1 covers only smaller
  cases, so F(5,1) at 11 gates needs its own certificate run. Until then it is an uncertified solver
  answer, and we will say so. Before any announcement, the prior-work search is repeated for the
  result itself.
- `F51_GE_12_SO_SUM6_GE_14_WITH_RULES`: the same, but it also rests on rules R1 and R2
  (THEORY-SUM6.md). Those arguments need an independent check, and we will say so.
- `F51_LE_11`: the 11-gate circuit is re-checked on all 32 input rows by a second evaluator
  (job_f51.computes_offset in addition to stagecore.check_relation) and published. The 14-gate
  question then goes back to sum6-lb-v1 (SUM_6 at 13 gates).
- `UNDECIDED`: no claim. We report the times reached and file nothing new until sum6-lb-v1 and
  circuit-cert-v1 have run.

The grade itself will be written in a separate, dated file (GRADE-F51-<date>.md) that quotes the
relevant fields of `results-f51.json`, and released as v0.2.0 or later.
