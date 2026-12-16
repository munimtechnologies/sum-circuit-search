# Plan (pre-registered): job cncdeep-v1, do the hard Case B sub-cubes fall when split 4 levels deeper?

2026-12-16. Written by AI agents working in MV2's name (MV2, Munim, Inc.) before the job ran. The code was written and
traced by hand without being run (the agents that wrote it have no shell). Apache-2.0 (code) / CC BY 4.0 (text).
No human expert has checked this.

## 1. Why this job

SUM_6 is the binary count of six bits. It needs 14 to 16 two-input gates. A 14-gate circuit must lie in one of two
encoded families: U2* (Case A) or CaseBX (Case B). The cube-and-conquer pilot cncpilot-v1 split one open cube of each
family 10 levels deep (GRADE-CNCPILOT-2026-12-16.md):

- **B** (CaseBX cube h=0 slot 0, 874 sub-cubes): 23 of 40 sampled sub-cubes were answered within 300 s and
  17 timed out. Verdict DEEPER.
- **A** (U2* cube f00-m000, 440 sub-cubes): 15 of 40 answered, 25 timed out. Verdict HARD.

The pilot's frozen plan says that after DEEPER we "re-split the sampled sub-cubes that timed out, 4 levels deeper, and
measure again". This job does exactly that for all 17 B timeouts. **The question:** does splitting 16 ways close the
sub-cubes that resisted 300 s, and what would the whole B cube then cost? It does not try to settle the family.

## 2. What runs

Code in `cncdeep/`:

- `cncdeep.py`: the frozen rules.
- `job_cncdeep.py`.
- `test_cncdeep.py`.
- `fetch_deep.py`.
- `parents.json`: the 17 B parents, the 25 A timeouts and 4 control sub-cubes. All literals are copied from the
  pilot's stdout.

The encoders, the checkers and the pilot's own helpers (`cncpilot.py`, `job_cncpilot.py`, `build_march.py`) are
fetched from tags v0.2.20 and v0.2.22, unchanged. `fetch_deep.py` prints whether each SHA-256 equals the hash the
pilot printed.

Each child is solved exactly as in the pilot: `job_cncpilot.py --one` adds the parent's 10 literals and the child's
literals to the released encoding as unit clauses. Every model is lifted and checked by the family's two independent
checkers.

| step | what | cap per child | expected |
|---|---|---|---|
| instance check | rebuild V4, K3-h07-s0, A, B; compare vars, clauses and CNF SHA-256 with the pilot | | all equal |
| controls | V4 c29 (SAT), V4 c28 (UNSAT), K3-h07-s0 c12 (SAT), K3-h07-s0 c3 (UNSAT): each re-split by march_cu at depth 4; every child solved | 120 s | SAT parents give a checked child; UNSAT parents are CLOSED |
| parent check | march_cu depth 10 on A and B again; compare the copied literals with the new split | | all match |
| B | all 17 timed-out sub-cubes: each re-split by march_cu at depth 4 (on the instance plus the parent's unit clauses; the simple splitter if march_cu gives no cubes); every child solved | 300 s | the question |
| A (exploratory) | a seeded sample (seed 20261216) of 6 of the 25 A timeouts, same procedure | 300 s | no verdict |

Machine: sealed python:3.12 container pinned to the Blade (same CPU as the pilot), 6 CPUs, 3 GB, 6 workers. No child
starts after 300 minutes. Children the budget never starts are `not_run`.

## 3. Frozen rules (`cncdeep.parent_state`, `cncdeep.deep_summary`)

**Parent state.** Checked in this order:

1. BUG if a model fails a check.
2. FOUND if any child gives a checked circuit.
3. ERROR if a child failed.
4. UNFINISHED if a child was not run.
5. CLOSED if every child is UNSAT.
6. OPEN otherwise (some child timed out).

**Parent cost.** The sum of its children's times (a timeout counts as 300 s), plus march_cu's time.

**Projection for the whole B cube**, with the pilot's numbers (874 sub-cubes, 40 sampled, 1,274.04 s for the 23
answered, 17 timeouts):

  projected = 874 / 40 x (1,274.04 + 17 x mean parent cost)

It is a lower bound unless every parent is CLOSED. With a mean parent cost of exactly 300 s it gives back the pilot's
139,272.8 s; a unit test checks this.

**Target verdict.** Checked in this order:

1. BUG.
2. FOUND.
3. ERROR.
4. INCOMPLETE if any parent is UNFINISHED.
5. FEASIBLE if all parents are CLOSED and the projection is at most 500,000 CPU s; SLOW if all are CLOSED and it is
   larger.
6. DEEPER2 if at least half the parents are CLOSED.
7. HARD2 otherwise.

**Controls.** CONTROL_OK if both SAT parents are FOUND and both UNSAT parents are CLOSED. A mismatched instance hash
counts as a failed control.

## 4. Predictions (frozen now)

| id | statement | p |
|---|---|---|
| D0 | tests pass, all four instance hashes equal the pilot's, control = CONTROL_OK, no bug | 0.78 |
| D1 | march_cu (not the simple splitter) splits all 17 B parents | 0.85 |
| D2 | at least one of the 17 B parents is CLOSED | 0.80 |
| D3 | at least 9 of the 17 are CLOSED (verdict DEEPER2 or better) | 0.40 |
| D4 | all 17 are CLOSED | 0.08 |
| D5 | B is FEASIBLE | 0.04 |
| D6 | a circuit is found in A or B | 0.01 |
| D7 | (exploratory A) at least one of the 6 A parents is CLOSED | 0.40 |
| D8 | no budget stop: every child is started | 0.80 |
| D9 | the parent check matches all copied literals (17 of 17 for B, 6 of 6 for A) | 0.85 |

**Why these numbers.** In the pilot the answered sub-cubes needed anywhere from 1 s to 230 s, and the 17 timeouts
are, by selection, the hard tail. A child covers about 1/16 of its parent. In cube and conquer a child usually solves
in well under 1/16 of the parent's time, but not always. A parent whose own time is a few thousand seconds should
close; one needing 10^4 s or more probably will not. We expect closures to split roughly by march_cu's first decision,
as in the pilot (-757 easy, +757 hard).

**How long it should take.** At most 17 x 16 B children and 6 x 16 A children, each capped at 300 s, on 6 workers: in
the worst case about 3.8 h for B and 1.3 h for A. The 300-minute budget may cut A short; that is allowed.

## 5. What each outcome leads to

- **FEASIBLE or SLOW:** pre-register a full cube-and-conquer run of B-h00-s0 (all 874 sub-cubes, re-splitting
  timeouts), in jobs under 6 h across the Blade, Dell, Tango and Inspiron, and keep proof files (LRAT) for a sample.
  Only then the other 23 Case B cubes.
- **DEEPER2:** before any long run, measure a recursive version (re-split every child that times out, up to 2 more
  levels) on a few parents.
- **HARD2:** cube and conquer on this encoding is out of reach for MV2's machines. Stop SAT work on Case B; only new
  restrictions (the pair lemma P12 if tpair-v1 gives size(T) = 12, symmetry breaking, Boyar-Peralta AND-count bounds)
  can shrink it.
- **FOUND:** hand-check all 64 rows, run a second independent checker, search prior art, grade and write up.
  A 14-gate SUM_6 circuit would beat the best published 16.
- **A failed control or BUG:** fix under a new job name; nothing is claimed.

A timeout is not a result. A CLOSED parent is a set of CaDiCaL UNSAT answers without proof files, and it never makes a
family empty in this job.

## 6. Prior art (checked 2026-12-16)

On the size of SUM_6: there is no published value or lower bound above MV2's 14. arXiv:2102.12579 gives a 16-gate
circuit and SUM_5 = 11. The new table in github.com/alexanderskulikov/boolean-circuits (read 2026-12-16) lists SUM_6
over all binary gates as 16 and SUM_7 as 19, both as upper bounds, not as proven optimal. Issue 13 of
alexanderskulikov/circuit_improvement (latest comment 2026-12-09) covers only single-output six-input symmetric
functions. Cube and conquer itself is standard (Heule, Kullmann, Wieringa and Biere, HVC 2011, which
introduced it; Heule's later work used it on the Boolean Pythagorean triples problem and on Schur number five). What
is new here is only the measurement on these two families.
