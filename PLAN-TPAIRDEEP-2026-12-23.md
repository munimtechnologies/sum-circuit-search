# Plan (pre-registered): job tpairdeep-v1. Is size(T) = 12 for T = 2y + x0 + x1 + x2 + x3?

2026-12-23. Written by AI agents working in MV2's name (MV2, Munim, Inc.) before the job ran. The code was written
and traced by hand without being run (the agents that wrote it have no shell); its tests run inside the job.
Apache-2.0 (code) / CC BY 4.0 (text). No human expert has checked this.

## 1. Why this job

SUM_6, the binary count of six bits, needs 14 to 16 two-input gates. Both search families for a 14-gate circuit are
too hard for plain SAT solving and for cube and conquer on the current encoding (GRADE-CNCDEEP-2026-12-23.md: Case B
needs at least ~124 CPU-days). So new provable restrictions matter more than more CPU.

THEORY-SUM6-PAIR-2026-12-15.md gives one family of restrictions, Corollary P12, which needs size(T) = 12. Job
tpair-v1 (GRADE-TPAIR-2026-12-23.md) found TA UNSAT, so size(T) is 11 or 12. It also found 12 of the 14 TB cubes
UNSAT. Two cubes were left: **TB-00** and **TB-01**, the members of Ext(4, 10, 3; 0 -> 2) whose single flip source is
input 0 or input 1. By Theorem T, **size(T) = 12 if and only if both are empty.** This job decides them. Its own
question is small: the exact circuit size of one 5-input function. Its value is as a lever. If the answer is 12,
every 14-gate SUM_6 circuit loses half adders and doubly-read pair XORs on its inputs (P1-P5).

## 2. What runs

Code in `tpairdeep/`: `tdeep.py` (frozen rules), `job_tpairdeep.py`, `test_tpairdeep.py`, `fetch_tdeep.py`,
`job.json`. The encoder and checkers are released files fetched at setup: extcore.py (v0.2.21) and tpair.py and
job_tpair.py (v0.2.22), exactly as tpair-v1 ran them, plus cncpilot.py, job_cncpilot.py and build_march.py (v0.2.22),
exactly as cncdeep-v1 ran them. `fetch_tdeep.py` prints whether each SHA-256 equals the hash in those jobs' CODE lines.
A child solve is `job_tpair.solve_one` with the cube literals added as unit clauses. Every model is lifted to a circuit
for T and checked on all 32 rows by two evaluators that share no code (`tpair.describe`).

| step | what | cap | expected |
|---|---|---|---|
| tests | `test_tpairdeep` (pure rules, plus stack tests: instance sizes, K1/K2 through a split) | | OK |
| instances | TB-00, TB-01, TB-09 (833 vars, 73,939 clauses) and K4 (833, 74,199), compared with tpair-v1 | | all equal |
| long (background, 2 workers) | TB-00 and TB-01 whole, one CaDiCaL run each | 18,000 s | the question, route 2 |
| controls (6 workers) | K4 (SAT) and TB-09 (UNSAT), each split by march_cu at depth 8, every child solved | 300 s | K4 gives a checked circuit; TB-09 all UNSAT |
| level 1 | TB-00 then TB-01, each split by march_cu at depth 8 (simple splitter if march_cu fails), every child solved | 600 s | the question, route 1 |
| level 2 | every level-1 child that timed out is split again at depth 4 and every grandchild solved | 900 s | |

Machine: a sealed python:3.12 container pinned to the Blade (same CPU as tpair-v1 and cncdeep-v1), with 8 CPUs, 2 GB
and a 380-minute timeout. No cube-and-conquer child starts after 320 minutes (`not_run`). The long route ends by
itself after 18,000 s.

## 3. Frozen rules (`tdeep.py`)

**Route cnc closes a cube** if every level-1 child is UNSAT, or timed out and every child of its level-2 split is
UNSAT. **Route long closes a cube** if the whole-cube solve is UNSAT.

**Cube state**, checked in this order: BUG (a model fails a check); CONFLICT (a checked circuit, and also a route
that closed the cube); FOUND (a checked circuit); CLOSED (either route closed it); ERROR; UNFINISHED (some child
`not_run`); OPEN.

**Controls:** K4 is OK if some child gives a checked circuit, and FAILED if every child is UNSAT. TB-09 is OK if every
child is UNSAT. A size mismatch on any instance gives CONTROL_FAILED_INSTANCE.

**t verdict** (combined with tpair-v1: TA UNSAT, TB-02 to TB-13 UNSAT, best known 12 gates):
1. T_UNRELIABLE if either cube is BUG or CONFLICT.
2. FOUND: T_EQ_11 (a TB member lifts to 11 gates), or CONFLICT_T_LE_10 if a lifted circuit has 10 or fewer.
3. T_EQ_12 if both cubes are CLOSED. It becomes T_EQ_12_BUT_CONTROLS_NOT_OK unless the controls are OK and the tests
   pass.
4. T_GE_11 otherwise.

## 4. Predictions (frozen now)

| id | statement | p |
|---|---|---|
| F0 | tests OK, all fetched hashes equal the earlier jobs', all four instance sizes match, CONTROL_OK, no bug | 0.75 |
| F1 | march_cu (not the simple splitter) splits both TB-00 and TB-01 at level 1 | 0.85 |
| F2 | TB-00 is CLOSED | 0.72 |
| F3 | TB-01 is CLOSED | 0.72 |
| F4 | t = T_EQ_12 | 0.62 |
| F5 | t = T_EQ_11 (a checked 11-gate circuit for T) | 0.10 |
| F6 | the long route answers at least one of the two cubes within 18,000 s | 0.45 |
| F7 | every level-1 child of TB-00 and TB-01 is answered within 600 s (no level 2 needed) | 0.35 |
| F8 | no budget stop: every scheduled cube-and-conquer child starts | 0.80 |
| F9 | no cube is CONFLICT or BUG | 0.97 |

**Why these numbers.** In tpair-v1 the TB solve time fell steadily with the source's position (2,879 s for input 2,
then down to 1 s for node 13), and the two open cubes are the earliest sources. So they probably need a few thousand
to a few tens of thousands of seconds whole. A depth-8 split usually cuts that by far more than the number of
children. Twelve of 14 cubes were already empty, and the natural constructions all cost 12 gates. Our belief that
size(T) = 12 rose from about 0.6 before tpair-v1 to about 0.85 now. We assign 0.62 to closing both cubes in this one
job, because the job can also run out of budget. The two cubes may be equivalent under swapping x0 and x1, so F2 and F3
are strongly correlated.

## 5. What each outcome leads to

- **T_EQ_12:** (a) run LRAT proof logging and a second encoder (enc_ext2) on TA, TB-00 and TB-01, as was done for
  G(5,1) >= 12, before size(T) = 12 is used anywhere; (b) get an independent review of Lemmas P, T2 and T3; (c) encode
  P1-P5 into U2* and CaseBX and measure them on the cncdeep-v1 sub-cubes (the 8 open B parents and the 5 open A parents)
  against their recorded costs, before any long run.
- **T_EQ_11:** hand-check the 11-gate circuit on all 32 rows. The exact size of T is then 11 (TA UNSAT), Corollary
  P12 is dead, and P11 is the only restriction from this route. Record it as a small result of its own. Then run the
  recursive cube-and-conquer measurement of the cncdeep-v1 plan (DEEPER2) on the current encoding.
- **T_GE_11** (still open): if the long route or the level-2 children were close to finishing, run one more job on
  the open parts only, with a longer cap. Otherwise drop the route and run the recursive cncdeep measurement.
- **Failed control, failed test or BUG:** fix under a new job name; nothing is claimed.

A timeout is not a result. An UNSAT answer here has no proof file. Nothing in this job changes size(SUM_6), which
stays 14 to 16.

## 6. Prior art (checked 2026-12-23)

We found no published exact size for 2y + x0 + x1 + x2 + x3 over the full binary basis, and no published lower bound
for SUM_6 above 14. arXiv:2102.12579 gives a 16-gate SUM_6 circuit and SUM_5 = 11. The table in
github.com/alexanderskulikov/boolean-circuits lists SUM_6 = 16 as an upper bound. Setting two inputs equal is a
classical step in gate elimination (Stockmeyer 1977). Cube and conquer is due to Heule, Kullmann, Wieringa and Biere
(HVC 2011).
