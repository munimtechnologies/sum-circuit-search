# Pre-run review and grading plan for job sum-open-shapes-v1 (search 1b), 2026-12-03

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human has
checked this review. Text CC BY 4.0.

Job `sum-open-shapes-v1` (job_open.py, test_open.py; plan and frozen predictions V0, R1-R4 in
SEARCH1B.md, 2026-12-02) gives the 17 six-wire shapes that search 1 left open more solver time. It
is waiting for shared compute. We re-read it by hand before it runs. This note changes nothing in the
job or its predictions.

## 1. Checked, no defect found

1. **The 17 shapes are the right ones.** Every entry of `OPEN` (input shape, output shape, largest
   size proved UNSAT) matches the `[shape] ... timeout no_circuit_up_to=k` lines of search 1's
   stdout.txt exactly, character for character. The five open shapes left out are the ones SEARCH1B.md
   names: P x5 -> P@0+D@1 (s_max 9, closed by the sandwich bound) and the four shapes with outputs
   P@0+P@1+P@2 (s_max 10-13, which depend only on size(SUM_6)).
2. **s_max by hand** (phi(P) = 4.5, phi(D) = 8; s_max is the largest integer strictly below the drop).
   The eight with a drop of 9 (for example P+P+D+D = 25 -> D@0+D@1 = 16) have s_max 8. The eight with a
   drop of 10 (for example P x6 = 27 -> D@0+P@1+P@2 = 17) have s_max 9. P x6 -> D@0+D@1 (drop 11)
   has s_max 10. That is 8 + 8 + 1, which is what test_open.py asserts. Every start point (proved
   bound + 1) is at most s_max, so every shape gets at least one new size step.
3. **The two patches take effect.** Search 1's job.py imports sumcore as the module object `sc` and
   calls `sc.enumerate_shapes(...)` and `runner.search(ins, outs, 0, sm)` through attributes. So
   replacing `job.sc.enumerate_shapes` and `job.Runner.search` before `job.main()` changes what runs.
   The worker pool uses threads, not processes, so the patches are seen by every worker. The
   enumeration patch stops the job if it does not find exactly 17 shapes.
4. **"Proved up to" combines both runs correctly.** `Runner.search` starts its count at
   `s_lo - 1`, which with the patch is search 1's proved bound. A later UNSAT step raises it, and
   a timeout stops it.
5. **The MDFA' extension step** (sizes 4 and 5) is called with `s_lo = 4`, so the patch leaves it
   alone. It re-proves a known result and costs seconds.
6. **The downloaded code is the code that ran.** All five files the job fetches (job.py, sumcore.py,
   known_blocks.py, solve_one.py, test_sumcore.py) are in `results/sum-circuit-search-v1/code/` at
   tag v0.1.0, which is tried first. Their sha256 hashes are written to `code-source.json`.
7. **Tests.** `python -m unittest -v` in the work folder finds only test_open.py (stdlib, no network).
   The job then runs search 1's own test_sumcore from the downloaded code and stops if it fails.
8. **Budget.** 17 shapes x at most 6,000 s / 3 workers is about 567 minutes, inside the 650-minute
   deadline and the 690-minute container limit. Search 1 peaked at 0.16 GB with 2 workers on the same
   shapes, so 1 GB is enough for 3.
9. **Work folder.** The job names its folder by an absolute path. Other jobs that did the same have
   run normally (for example k5cut-v1, 2026-11-24).

## 2. Three shapes that can never be profitable

THEORY-OPEN22.md (written after search 1, before this job) closes three of the 17 by hand:
P x6 -> P@0+P@1+P@1+P@2, P x6 -> P@0+D@1+P@2 and P x6 -> P@0+P@1+D@2. A `profitable` status for
any of these three would contradict a proof, so it would be treated as a bug in our code or in
THEORY-OPEN22.md, not as a result. For the other 14, a profitable block would be re-checked by hand
and by the second encoder enc2.py, and its gain worked out with lemma.py, as SEARCH1B.md says.

## 3. How each frozen prediction is graded (from `results.json`)

Use `sanity`, `stats_for_verdicts` and the per-shape records in `shapes` (`s_max`, `status`,
`no_circuit_up_to`, `steps`). "Decided" means status `barrier_holds` or `profitable`.

| id | held if | failed if | not testable if |
|---|---|---|---|
| V0 | test_sumcore passed and `sanity_all_found` is true | either is false | the job stopped before the sanity step for a reason outside our code (download failed, container lost) |
| R1 | `n_profitable` = 0 | `n_profitable` >= 1 | V0 failed (the run is void) |
| R2 | at least 6 of the 8 shapes with `s_max` = 8 are decided | 5 or fewer | V0 failed |
| R3 | at most 4 of the 9 shapes with `s_max` >= 9 are decided | 5 or more | V0 failed |
| R4 | for at least 4 of the 8 shapes with `s_max` = 8, the step at s = 8 has `seconds` > 900 (a timeout at 4,500 s counts) | 3 or fewer | V0 failed |

A shape with status `not_run`, `error` or `sat_unverified` is not decided. Any `error` or
`sat_unverified` is reported first, with its message.

After grading: if every shape outside the three in section 2 is decided with no profitable block,
the one-column six-wire barrier rests only on size(SUM_6) (jobs f51-direct-v1 and sum6-lb-v1). The
grade goes in a separate dated file (GRADE-OPEN-<date>.md) and a new release.
