# Plan: job pcutfix-v1. Can the regions that pcut-v1 left open be closed?

2026-12-30 (written before the job runs). MV2, Munim, Inc. (mv2@munimtech.com). Made by AI agents working in
MV2's name. Apache-2.0 (code) / CC BY 4.0 (text). **No human expert has checked this plan or the lemmas it uses.**

## Why

MV2's order: "Grade pcut-v1 against its frozen predictions now. If it closes every open search region, pre-reg
and run the certified two-encoder proof; if not, co-author a fix." The grade (`GRADE-PCUT-2026-12-30.md`): verdict
PCUT_STRONG, mean Brier 0.089. Case B closed 13 of 17 parents (baseline 9) and Case A closed 2 of 6. It did **not**
close every region: 46 child sub-cubes ("cubes") timed out at 300 s, 17 in Case B (parents 650, 670, 730, 824)
and 29 in Case A (68, 281, 289, 335). So no certified run is pre-registered. This plan is the proposed fix.

## The fix: two changes, measured separately

1. **Split deeper (stage X).** Each open cube is split 4 more levels by march_cu under base + P (pcut-v1's
   clauses, unchanged), and every grandchild is solved under base + P with the same 300 s cap. This tests whether
   the open cubes are just too big for one 300 s solve.
2. **Wider rules (stage E).** Every grandchild that times out in stage X is solved again, with the same literals,
   under base + P-E: rules P1-P5 applied to every gate on two inputs with f(0,0) = f(1,1), not only XOR-type gates.
   That adds the four "x AND NOT y" types and, in Case B, the bypass gate of the lift (Corollary P12-E,
   `pcutfix/pcut2.py`). P-E passed job pcut2test-v2 (20 of 20 tests). On random circuits the clauses hold
   exactly when an independent checker finds no broken rule. The counting step of the hand lemma was checked by
   machine on 50,032 violations, and a control outside the class failed 14 times, as designed.

Stage X comes first, so a cube that closes there needs only the weaker, already-graded rules P. A future
certified run should assume no more than it needs.

**Why stage E may re-solve only the stage-X timeouts.** Every clause of P is a clause of P-E or is subsumed by
one, over the same variables. `test_pcutfix_enc.test_e_implies_xor` checks this on both real instances. So every
model of base + P-E is a model of base + P. pcut-v1's UNSAT children stay UNSAT under P-E. And march_cu's cubes
made under base + P cover every model of base + P-E, so a cube is closed under P-E when every grandchild is UNSAT
in stage X or stage E.

## What runs (sealed container, Dell, 4 CPUs, 2.5 GB)

- The job waits up to 240 minutes for this plan to appear on main with the same SHA-256. **If it never appears
  (MV2 declines the commit), the job stops with status NOT_APPROVED and solves nothing.** If it appears, the job
  fetches `pcutfix/pcut2.py`, `indep_check2.py`, `lemma_p_check.py`, `test_lemma_p.py` and `test_pcut2.py` from
  main, records their SHA-256, and runs `test_lemma_p`, `test_pcut2` and `test_pcutfix_enc`. Any failure stops
  the job (TESTS_FAILED).
- The base CNFs must match cncdeep-v1's hashes, and the P clauses must hash to pcut-v1's p_sha256 (B 0ee2a7b5...,
  A f48355d9...). Otherwise that family stops (CNF_MISMATCH).
- **Transcription check:** each open parent is re-split exactly as pcut-v1 split it. Each cube in
  `open_cubes.json` (copied by hand from pcut-v1's output) must appear among the new splits, with the same number
  of children. The result is reported as `recheck=ok|unverified`.
- **Controls without P:** cncdeep-v1's V4 c29 (SAT) and V4 c28 (UNSAT), depth 4, 120 s cap.
- **Case B (frozen verdict), then Case A (exploratory):** stage X, then stage E. Budget 720 minutes after the
  tests. Results are cached in the kept volume, so a re-filed version resumes. Every model is lifted and checked on
  all 64 rows by the family's two checkers and by `indep_check2.check_sum`.

## Verdict rules (frozen)

- Grandchild: CLOSED_X (UNSAT in stage X), CLOSED_E (timeout in X, UNSAT in E), OPEN (timeout in both),
  UNFINISHED (never run in time), FOUND (a verified circuit), BUG (sat_BAD, a lifted circuit failing
  check_sum, or a circuit found with P or P-E that breaks those rules), ERROR.
- Cube or parent, in order: BUG, FOUND, ERROR, UNFINISHED; CLOSED_X if all CLOSED_X; CLOSED_E if all closed; else OPEN.
- Family verdict, in order: BUG; FOUND; INCOMPLETE (budget stop, or any cube UNFINISHED/ERROR);
  FIX_CLOSES_ALL_X (every cube CLOSED_X); FIX_CLOSES_ALL_E (every cube closed, some only in E); FIX_PARTIAL
  (at least one closed); FIX_NONE.
- `sum6=SUM6_LE_14_FOUND` if any circuit found with P or P-E passes all three checkers. That alone would prove
  size(SUM_6) <= 14, and with the certified lower bound, exactly 14.

## Frozen predictions

| id | prediction | p |
|---|---|---|
| F1 | control=CONTROL_OK | 0.93 |
| F2 | no BUG | 0.95 |
| F3 | no 14-gate SUM_6 circuit is found | 0.97 |
| F4 | at least 9 of the 17 Case B cubes close (X or E) | 0.55 |
| F5 | all 17 Case B cubes close (FIX_CLOSES_ALL_X or _E) | 0.25 |
| F6 | stage E closes at least one Case B grandchild that stage X left open | 0.60 |
| F7 | at least 1 of the 4 open Case B parents closes completely | 0.55 |
| F8 | at least 10 of the 29 Case A cubes close | 0.35 |
| F9 | plan_public=True | 0.85 |
| F10 | the in-job tests pass (no TESTS_FAILED) | 0.88 |

Grading: Brier score per prediction, mean reported, applied by hand from the CUBE, PARENT, SUMMARY and VERDICT
lines. For an INCOMPLETE family, a prediction is graded only where the counts already settle it (for example, 9
cubes closed settles F4); otherwise it is "unresolved", not false. If the job stops before the solves
(NOT_APPROVED, FETCH_FAILED, TESTS_FAILED), only F9 and F10 are graded.

## What each outcome leads to (MV2 decides each step)

- **FOUND:** file the circuit (netlist and all-row check) as the proof that 14 gates are enough.
- **Both families close every cube:** all 23 measured parents are then closed. That still covers only the
  sample. The certified proof of size(SUM_6) >= 15 must cover every cube of both families. So the next step is a
  cost projection on the whole of cube B-h00-s0 (874 depth-10 cubes) and a seeded sample of Case A, with the
  rules and depth that worked here. Then the pre-registered certified run: CaDiCaL LRAT proofs checked by
  cake_lpr under two independently written encoders, as in tcert-v1, with the P (or P-E) clauses written into
  each encoder separately. Its claim would be ">= 15, given Corollary P12 (or P12-E)", and the hand lemmas would
  still need a human reviewer.
- **FIX_PARTIAL:** look at what stays open. Next would be rule Q1 (AND/OR gates on two inputs; at most one more
  gate may vanish), once its counting step is checked by machine, or a deeper split.
- **FIX_NONE:** the rules have reached their limit on these cubes. Report it as a negative result.

## Limits

UNSAT answers here come without proof files, so nothing in this job proves a family empty. Corollaries P12 and
P12-E rest on hand lemmas reviewed only by AI agents. A wrong lemma could wrongly remove a real 14-gate circuit.
The tests check the clauses against the rules, not the rules themselves. The 46 cubes come from a sample of the
search (23 parents), not from all of it. The Dell's CPUs are older than the Blade's, so costs are not directly
comparable with pcut-v1's.
