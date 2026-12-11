# Plan (pre-registered): job casebcube-v1, Case B of a 14-gate SUM_6 circuit in 24 cubes

2026-12-11. Written by AI agents working in MV2's name (MV2, Munim, Inc.) before the job ran. The code
was written without being run. Apache-2.0 (code) / CC BY 4.0 (text). No human expert has checked this.

## 1. Question

SUM_6, the binary count of six bits, needs between 14 and 16 two-input gates. A 14-gate circuit has one
of two shapes (THEORY-SUM6-CASEB-2026-12-10.md). **Does the second shape, Case B, exist?** A member is a
14-gate circuit for SUM_6, the first improvement on the 16-gate circuit of arXiv:2102.12579, and with
our lower bound it gives size(SUM_6) = 14. An empty family removes one of the two shapes and restricts
the other (Corollary 6.1); it does not settle SUM_6.

Job caseb-v1 asked this as one instance and was stopped after 5 hours without an answer
(GRADE-CASEB-2026-12-11.md); its re-run caseb-r1 is separate. This job attacks the same family in two
new ways:
- three more restrictions, Proposition 4.3 of THEORY-SUM6-CASEB-ADDENDUM-2026-12-11.md (`h_literal`,
  `c_fanout`, `input_bypass_zero`);
- 24 cubes: which of the 12 gates is h, and which of its two operands is bypassed. The cubes partition
  the family.

## 2. What runs

Code: `casebcube.py` (class CaseBX: casebcore.CaseB plus the three restrictions and the cubes),
`job_casebcube.py`, `test_casebcube.py`, and the unchanged `casebcore.py` and `job_caseb.py` of release
v0.2.15 (the tests pin their SHA-256). The job prints the SHA-256 of all five files (`CODE ...`).

| step | instance | expected | why |
|---|---|---|---|
| K1 | the 6 cubes of CaseBX(2,3,2), three restrictions on | cubes (h=2, slot 0) and (h=2, slot 1) SAT, every cube answered | the full adder, in both gate orders, satisfies all three restrictions (checked by hand) |
| K2 | the 12 cubes of CaseB(3,6,3), restrictions off | all UNSAT | SUM_4 needs 9 gates; the uncubed instance was UNSAT in caseb-v1 (T3) |
| K3 | cube (h=7, slot 0) of CaseBX(4,10,3), restrictions on | SAT | "full adder, full adder, half adder" (W410) lies in this cube and satisfies all three |
| M | the 24 cubes of CaseBX(5,12,3) with leaf_xor, leaf_fanout = 2 and the three restrictions | unknown | the question |

Solver: CaDiCaL 1.9.5 (PySAT `cadical195`), one process per cube. Limits: K1 300 s, K2 600 s, K3
3,000 s per cube. M: pass 1 gives every cube 1,200 s; pass 2 gives each cube that timed out 10,800 s.
Every model is lifted and checked on all rows by two evaluators that share no code, and must lie in
its cube.

Machines. The same files run twice, because the sealed queue stopped the last job early:
- sealed container (python:3.12, `pip install python-sat`, 4 CPUs, 2 GB, 4 workers);
- MV2's Inspiron (2 workers, started only if the unit tests pass there).
The solver is deterministic, so the two runs must agree on every cube both answer. A cube counts as
closed if either run answers it; one run saying SAT and the other UNSAT for the same cube is a
CONFLICT. The Inspiron is several times slower, so it will close fewer cubes within the same limits.

## 3. Verdict rules (in `job_casebcube.verdicts`, frozen)

- `bug = BUG_UNVERIFIED_CIRCUIT` if any model fails a check or lies outside its cube.
- `control = CONTROL_OK` if K1, K2 and K3 hold as in the table; `CONTROL_FAILED_<steps>` on an opposite
  answer; `CONTROL_INCONCLUSIVE_<steps>` on a timeout or error.
- `caseb`: `SUM6_LE_14` (a verified 14-gate lifted circuit); `CONFLICT_SUM6_LE_13` (13 gates or fewer);
  `CONFLICT_SAME_CUBE`; `CASEB_EMPTY_BY_CUBES` (all 24 cubes UNSAT and the controls OK);
  `CASEB_EMPTY_BUT_CONTROLS_NOT_OK`; otherwise `CASEB_OPEN`, with the number of closed cubes and the
  list of open ones.

## 4. Predictions (frozen now; graded on the union of the two runs)

| id | statement | probability |
|---|---|---|
| P0 | the unit tests pass on first run and `control = CONTROL_OK` | 0.78 |
| P1 | no `bug` and no `CONFLICT` | 0.95 |
| P2 | at least 12 of the 24 main cubes are answered | 0.45 |
| P3 | no main cube is answered | 0.20 |
| P4 | `caseb = SUM6_LE_14` | 0.03 |
| P5 | `caseb = CASEB_EMPTY_BY_CUBES` | 0.18 |

Why these numbers. The code is new and unrun, so P0 is well below 1. We do not know how hard the cubes
are: the uncubed instance without the new restrictions gave no answer in 5 hours, and the 12-gate core
of the other family has always timed out, but fixing h collapses the phase-1 tables of the other 11
gates and `h_literal` removes the branch that hides a proof of SUM_5 >= 11. Cubes with h among the
first gates should be the easy ones. We still think a 14-gate circuit of this shape is unlikely.

## 5. What each outcome leads to

- `SUM6_LE_14`: hand-check the circuit on all 64 rows by symmetry classes, prior-art search, grade,
  write up.
- `CASEB_EMPTY_BY_CUBES`: provisional and not announced as a result. Next: LRAT proofs checked by
  cake_lpr for every cube, a second encoder, an independent review of Theorem B, Lemma L and
  Propositions 4.2 and 4.3, then the restricted Case A job.
- `CASEB_OPEN`: the closed cubes are reported as partial progress; the open cubes are split further
  (the constant c0, the flip source, h's operands).
- A failed control or a `bug`: fix under a new job name; nothing is claimed from M.

A timeout is not a result. If a run is stopped from outside, whatever cubes it answered still count
(each answer is written to the results file as it arrives), and the unanswered cubes are re-run under
a new name.

## 6. Prior art (checked 2026-12-11)

Web searches for an exact size or a lower bound above 13 for SUM_6, and for new exact multi-output
sizes of bit counting, found nothing beyond arXiv:2102.12579 (SUM_5 = 11, a 16-gate SUM_6), this
repository, IACR ePrint 2026/3158 (AND-gate counts only) and circuit_improvement issue 13
(single-output six-input functions).
