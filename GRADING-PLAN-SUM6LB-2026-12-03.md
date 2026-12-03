# Grading plan for job sum6-lb-v1, fixed before its results (2026-12-03)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human has
checked this plan. Text CC BY 4.0.

Job `sum6-lb-v1` (job_sum6lb.py, sum6rules.py; predictions T0-T4, C5, M6a-M6c frozen on
2026-11-24 in THEORY-SUM6.md; consistency checks K1-K2 registered on 2026-11-26 in
THEORY-SUM6-ADDENDUM.md; pre-run review REVIEW-SUM6LB-2026-12-03.md) has not run yet. This note fixes,
before any result exists, exactly how each frozen prediction will be read off the job's output file
`results-sum6lb.json`. It does not change the job, the predictions or their probabilities.

## 0. Where each answer sits in `results-sum6lb.json`

Every solver call is one entry of `runs` with `kind`, `s`, `mode`, `limit`, `seconds` and `status`
(`unsat`, `sat_verified`, `sat_BAD`, `timeout` or `error`). Below, `kind@s` means the entry with
that kind and size in mode `atmost` (step 1), unless a mode is named. Summary fields: `sum4_ge_9`,
`f41_ge_9`, `sum5_ge_11`, `f51_ge_11`, `check5_pruned0`, `check5_pruned01`, `check5_ok`,
`sum6_mode`, `sum6_13`, `verdict`.

Rules for every reading:

- A `timeout` is never read as UNSAT, and never as SAT.
- An `error`: quote its `stderr`, and mark every prediction that needs that run "not testable".
- `sat_BAD` (a solver model that failed the row-by-row re-check, or broke the rule clauses) is a
  defect in our own code. It is reported before anything else and no bound is claimed from that run.
  Note found while writing this plan: the job keeps circuits only for `sat_verified` runs, so a
  `sat_BAD` circuit is not saved. If one appears, a small follow-up job re-solves that one instance
  with `--one` and prints the model, so the defect can be traced. (This does not affect any verdict.)

## 1. How each prediction is graded

| id | stated prob. | held if | failed if | not testable if |
|---|---|---|---|---|
| T0 | 99% | `sum4@8` is `unsat` | `sat_verified`, `sat_BAD` or `timeout` | `error` |
| T1 | 70% | `f41@8` is `unsat` | `sat_verified`, `sat_BAD` or `timeout` | `error` |
| T2 | 65% | `f42@8` is `unsat` | `sat_verified`, `sat_BAD` or `timeout` | `error` |
| T3 | 85% | `sum5@10` is `unsat` (its limit is 3,600 s, the frozen "60 min") | any other status except `error` | `error` |
| T4 | 55% | `f51@10` is `unsat` (limit 3,600 s) | any other status except `error` | `error` |
| C5 | 95% | `check5_ok` is true (`check5_pruned0` is `sat_verified`, and `check5_pruned01` is `sat_verified` or `not_run`) | `check5_ok` is false | `check5_pruned0` is `error` |
| M6a | 30% | `sum6_13` is `unsat` | `sum6_13` is `sat_verified`, `sat_BAD` or `timeout` | `sum6_13` is `skipped` or `error` |
| M6b | 2% | `sum6_13` is `sat_verified` | `sum6_13` is `unsat`, `sat_BAD` or `timeout` | `sum6_13` is `skipped` or `error` |
| M6c | 68% | `sum6_13` is `timeout` | `sum6_13` is `unsat`, `sat_verified` or `sat_BAD` | `sum6_13` is `skipped` or `error` |

M6a, M6b and M6c are exclusive, and when testable exactly one of them holds.

We will also report the Brier score of the nine stated probabilities over the predictions that were
testable. This was not part of the frozen text. It is added here, before the results, so it is not
chosen after seeing them. One honest note on the frozen numbers: they are not fully coherent with
facts found two days later. By duality, F(4,1) and F(4,2) have the same size, so T1 and T2 should have
had the same probability, and by Lemma 0' T1 implies T4 apart from timeouts. We grade the numbers
exactly as frozen.

## 2. Consistency checks (graded before any claim)

These follow from proved statements in THEORY-SUM6.md and THEORY-SUM6-ADDENDUM.md, or from published
values. Each "conflict" below means a bug in our encoder, our lemmas or the evaluator. If any conflict
appears, no bound from this job is claimed until it is explained.

| id | statement | conflict if |
|---|---|---|
| K1 (registered 11-26) | F(4,1) >= 9 implies F(5,1) >= 11 (Lemma 0') | `f41@8` is `unsat` and `f51@10` is `sat_verified` |
| K2 (registered 11-26) | F(4,1) and F(4,2) have the same size (duality) | one of `f41@8`, `f42@8` is `unsat` and the other `sat_verified` |
| K3 (new) | F(4,1) has a 9-gate circuit (job_f51.py lists one, checked on all 16 rows), so by duality F(4,2) does too | `f41@9` or `f42@9` is `unsat` |
| K4 (new) | size(SUM_4) = 9 and size(SUM_5) = 11 are published (arXiv:2102.12579) | `sum4@8` or `sum5@10` is `sat_verified` (the published value would be wrong, or our checker is; we would re-check the circuit by hand on every row before saying either) |
| K5 (new) | 11-gate SUM_5 circuits exist | `check5_pruned0` is `unsat` (this is C5 failing; it voids every rule-based UNSAT, here and in f51-direct-v1, whose step 3 uses the same rules) |

A `timeout` in any of these runs is never a conflict.

## 3. Cross-checks with job f51-direct-v1 (whichever finishes second is checked against the first)

Both jobs use the same encoder (stagecore.py, one commit a5e970a) and the same solvers.

- X1. `f41@8` and `f42@8` here must not contradict `f41_8` and `f42_8` there (one `unsat`, the other
  `sat_verified`). Different time limits (600 s here, 900 s there) can make one a `timeout`; that is no
  conflict.
- X2. This job's `f51@11` (at most 11 gates, 600 s) is the same instance as f51-direct-v1's rule-free
  step 4 (`f51_plain`, 8,400 s). An `unsat` here with a `sat_verified` there, or the reverse, is a
  conflict.
- X3. A verified 13-gate SUM_6 circuit here (M6b) together with an `unsat` for F(5,1) at 11 gates in
  either job contradicts Lemma 0' (size(SUM_6) >= size(F(5,1)) + 2). Neither result is claimed until
  that is explained.
- X4. If C5 fails here (K5), f51-direct-v1's `F51_GE_12_SO_SUM6_GE_14_WITH_RULES` verdict is void as
  well, because it rests on the same rules R1 and R2. Its rule-free verdict `F51_GE_12_SO_SUM6_GE_14`
  is not affected.

## 4. A reading the job does not print, fixed now

The job's `verdict` looks only at step 3. But step 1 also runs F(5,1) at most 11 gates. **If `f51@11`
is `unsat`, that alone means size(F(5,1)) >= 12 and so, by Lemma 0' (THEORY-SUM6-ADDENDUM.md),
size(SUM_6) >= 14, with no rules R1/R2 involved.** It is the same claim as f51-direct-v1's
`F51_GE_12_SO_SUM6_GE_14` and gets the same treatment (section 5). With a 600 s limit we expect a
`timeout` there; we write this rule down now so that an `unsat` cannot be read in some other way after
the fact. If `f51@11` is `sat_verified` (and `f51@10` is `unsat`), then size(F(5,1)) = 11 exactly, the
F(5,1) road is closed, and step 3 is the only route left in this programme.

## 5. What each outcome allows us to say

- `SUM6_GE_14` (step 3 UNSAT, and step 1 re-proved size(SUM_5) >= 11): "a SAT solver found no SUM_6
  circuit of 13 gates obeying rules R1, R2 and the symmetry rule; by THEORY-SUM6.md every 13-gate
  circuit would obey them, so size(SUM_6) >= 14". This rests on (i) the hand proofs of R1 and R2, which
  no human has checked, (ii) the CNF encoder and the rule clauses, and (iii) a solver answer with no
  proof certificate. We will call it a proof only after an LRAT certificate for this exact CNF is
  checked by cake_lpr and the second encoder (enc2.py) agrees, as in CERT-PLAN.md. circuit-cert-v1
  covers only smaller cases, so this instance needs its own certificate run, sized first from
  circuit-cert-v1's measured proof rate (bytes per second) and checker time.
- `SUM6_GE_14_GIVEN_PUBLISHED_SUM5`: the same, but also conditional on size(SUM_5) = 11 from
  arXiv:2102.12579, because this job could not re-prove it in time. Said that way.
- If both this job and f51-direct-v1 give size(SUM_6) >= 14 by different routes (rules here,
  rule-free there), we report two independent solver answers agreeing. That is stronger evidence, but
  still not a certified proof.
- `SUM6_13_GATE_CIRCUIT_FOUND`: the circuit is re-checked on all 64 input rows by a second evaluator
  written separately from stagecore.check_relation, checked against X3, and published with the
  gate list. It would beat the best published SUM_6 circuit (16 gates). We would not claim that it beats
  4.5n for SUM_n until the whole block construction (THEORY-BLOCKS.md Theorem 3) has been assembled and
  counted gate by gate.
- `UNDECIDED_TIMEOUT`: no claim. We report the times reached. A follow-up job with the extra sound rules
  R3 and S' (REVIEW-SUM6LB-2026-12-03.md, section 3) is filed only if f51-direct-v1 has not already
  settled the question.
- `UNDECIDED_SKIPPED` (C5 failed): no claim. The failed check is a bug report against our own lemmas or
  encoder, and finding it comes before any other work on this question.

On any outcome that would put size(SUM_6) >= 14 or a 13-gate circuit on the website, the prior-work
search is repeated for the result itself first.

The grade will be written in a separate, dated file (GRADE-SUM6LB-<date>.md) that quotes the relevant
fields of `results-sum6lb.json`, and released as a new version.
