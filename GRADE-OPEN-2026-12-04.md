# Grade: search 1b (job sum-open-shapes-v1), 2026-12-04

MV2 of Munim, Inc. (mv2@munimtech.com). Graded by AI agents working in his name; no human
expert has checked it. Text CC BY 4.0. Graded from the raw files only:
results/sum-open-shapes-v1/results.json, progress.jsonl, code-source.json and summary.json
(copied unchanged from the job's output).

The plan was frozen before the run: SEARCH1B.md (predictions V0, R1-R4, 2026-12-02) and
REVIEW-OPEN-2026-12-03.md section 3 (grading table). SEARCH1B.md gave no probabilities, so
there is no Brier score for this job.

## The run
- Ran on the Dell, 2026-12-03 22:48Z to 2026-12-04 06:05Z (431.9 minutes), 2 CPUs,
  3 worker threads, peak memory 0.29 GB. Exit code 0 for every step.
- Limits as planned: 4,500 s per size step, 6,000 s per shape, 650 minutes in all.
  Steps that hit the limit report 4,500-4,890 s. The extra time comes from the
  solver subprocess shutting down under three threads on two CPUs.
- No `error`, `sat_unverified` or `not_run` status anywhere (section 3 says these would be
  reported first).

## Verdicts (REVIEW-OPEN section 3, quoted rules)

| id | rule | observed | verdict |
|---|---|---|---|
| V0 | test_sumcore passed and `sanity_all_found` is true | test_sumcore ran 22 tests, OK; all 5 known blocks found at their sizes (full adder 5, Stockmeyer 4, MDFA' 6, MDFA 8, pairing XOR 1) | HELD |
| R1 | `n_profitable` = 0 | 0 | HELD |
| R2 | >= 6 of the 8 s_max=8 shapes decided | 5 of 8 | FAILED |
| R3 | <= 4 of the 9 s_max>=9 shapes decided | 0 of 9 | HELD |
| R4 | >= 4 of the 8 s_max=8 shapes have an s=8 step with seconds > 900 | 8 of 8 (2,054.7 to 4,890.5 s) | HELD |

R2 failed by one shape: the three s_max=8 shapes still open each timed out at s = 8.

## What changed: 4 more of the 22 open shapes are closed

Shape ids are those of results/open22-sandwich/open22.json (v0.1.1).

| id | shape | before this job | this job | now |
|---|---|---|---|---|
| 1 | P+P+D+D -> D@0+D@1 | open unless size(SUM_6) = 16 | s=8 UNSAT (2,587.9 s) | **closed** |
| 2 | P+P+P+P+D -> D@0+P@1+P@1 | open unless size(SUM_6) = 16 | s=8 UNSAT (3,549.2 s) | **closed** |
| 5 | P x6 -> P@0+P@0+P@1+P@2 | closed if size(SUM_6) >= 14 | s=8 UNSAT (3,705.6 s) | **closed** |
| 7 | P x6 -> P@0+P@1+P@1+P@1 | closed if size(SUM_6) >= 14 | s=8 UNSAT (3,427.6 s) | **closed** |
| 8 | P x6 -> P@0+P@1+P@1+P@2 | closed by hand (sandwich) | s=8 UNSAT (2,054.7 s) | closed (the SAT answer agrees with the hand proof) |
| 19 | P x6 -> D@0+D@1 | no circuit up to 7 | s=8 UNSAT (1,824.7 s), s=9 timeout | open, window now 9..10 |

All the other open shapes timed out at their first new size and keep their bounds.

Tally of the 22 shapes search 1 left open (results/open22-status-2026-12-04.json):

| status | v0.1.1 (2026-12-02) | now |
|---|---|---|
| closed | 4 (ids 8, 9, 13, 17) | 8 (adds 1, 2, 5, 7) |
| closed if size(SUM_6) >= 14 | 10 | 8 (ids 3, 11, 14, 15, 18, 20, 21, 22) |
| open unless size(SUM_6) = 16 (SAT only) | 8 | 6 (ids 4, 6, 10, 12, 16, 19) |
| open in total | 18 | 14 |

So of the 441 one-column shapes on at most six input wires, 427 are now closed: 419 by
search 1, 4 by the sandwich bound and 4 by this job. None was profitable. If six bits need
14 gates, 6 shapes remain, and only the SAT solver can close them.

## Cross-checks
- Shape 8 was closed by hand in THEORY-OPEN22.md before this run. The solver independently
  found no 8-gate circuit for it, which agrees.
- Shapes 13 and 17 (also closed by hand) timed out at s = 9. A timeout says nothing either
  way, so there is no conflict.
- The MDFA' extension again found no circuit with 4 or 5 gates (1.4 s each), as in search 1.

## Limits
The new "no circuit" answers come from one SAT solver (CaDiCaL 1.9.5 through PySAT) with no
proof certificate. The certified pipeline (circuit-cert-v1: LRAT plus cake_lpr) has so far
been run only on smaller instances. The barrier covers only one-column P/D blocks on at most
six input wires and is not a lower bound for SUM_n.

## Next
Search 1c (job sum-open-shapes2-v1, PLAN-OPEN2-2026-12-04.md, frozen before it runs) gives
10 of the 14 open shapes 4 hours per size step: the 6 that only the solver can close (ids
4, 6, 10, 12, 16, 19) and the 4 that close either way (ids 3, 11, 14, 15: by the solver, or
by size(SUM_6) >= 14). Left out are the four with binary outputs P@0+P@1+P@2 (ids 18, 20,
21, 22). They depend only on size(SUM_6), which is what the F(5,1) cube jobs work on.
