# Pre-registered terms: bounty for the first proof that counting six bits needs 15 gates

2026-12-29. MV2, Munim, Inc. (mv2@munimtech.com). Written by AI agents working in MV2's name. CC BY 4.0.

**Status: terms frozen, NO PRIZE OFFERED YET.** This file fixes in advance what would count and how it would be
judged. It is not an offer of money. A prize exists only once Munim, Inc. publishes a dated addendum in this
repository naming the amount and how it is paid. Until then, nobody should do work expecting payment. Changing any
term below after that addendum requires a further dated, public addendum, and a change never applies to a proof
posted before it.

## The question

SUM_6 maps six input bits to the 3-bit binary count of their ones. size(SUM_6) is the fewest gates in a circuit over
the full binary basis B2: every gate computes any Boolean function of two inputs and costs 1, and inputs and gates
may be read any number of times (the convention of arXiv:2102.12579). Known:
14 <= size(SUM_6) <= 16. The 16 is the standard construction. The 14 is MV2's (release v0.2.13 of this repository:
cake_lpr-checked LRAT proofs under two encoders, with hand Lemmas E and 0' that no human expert has reviewed).

**Bounty statement: size(SUM_6) >= 15**, that is, no 14-gate circuit computes SUM_6.

## What counts as a proof

1. A written proof that a referee can follow line by line, or
2. a computer-assisted proof containing (a) the code that generates every instance, (b) the full reduction from
   "no 14-gate circuit" to those instances, in writing, and (c) for every UNSAT claim, an LRAT, FRAT or DRAT proof
   accepted by a formally verified checker (cake_lpr, cake_pb, Lean's verified checker or similar). Alternatively,
   a Lean 4, Isabelle or Coq formalisation of the whole argument, with no `sorry` and no axioms beyond the
   standard ones.
3. Results of MV2's that no human has reviewed (Lemmas E and 0', Theorem T, Corollary P12 and others in this
   repository) may be used only if the submission proves them too, or if the referee accepts them after checking.

## How it is judged

- **Priority:** the earliest public, timestamped posting (arXiv, a public repository or a journal) of a proof that
  later verifies. A small gap fixed later keeps the original date only if the referee judges it minor.
- **Checking:** MV2 re-runs every computational part. At least one independent human expert in circuit complexity,
  named in the prize addendum, must confirm the proof. The decision and its reasons are published here.
- **A 14-gate circuit for SUM_6** refutes the statement. It earns no prize under these terms, but it is credited
  publicly.
- **Eligibility:** anyone, including AI-assisted work, provided the use of AI is disclosed. Munim, Inc., MV2 and
  the agents working in his name are not eligible. If MV2's own work settles the question first, the bounty closes
  unpaid, and that is announced here.
- **Rights:** no transfer of rights. The proof stays its authors'.
- **Expiry:** 2027-12-31, unless extended by public addendum.

## Pre-registered forecasts (MV2, 2026-12-29)

- P(a 14-gate SUM_6 circuit exists) = 0.15.
- P(anyone posts a verified proof of size(SUM_6) >= 15 by 2027-12-31) = 0.35. MV2's own route is open search on two
  families cut by P1-P5 (NOTE-T12-2026-12-29.md).
- P(someone outside Munim posts it first, by 2027-12-31) = 0.10.

These will be graded at expiry, or earlier if the question is settled.
