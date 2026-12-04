# Grade: search 4 (sstar-stage-search-v1) and the hand-built layers (sstar-hand-layers-v1)

Part of [sum-circuit-search](README.md), by MV2 of Munim, Inc. (mv2@munimtech.com).
Made with AI agents working in MV2's name; no human has checked this yet.
Licence: Apache-2.0. Graded 2026-12-04 (~13:40 UTC) against the plans frozen on
2026-11-17: [SEARCH4.md](SEARCH4.md) (~19:20 UTC) and
[SEARCH4-ADDENDUM.md](SEARCH4-ADDENDUM.md) (~20:00 UTC, before the job started),
with the hand constructions in [THEORY-SSTAR.md](THEORY-SSTAR.md).

## The runs

| job | host | started (UTC) | minutes | result files |
|---|---|---|---|---|
| sstar-stage-search-v1 | Blade, 2 CPU, 2 GB | 2026-12-02 22:37 | 307.4 (job), 311.8 (container) | `results/sstar-stage-search-v1/` |
| sstar-hand-layers-v1 | Dell, 1 CPU, 1 GB | 2026-12-03 00:36 | 1.8 (verify step) | `results/sstar-hand-layers-v1/` |

Both exited 0; unit tests passed in both. The raw `results.json`, `progress.jsonl`,
`stdout.txt` and `summary.json` are copied unchanged next to this file. The code
that ran is `job_stage.py` + `stagecore.py` and `verify_layers.py` in this
repository.

## The table: exact layer costs for all 81 pairs of 2-wire carry codes

Rows are the input code, columns the output code, in search 4's order. A number is
the exact minimum (a circuit of that size was found and re-checked on every row,
and every smaller size was UNSAT). `>=8` means sizes up to 7 were UNSAT and the
size-8 step timed out (900 s). From `results.json` `matrix`, checked line by line
against `progress.jsonl`.

| from \ to | J0 | A1 | A0 | J1 | J2 | U0 | U1 | A2 | U2 |
|---|---|---|---|---|---|---|---|---|---|
| **J0** | 8 | 6 | 8 | 7 | 8 | 8 | 8 | 8 | 8 |
| **A1** | >=8 | 7 | >=8 | 8 | 9 | 9 | 9 | 9 | 9 |
| **A0** | 9 | 7 | >=8 | 8 | 9 | 9 | 9 | 9 | 9 |
| **J1** | 8 | 6 | 8 | 7 | 8 | 8 | 8 | 8 | 8 |
| **J2** | 8 | 6 | 8 | 7 | 8 | 8 | 8 | 8 | 8 |
| **U0** | 7 | 5 | 7 | 6 | 7 | 7 | 7 | 7 | 7 |
| **U1** | 7 | 6 | 7 | 6 | 7 | 7 | 8 | 7 | 7 |
| **A2** | 9 | 7 | 9 | 8 | 9 | 9 | 9 | 9 | 9 |
| **U2** | 7 | 5 | 7 | 6 | 7 | 7 | 7 | 7 | 7 |

78 of 81 entries are exact; 3 (A1->J0, A1->A0, A0->A0) are lower bounds.

## The certificate (built by hand from the table; post-hoc, but fully checkable)

THEORY-SSTAR.md section 1 notes that mu* >= 7 holds if and only if there is a
potential phi with cost(C -> C') >= 7 + phi(C') - phi(C) on all 81 pairs. Reading
phi(C) = 7 - cost(C -> A1) off the A1 column gives a first guess; the U1 -> J1
entry (6) forces phi(U1) = 2 instead of 1, and A1 -> U1 (9) caps it at 2. The
result is

    phi(A0) = phi(A1) = phi(A2) = 0
    phi(J0) = phi(J1) = phi(J2) = 1
    phi(U0) = phi(U1) = phi(U2) = 2

i.e. 0 for "value v on two opposite words", 1 for "value v on two adjacent words",
2 for "one word unused", whatever v is. Every one of the 81 entries satisfies the
inequality; the 3 undecided entries need only what was proved (A1->J0 >= 8,
A1->A0 >= 7, A0->A0 >= 7). The slack cost - (7 + phi(C') - phi(C)) is, in rows
J0, J1, J2, U0, U2 and A2, exactly

| to | J0 | A1 | A0 | J1 | J2 | U0 | U1 | A2 | U2 |
|---|---|---|---|---|---|---|---|---|---|
| slack | 1 | 0 | 2 | 0 | 1 | 0 | 0 | 2 | 0 |

Rows A1 and A0 match it wherever the entry is decided (their undecided entries
have slack >= 0 or >= 1). Row U1 has one more on A1 and on U1. The whole
check is in `results/sstar-potential-certificate-2026-12-04.json` and can be redone
by `python check_sstar_potential.py`, which reads the raw `results.json`.

**Consequence (Theorem L of THEORY-SSTAR.md with this phi).** Summing the
inequality along any sequence of carry codes C_0, ..., C_L telescopes:

    gates in L layers >= 7L + phi(C_L) - phi(C_0) >= 7L - 2.

For s* with k weights above weight 0 (n = 2k + 4 inputs), layer 0 reads x_0, y_0
and the bits a, b as a carry in code A1 (phi = 0), so a layered circuit has
k + 1 layers starting from A1 and needs at least 7(k + 1) = 3.5n - 7 gates.
GKL's construction, and every chain of the nine hand-built layers, has
7(k + 1) + 2 = 3.5n - 5. **So within layered circuits that pass the carry on two
wires, nothing beats GKL's 3.5n on s* by more than 2 gates.** This rests on the
solver's UNSAT answers (78 exact entries and the 3 bounds), which have no proof
certificate yet; job `sstar-cert-v1` ([PLAN-SSTARCERT-2026-12-04.md](PLAN-SSTARCERT-2026-12-04.md))
checks every one with LRAT proofs and cake_lpr.

## Grades, SEARCH4.md (quoted verbatim, then graded)

**C1.** "The SAT ladder finds the full adder at its known minimum of 5 (nothing of
size <= 4). Hand-built circuits pass on every row ... Whole s* circuits built from
them, with L = 1..4 layers after layer 0, are correct on every input and have
exactly 7L + 9 gates. If C1 fails, the run is void."
**HELD.** `c1_full_adder_min` 5; all five explicit circuits ok; composites L = 1..4:
sizes 16, 23, 30, 37 = 7L + 9, all correct. The run is valid.

**P1 (75%).** "mu* = 7: no layered circuit with 2-wire carries beats 3.5n on s*,
and the proved lower bound also equals 7."
**HELD.** `p1_mu_star` "7", `p1_mu_star_lower_bound` "7" (the lower bound uses
(largest size ruled out) + 1 for the 3 undecided entries). The job's flag
`p1_mu_star_is_7` is null only because the matrix is not complete; the lower bound
7 and the cycle A1 -> A1 (7) pin mu* = 7. The hand potential above confirms it
independently of Karp's algorithm.

**P2 (80%).** "cost(J1 -> J1) = 7 and cost(A1 -> A1) = 7 exactly."
**HELD.** Both 7, decided (none <= 6).

**P3 (80%).** "No 3-wire code has a same-code layer with <= 6 gates."
**HELD.** 1,260 classes of 3-wire codes (46,620 tables), all 1,260 decided, none
with a layer of <= 6 gates (`p3_found_le_6` 0).

**P4 (85%).** "No 2-layer block with <= 13 gates is found."
**HELD** (`p4_found` 0). **Separately (50%), "at least 5 of the 9 codes are decided
within the time limit": FAILED.** 0 of 9 decided; every code timed out at about
2,000 s with no circuit up to size 8 (A1, J1) or 9 (the other 7). Two-layer blocks
that mix weights i and i+1 stay open between 9-10 and 14 gates.

**P5 (60%).** "The smallest entry of the whole 9 x 9 matrix is 7."
**FAILED,** as SEARCH4-ADDENDUM.md said before the run: `p5_min_entry` 5
(U0 -> A1 and U2 -> A1).

## Grade, SEARCH4-ADDENDUM.md

**H1 (55%).** "Search 4's exact table has, for these three classes, [A1: 7 8 9;
J1: 6 7 8; U0: 5 6 7] with every one of the nine entries decided (not a timeout).
In other words, all nine hand-built layers are optimal."
**HELD.** All nine entries are exactly as predicted and all nine decided.

The addendum's certificate note ("On these three codes it must equal (0, 1, 2) up
to a shift ... The other six values come from Bellman-Ford on cost - 7") is
fulfilled by the phi above, which also extends the conjectured conservation law of
THEORY-SSTAR.md from {A1, J1, U0} to all 9 classes as an inequality.

## Grade, sstar-hand-layers-v1 (THEORY-SSTAR.md section 3)

"Every chain of these layers, from (a, b) through L layers to the output, has
exactly 7L + 2 gates ... `verify_layers.py` checks all 363 chains with 1 to 5
layers exhaustively." **HELD.** Each of the nine layers is correct with
7 + phi(out) - phi(in) gates; L = 1..5: 3, 9, 27, 81, 243 chains (363), all
correct, sizes 9, 16, 23, 30, 37. Output: `ALL_OK`.

## Scores

| prediction | p | outcome | Brier |
|---|---|---|---|
| P1 | 0.75 | held | 0.0625 |
| P2 | 0.80 | held | 0.0400 |
| P3 | 0.80 | held | 0.0400 |
| P4 (none <= 13) | 0.85 | held | 0.0225 |
| P4 (>= 5 decided) | 0.50 | failed | 0.2500 |
| P5 | 0.60 | failed | 0.3600 |
| H1 | 0.55 | held | 0.2025 |

Mean Brier over the 7 graded statements: 0.1396 (0.9775 / 7). P5 was known to
fail before the run; without it, 0.1029.

## What this does and does not show

- It is a lower bound for one natural class of circuits, not for s* in general.
  A better circuit would have to carry three or more wires across some cut (no
  3-wire same-code layer of <= 6 gates exists, but 3-wire cycles between
  different codes are untested), or mix weights (the 2-layer blocks, open), or not
  be layered at all.
- The unconditional lower bound for s* is still about 2.5n (two-number addition).
- The UNSAT answers come from one solver run (CaDiCaL 1.9.5 and Glucose 4 via
  PySAT) with no proof certificate yet.
- The potential was found after the results, by hand; it is a certificate that
  anyone can check against the table, not a prediction.
