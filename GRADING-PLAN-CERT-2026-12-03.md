# Grading plan and pre-run review for job circuit-cert-v1 (fixed 2026-12-03, before any result)

Apache-2.0. Made with AI agents working in MV2's name (MV2, Munim, Inc., mv2@munimtech.com). No human has
checked this plan yet. Written **before** `circuit-cert-v1` has run: it has been queued since 2026-12-02,
and no result file exists. CERT-PLAN.md and the job's code are **not** changed. This file reads the
frozen predictions X1-X7 exactly as CERT-PLAN.md states them. Where their wording leaves a choice, it
fixes that choice now, and the grade will apply these rules verbatim.

## 1. Pre-run review (hand checks; no code was run for this review)

Files reviewed: `job_cert.py`, `enc2.py`, `brute.py`, `test_cert.py` (single commit 64c25f1, 2026-12-02),
and `stagecore.py` (single commit, 2026-11-17), which the job downloads from this repository.

**Pinned tools exist and match what the code expects.**
- CaDiCaL tag `rel-2.1.3` exists (lightweight tag on commit f13d74439a5b5c963ac5b02d05ce93a8098018b8).
- cake_lpr commit `033aad53d1733bd4b8ca41cf6f1b5fb5d84f8de2` (2026-10-31, "last cake_lpr update (before
  overhaul)") is the newest commit. Its parent a36874a (2026-07-22) replaced the heap and stack environment
  variables with the command-line flags `--CML_HEAP_SIZE=<MiB>` and `--CML_STACK_SIZE=<MiB>`, which the C
  wrapper consumes. So the job's call `cake_lpr --CML_HEAP_SIZE=1100 --CML_STACK_SIZE=200 <cnf> <proof>`
  matches the pinned version. cake_lpr has read binary LRAT natively since 2024-03-11, and the job falls
  back to text LRAT if the binary control fails. Success prints `s VERIFIED UNSAT` on stdout, which is the
  only string the job accepts. The repository ships `cake_lpr.sha256`, which the job checks.

**Encoders, traced clause by clause.**
- enc2 gate clauses: for selector (g, j, k, f), row r and input values (p, q), the clause is
  "not selected, or v_j != p, or v_k != q, or t = f[2p+q]". Constant inputs drop the clause when they
  contradict (p, q) and drop the literal otherwise. This is correct.
- enc2 outputs: y = value XOR polarity for every source, with the constant node giving y = polarity.
  Each forbidden word Y gets the clause that is false exactly when y = Y. This is correct.
- Both encoders admit exactly the 5 normal, non-degenerate two-input functions. enc2 lists them, and
  stagecore excludes 0000, "= p" and "= q" by three clauses.
- In `all_used=False` mode, both encoders say "exactly s gates, unused gates allowed". Padding is always
  possible, because every gate has at least 2 earlier nodes, so UNSAT at s means no circuit has at most s
  gates.
- Neither encoder can emit an empty clause (every exactly-one list and every forbidden-word clause is
  non-empty for n >= 2, m >= 1).
- `stagecore.decode` returns {n, gates [j, k, f], outs [src, pol]}, the format `brute.check_circuit` reads.

**brute.py.**
- Both prunings are sound for "at most s":
  - A gate equal to an existing class or a constant can be replaced by reading the old node.
  - Each gate adds at most one class, so a branch is dead when more target classes are missing than gates
    are left.
- On the largest tiny case (SUM_3 or F(3,2) at 4, UNSAT), the tree has at most about 1.7 million nodes, so
  it runs in seconds to minutes.
- F(3,2): bit1 = NOT bit2 (= NOT majority), so it is a full adder with one output negated, as CERT-PLAN
  says.

**Test expectations, hand-traced.**
- Input tables 10 and 12. The five functions on them give 6, 8, 14, 2 and 4.
- Relation widths: SUM_2 2, SUM_3 2, F(3,2) 3, F(4,1) 3, F(5,1) 3. Row 15 of F(4,1) is (1, 0, 1).
- PHP(3,2) has 6 variables and 9 clauses.
- `dimacs` and `parse_solver_output` return the expected strings.
- Both `summarize` cases give the asserted labels.
- The 9-gate F(4,1) circuit was traced on 10 of its 16 rows (0000, 1000, 1100, 1111, 0010, 0011, 1011,
  1010, 0001, 1110), and every row gives 1 + count.
- `test_cert` has **15** tests, and the 2 stagecore tests run only if the setup download worked.

**Verdict: no defect that can change a grade.** Three gaps are recorded here and handled by the rules in
section 2.
- **G1 (time).** The budget check before each solver call ignores the checker's time. The checker gets
  max(600 s, 3 x solve time). If SUM_5 or F(5,1) at 10 solves UNSAT near its 4,500 s limit, its check can
  run past the container's 400-minute timeout. That record (and any later one) would then be lost: records
  are saved only after each instance finishes, and solver logs live in /tmp. Everything before it is
  already saved in `out/results-cert.json` and printed to stdout.
- **G2 (resources).** If cake_lpr runs out of its 1,100 MiB heap or 200 MiB stack, it prints
  "CakeML heap space exhausted." (or "stack") on stderr, and the job labels the record
  `unsat_check_rejected`. That is a resource failure, not a rejected proof.
- **G3 (wording).** X6 and X7 say "certified UNSAT within its 75 minutes". The 75 minutes is the
  solver's limit (LONG = 4,500 s). The checker has its own limit.
- Good, unlike job_sum6lb: a `sat_BAD` record keeps its decoded circuit, so a bad model can be inspected
  without a re-run.

## 2. Grading rules (apply in this order)

**V0 Validity.** Read `compete-results/circuit-cert-v1/summary.json`, stdout and `out/results-cert.json`.
- An infrastructure loss (status `error` with "container ... is gone", host restart, or no step run) gets
  **no grade**. Re-file it as `circuit-cert-v2`, unchanged.
- A run on a second machine is graded by SECOND-MACHINE-RUNS-2026-12-03.md.
- The job's own timeout **is** graded from the records present. A missing record counts as not run.
- `test_cert` must report `Ran 15 tests` and `OK` with no skips. If it shows skips, stagecore was missing,
  and every stagecore record is void.

**T0 Tools.**
- `verdict == TOOLS_FAILED`: no grade on X1 to X7. File a fix job.
- `tools.cake_head` must start with 033aad5, and `cadical_version` must show 2.1.3.
- `cake_sha256_check` must report `OK` for `cake_lpr.S`. If it does not, every "certified" label is void
  for claims, even though X1 is still graded as written.

**Resource rule (G2).** A record with check `rejected` whose `check_stderr_tail` contains "exhausted" is
treated exactly like a timeout. It proves nothing, counts against the prediction that needed it, and is
not a bug.
- Any other rejection of a proof for an UNSAT answer is a **bug report**. It is listed in the grade and
  investigated before the next certificate job.
- One rejection does not void other proofs that cake_lpr verified. Each proof is checked on its own by a
  verified checker.

**Predictions** (`summary` keys in results-cert.json; if `summary` is missing because of G1, the grade
recomputes it by hand from `records` with `job_cert.summarize`'s logic):

| id | holds iff | p |
|---|---|---|
| X1 | `controls_ok` is true. Record which LRAT format was used (`controls.binary`). If X1 fails, every "certified" label in this run is void | 0.95 |
| X2 | `brute_agrees` is true, and all 6 brute records are present with `complete` true | 0.97 |
| X3 | `known_small_values_certified` is true (all 18 known records at their expected status) | 0.75 |
| X4 | `size_f41` and `size_f42` are both `EQUALS_9_CERTIFIED` or `AT_LEAST_9_CERTIFIED`. F(4,2) at 9 is not run; size 9 for it follows from F(4,1)'s verified 9-gate circuit and duality | 0.60 |
| X5 | `encoder_conflicts` is empty **and** `duality_agrees` is true | 0.98 |
| X6 | the SUM_5 at 10 record is `unsat_certified` (solver finished within 4,500 s; checker verified within its own limit) | 0.30 |
| X7 | the F(5,1) at 10 record is `unsat_certified` (same reading) | 0.25 |

Brier score, fixed now: B = (1/7) x sum over i of (p_i - o_i)^2, with o_i = 1 if X_i holds, else 0. The
grade reports B and compares it with B = 0.25 (a constant 0.5).

**Consistency checks (a failure is a bug, never a result).**
- K1: `k1_consistent` is true. F(5,1) at 10 must not be SAT when F(4,1) >= 9 is certified (Lemma 0').
  A violation stops every SUM_6 claim until it is explained.
- C1: a verified SUM_5 circuit with 10 gates would contradict size(SUM_5) = 11 (arXiv:2102.12579). Before
  anything else, re-check it by hand on all 32 rows. Even if it is correct, nothing is said in public
  until a second, independent check is done.
- C2 (cross-job): this job's answers at F(4,1) and F(4,2) at 8 and F(5,1) at 10 must agree with any
  decided answer that f51-direct-v1 or sum6-lb-v1 gives for the same question. f51-direct's F(4,1) and
  F(4,2) at 8 ask the same "at most 8" question. A SAT answer must come with a verified circuit. A
  disagreement between UNSAT and a verified SAT is a bug in one encoder.

## 3. What the grade may claim

- If X1 and X4 hold and T0 passes: "size(F(4,1)) = size(F(4,2)) = 9. Every computer step is certified
  by LRAT proofs checked by cake_lpr and cross-checked by two independent encoders. The encoders
  themselves are not formally verified."
  - Before writing it, search again for a published exact size of F(4,1) (SUM_4 plus a constant).
  - This small value alone does not get a website article. It goes in the release notes and becomes part
    of the chain to S_6 >= 14 (Lemma 0' gives size(F(5,1)) >= 11, with every computer step certified).
- X6 or X7 failing on time is not evidence about the answer.
- Never write "proof" for any UNSAT answer that lacks `unsat_certified` from both encoders, except in the
  stagecore-only items, where the grade must say "one encoder".

## 4. Measurements recorded for the F(5,1) at 11 certificate job

For every `unsat_certified` record, the grade tabulates `solve_seconds`, `proof_bytes`, `check_seconds`,
the proof rate (bytes per solve second) and the ratio of check time to solve time. Design rules for the
next certificate job are fixed now:
- Projected proof size = (the F(5,1) at 10 rate, or else the SUM_5 at 10 rate) x the F(5,1) at 11 solve
  time measured by f51-direct-v1 or sum6-lb-v1.
- Projected checker time = the measured ratio x that solve time.
- If the projected proof is <= 5 GB and the projected check is <= 6 h, use one run: raise PROOF_CAP to
  1.3 x the projected size, include the checker's time in the budget, and write a "started" marker before
  each long call (this fixes G1).
- Otherwise use cube-and-conquer: one proof per cube, every cube checked by cake_lpr, and the cubes'
  coverage checked by a separate stdlib script with its own tests.

## 5. Output

The grade goes in `GRADE-CERT-<date>.md` (a separate file; this plan stays unchanged). It comes with
`results/circuit-cert-v1/` (results-cert.json, summary.json, stdout, the exported F(5,1) at 11 CNF if it is
under 2 MB, else its SHA-256 and size) and a new archived release.
