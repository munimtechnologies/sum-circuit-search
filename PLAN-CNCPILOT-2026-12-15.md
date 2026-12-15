# Plan (pre-registered): job cncpilot-v1, can cube and conquer close the open 14-gate SUM_6 cubes?

2026-12-15. Written by AI agents working in MV2's name (MV2, Munim, Inc.) before the job ran. The code
was written and traced by hand without being run (the agents that wrote it have no shell). Apache-2.0
(code) / CC BY 4.0 (text). No human expert has checked this.

## 1. Why this job

SUM_6, the binary count of six bits, needs 14 to 16 two-input gates. A 14-gate circuit lies in one of two
encoded families: the restricted Case A family U2* (13 cubes still open) or the Case B family CaseBX
(24 cubes, all open). Plain CaDiCaL has now failed on every open cube of both:

- U2*: 8 cubes ran 18,000 s each on the Blade without an answer (GRADE-U2STAR2-2026-12-14.md);
- Case B, uncubed: 172,800 s per solver on the Inspiron, about 30,000 s in Blade time
  (GRADE-CASEB-R1-2026-12-15.md);
- Case B, 24 cubes: 10,800 s each on the Inspiron, none answered (GRADE-CASEBCUBE-2026-12-15.md).

More of the same will not finish. The standard next tool for hard combinatorial SAT instances is cube
and conquer (Heule, Kullmann, Wieringa and Biere, "Cube and conquer", HVC 2011): a lookahead solver
(march_cu) splits an instance into many small cubes, and a CDCL solver closes each one. **This job
measures whether that works here and what it would cost.** It does not try to settle anything: it
solves a seeded random sample of sub-cubes of ONE open cube of each family and projects the total.

## 2. What runs

Code: `cncpilot.py` (standard library: DIMACS, cube files, sample, interval, verdicts),
`job_cncpilot.py`, `test_cncpilot.py`, `fetch_code.py`, `build_march.py`. The encoders and both
independent checkers are the released files of tag v0.2.20 (`extcore.py`, `job_sum6ub.py`,
`u2star.py`, `job_u2star.py`, `u2star2.py`, `job_u2star2.py`, `casebcore.py`, `job_caseb.py`,
`casebcube.py`, `job_casebcube.py`), unchanged; the job only adds each sub-cube's literals as unit
clauses. march_cu is built from github.com/marijnheule/CnC (commit printed in the log). If it cannot
be built, a simple splitter (the 8 most frequent free variables, 256 cubes) is used and the verdict
says so.

| step | instance | how | expected |
|---|---|---|---|
| V3 | U2Star2(3,6,3) | march_cu depth 5, every sub-cube, 120 s each | all UNSAT (SUM_4 needs 9 gates) |
| V4 | U2Star2(4,9,3) | same | at least one sub-cube SAT and checked |
| K2-h03-s0 | Case B (3,6,3), cube h=3 slot 0 | same | all UNSAT |
| K3-h07-s0 | CaseBX(4,10,3), cube h=7 slot 0 | same | at least one SAT and checked |
| A | U2* cube f00-m000 of U2Star2(5,12,3) | march_cu depth 10 (1,500 s cap), else depth 8 (900 s), else simple; 40 sub-cubes sampled with seed 20261215, 300 s each | the question |
| B | CaseBX(5,12,3) cube h=0 slot 0, leaf_xor, leaf_fanout 2, three extras | same | the question |

Machine: sealed python:3.12 container on the Blade, 4 CPUs, 2 GB, 4 workers. CaDiCaL 1.9.5 (PySAT
`cadical195`). A and B are the first cube of each family in the order the earlier jobs used; neither
was picked for being easy or hard.

## 3. Verdict rules (in `cncpilot.summarize` and `job_cncpilot.main`, frozen)

Per target, with N sub-cubes, a sample of k, and each sampled sub-cube's solver seconds (a timeout
counts as the full 300 s):
- `BUG` if a model fails a check; `FOUND` if a sampled sub-cube gives a checked circuit;
  `ERROR` if a child failed;
- `FEASIBLE` if all k are answered and N x (mean seconds) <= 500,000 CPU seconds;
- `SLOW` if all k are answered and the projection is larger;
- `DEEPER` if at least half are answered; `HARD` otherwise.

500,000 CPU seconds per cube is what MV2's machines (about 16 free cores) can give each of the 37 open
cubes in roughly two weeks. Controls: `CONTROL_OK` if V3 and K2 are all UNSAT and V4 and K3 each give a
checked circuit; otherwise `CONTROL_FAILED_...` or `CONTROL_INCONCLUSIVE_...`.

## 4. Predictions (frozen now)

| id | statement | probability |
|---|---|---|
| R0 | march_cu builds and splits both targets (cuber `march_cu` for A and B) | 0.65 |
| R1 | the unit tests pass on first run, `control = CONTROL_OK` and no `bug` | 0.80 |
| R2 | A is `FEASIBLE` | 0.12 |
| R3 | B is `FEASIBLE` | 0.12 |
| R4 | at least one of A and B is `HARD` | 0.55 |
| R5 | a circuit is found (`FOUND`) | 0.01 |
| R6 | for A, march_cu finishes at depth 10 within its 1,500 s cap | 0.60 |

Why these numbers. The code has never run, and march_cu is old C built with a new compiler, so R0 and
R1 are well below 1. A whole open cube has resisted 5 hours of CaDiCaL; a depth-10 split has at most
1,024 sub-cubes, so even a perfectly balanced split with no overhead would average more than
18,000/1,024 = 18 s per sub-cube, and the true total for the cube is unknown and may be far larger. We expect most sampled sub-cubes still to time out at 300 s.

## 5. What each outcome leads to

- `FEASIBLE` (either target): pre-register the full cube-and-conquer run for that family, in jobs of at
  most 6 hours across the Blade, Dell, Tango and Inspiron, with DRAT/LRAT proofs for a later check.
- `SLOW`: the projection in CPU-days decides; beyond about 60 CPU-days, first look for symmetry
  breaking or new restrictions.
- `DEEPER`: re-split the sampled sub-cubes that timed out, 4 levels deeper, and measure again.
- `HARD`: cube and conquer at this depth does not help; go back to theory (new provable restrictions)
  and encodings.
- `FOUND`: hand-check all 64 rows by symmetry classes, prior-art search, grade, write up.
- A failed control or `BUG`: fix under a new job name; nothing is claimed.

A timeout is not a result, and UNSAT sub-cubes never make a family empty in this job: only a sample is
solved. If the run is stopped from outside, the answered sub-cubes still count for the measurement.

## 6. Prior art (checked 2026-12-15)

Size of SUM_6: no published value or lower bound above MV2's 14 (searches for "SUM_6" / "six-bit
counter" circuit size and lower bounds; arXiv:2102.12579 gives a 16-gate circuit and SUM_5 = 11).
Cube and conquer is standard and not new here (Heule et al. 2011; used for the Boolean Pythagorean triples
problem and Schur number five); what is new is only the measurement on these two
families.
