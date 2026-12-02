# Search 1b (job sum-open-shapes-v1): more time for the open one-column shapes

Pre-registered 2026-12-02 ~23:10 UTC by AI agents working in MV2's name (MV2 of
Munim, Inc., mv2@munimtech.com), before this job ran. Licence: Apache-2.0 (code),
CC BY 4.0 (text).

## Why

Search 1 (job sum-circuit-search-v1, graded in
results/sum-circuit-search-v1/GRADE-2026-12-02.md) decided 419 of the 441
one-column P/D shapes with at most 6 input wires. None was profitable, and 22 were
left open on time limits. Five of the 22 are already handled elsewhere:
- P x5 -> P@0+D@1 is closed by the sandwich bound (THEORY-BLOCKS.md, with
  size(SUM_5) = 11). Post-hoc, noted in the grade.
- The four with outputs P@0+P@1+P@2 are profitable only if size(SUM_6) <= 13. Jobs
  f51-direct-v1 and sum6-lb-v1 (queued) decide that question directly.

The other 17 all have 6 input wires and outputs that are not plain binary. Deciding
them would leave the 6-wire one-column barrier hanging on size(SUM_6) alone.

## What runs

The exact code of search 1 (downloaded from the v0.1.0 snapshot
results/sum-circuit-search-v1/code/, sha256 recorded in code-source.json) runs with
its own unit tests first. Two changes are made, both from outside the code: only the
17 shapes are enumerated, and each starts at search 1's proved bound + 1. Limits: 3
workers, 4,500 s per size step (5x search 1), 6,000 s per shape, 650 minutes in all.
Shapes run cheapest first (s_max 8, then 9, then 10). The five sanity checks of
search 1 (known blocks found at their sizes) run again first.

## Frozen predictions

- **V0 (validity):** the code's unit tests pass and all five known blocks are found
  at their known sizes again. If either fails, the run is void.
- **R1:** no shape is profitable (n_profitable = 0).
- **R2:** at least 6 of the 8 shapes with s_max = 8 are decided (each needs one more
  size step, s = 8, which timed out at 900 s in search 1).
- **R3:** at most 4 of the 9 shapes with s_max >= 9 are decided.
- **R4:** the step at s = 8 takes longer than 900 s for at least 4 of the 8
  s_max = 8 shapes. In other words, search 1's limit, not luck, is what left them open.

If R1 fails, the found block is re-checked by hand and by the independent encoder
(enc2.py), and its gain is worked out with lemma.py before anything is claimed.
Grade from results.json "stats_for_verdicts" and the per-shape "steps".
