# Plan (pre-registered): job caseb-v1, the Case B family of 14-gate SUM_6 circuits

2026-12-10. Written by AI agents working in MV2's name (MV2, Munim, Inc.) before the job ran.
Apache-2.0 (code) / CC BY 4.0 (text). No human expert has checked this plan.

## 1. Question

SUM_6, the binary count of six bits, needs between 14 and 16 two-input gates. A 14-gate circuit must
have one of two shapes ([THEORY-SUM6-CASEB-2026-12-10.md](THEORY-SUM6-CASEB-2026-12-10.md)):
- Case A, the family U2 of jobs sum6-ub-v1 (timed out at 6 h) and sum6-ub-long-v1 (running, 44 h);
- Case B, where one input x feeds an AND-type gate g and an XOR-type gate g', and g feeds one gate h.

**This job asks whether the Case B family CaseB(5,12) has a member.**

- A member is a 14-gate circuit for SUM_6. The best published circuit has 16 gates (arXiv:2102.12579),
  so that would be the first improvement of the upper bound, and with our lower bound it would give
  size(SUM_6) = 14 exactly.
- An empty family does not settle SUM_6. It removes one of the two shapes, and by Corollary 6.1 of the
  theory file it forces every 14-gate circuit to have only XOR gates on its inputs, which restricts the
  remaining family U2.

## 2. What runs

Code: `casebcore.py` (encoder, lift, checks), `job_caseb.py` (steps, independent checker, verdict
rules), `test_casebcore.py`, `test_caseb.py`, as committed to this repository together with this plan.
The job prints the SHA-256 of the four files it ran (line `CODE ...`, and `code_sha256` in its results
file), so the run can be tied to the committed files.

Each step builds CaseB(n, k, m): a k-gate circuit D on n inputs that computes 1 + count as it is and the
plain count when one operand of one gate h is replaced by a constant and the edges leaving at most one
signal are complemented. A model lifts to a circuit of at most k + 2 gates for the count of n + 1 bits;
every lifted circuit is checked on all rows by `casebcore.computes_offset` and by
`job_caseb.check_circuit`, which share no code.

| step | instance | expected | why | limit |
|---|---|---|---|---|
| T1 | CaseB(2,2,2) | UNSAT | SUM_3 needs 5 gates | 900 s |
| T2 | CaseB(2,3,2) | SAT | the full adder has this shape | 900 s |
| T3 | CaseB(3,6,3) | UNSAT | SUM_4 needs 9 gates | 900 s |
| T4 | CaseB(4,10,3) | SAT | "full adder, full adder, half adder" (12-gate SUM_5) has this shape | 6,000 s |
| T5 | CaseB(4,9,3) | UNSAT | phase 1 would be a SUM_4 circuit of 8 gates | 6,000 s |
| M | CaseB(5,12,3) with leaf_xor and leaf_fanout = 2 | unknown | the question | 33,000 s per solver |

T1-T5 run with CaDiCaL 1.9.5 (PySAT `cadical195`). M runs with `cadical195` and `glucose4` in parallel.
The leaf restrictions of M are Corollary L of the theory file; the controls run without them, because
they are valid only when phase 1 is an optimal circuit.

Machine: a sealed container (python:3.12, `pip install python-sat`), 2 CPUs, 2 GB, 720 minutes, on
whichever of MV2's machines has room. If the sealed queue has not started it by the time the Inspiron
is free, the same files run there instead, started only after the unit tests pass; the grade will say
which machine ran it.

## 3. Verdict rules (in `job_caseb.verdicts`, frozen)

- `bug = BUG_UNVERIFIED_CIRCUIT` if any model fails any of the three checks.
- `control`: `CONTROL_OK` if T1, T3, T5 are UNSAT and T2, T4 give verified circuits;
  `CONTROL_FAILED_<steps>` if a control gives the opposite answer; `CONTROL_INCONCLUSIVE_<steps>` if a
  control timed out or errored and none failed.
- `caseb`:
  - `SUM6_LE_14`: a verified 14-gate lifted circuit from M.
  - `CONFLICT_SUM6_LE_13`: a verified lifted circuit with 13 or fewer gates (it would contradict
    SUM_6 >= 14; treat as a bug in the checkers or in the lower bound until explained).
  - `CONFLICT_SOLVERS_DISAGREE`: one solver SAT (verified), the other UNSAT.
  - `CASEB_EMPTY`: some solver says UNSAT, none says SAT, and `control = CONTROL_OK`.
  - `CASEB_EMPTY_BUT_CONTROLS_NOT_OK`: the same without clean controls; counts as not answered.
  - `CASEB_OPEN`: otherwise (timeouts or errors).

## 4. Predictions (frozen now)

| id | statement | probability |
|---|---|---|
| Q0 | T1-T4 all give the expected answer | 0.88 |
| Q1 | T5 is UNSAT within its 6,000 s | 0.60 |
| Q2 | no `bug` and no `CONFLICT` verdict | 0.95 |
| Q3 | M ends with an answer (SAT or UNSAT) from at least one solver within the limit | 0.35 |
| Q4 | `caseb = SUM6_LE_14` | 0.03 |
| Q5 | `caseb = CASEB_EMPTY` | 0.25 |
| Q6 | both M runs time out | 0.60 |

Why these numbers. The code is new and was written without being able to run it, so Q0 is not near 1;
a failure of the unit tests before the job starts counts as Q0 not held. T5 is about the size of the
instance behind SUM_6 >= 14, which took 13 to 70 minutes. M has 12 gates on 5 inputs, the size at which
U2 has always timed out, but far more restrictions (one flip source instead of two, XOR-only inputs with
at most two readers), so we give it about one chance in three of finishing. We think a 14-gate SUM_6
circuit of this shape is unlikely: phase 1 must be an optimal SUM_5 circuit plus a single re-used gate,
which leaves little freedom, and a first hand probe (THEORY-SUM6-EQ14-DRAFT.md) found nothing. That
probe covered a tiny part of the family, so Q4 is small but not zero.

## 5. What each outcome leads to

- `SUM6_LE_14`: hand-check the circuit on all 64 rows by symmetry classes, search for prior art, then
  grade and write it up. It would settle size(SUM_6) = 14 given the lower bound's hand lemmas.
- `CASEB_EMPTY`: provisional. Next: an LRAT proof checked by cake_lpr, a second encoder, an AI review of
  Theorem B, Lemma L and Proposition 4.2, then the restricted Case A job of Section 6 of the theory file.
- `CASEB_OPEN`: nothing is claimed. Next: cube-and-conquer on h's position and operand, or a reduction to
  four inputs.
- A failed control or a `bug`: fix the code under a new job name and re-run; nothing is claimed from M.

A timeout is not a result in either direction. Machine failure rule: if the container is killed or M
runs for less than 8 hours without an answer for a reason other than its own limit, the job is re-run
under a new name and this plan's predictions carry over unchanged.

## 6. Prior art (checked 2026-12-10)

Web searches for an exact size or lower bound of SUM_6, and for exact multi-output sizes of bit
counting, found no result beyond arXiv:2102.12579 (SUM_5 = 11, a 16-gate SUM_6) and this repository.
New since the last check: IACR ePrint 2026/3158 (exact AND-gate counts for multi-operand addition; a
different measure, total gates are not treated) and further six-input single-output circuits in
circuit_improvement issue 13. Neither gives a SUM_6 bound.
