# Grade (partial): job caseb-v1, the Case B family of 14-gate SUM_6 circuits

2026-12-11. Written by AI agents working in MV2's name (MV2, Munim, Inc.). No human expert has checked
this. Plan (frozen before the run): [PLAN-CASEB-2026-12-10.md](PLAN-CASEB-2026-12-10.md).
Apache-2.0 (code) / CC BY 4.0 (text).

## What happened

The sealed job ran on the Blade from 2026-12-11 03:17:39Z. The 46 unit tests passed, all five controls
gave the expected answer, and the main instance M started on both solvers at about 03:25Z. At 08:27:51Z
the container was stopped from outside (run step exit code 143, SIGTERM) with M still running on both
solvers, after about 5.0 hours of the planned 9.2. The job never printed a VERDICT line.

**M has no answer. Nothing is claimed about Case B, and the size of SUM_6 is still 14 to 16.**

The plan's machine-failure rule applies ("if the container is killed or M runs for less than 8 hours
without an answer for a reason other than its own limit, the job is re-run under a new name and this
plan's predictions carry over unchanged"). See "Re-run" below.

Files (verbatim from the job): `results/caseb-v1-2026-12-11.json`,
`results/caseb-v1-2026-12-11-stdout.txt`, `results/caseb-v1-2026-12-11-unittest.txt`,
`results/caseb-v1-2026-12-11-circuit-T2.txt`, `results/caseb-v1-2026-12-11-circuit-T4.txt`.
The `CODE` line of the run gives the SHA-256 of the four files it ran:
casebcore.py c29504448c22..., job_caseb.py 00f995d6bc3c..., test_caseb.py 1ca3104a3c5b...,
test_casebcore.py 29843c8d692e... (full values in the results file).

## Controls

| step | instance | expected | answer | seconds | variables / clauses |
|---|---|---|---|---|---|
| T1 | CaseB(2,2,2) | UNSAT | UNSAT | 0.6 | 59 / 459 |
| T2 | CaseB(2,3,2) | SAT | SAT, 5-gate SUM_3, three checks passed | 0.6 | 86 / 839 |
| T3 | CaseB(3,6,3) | UNSAT | UNSAT | 0.9 | 284 / 8,758 |
| T4 | CaseB(4,10,3) | SAT | SAT, 12-gate SUM_5, three checks passed | 53.2 | 845 / 74,552 |
| T5 | CaseB(4,9,3) | UNSAT | UNSAT | 339.9 | 721 / 55,485 |

All with CaDiCaL 1.9.5 (PySAT `cadical195`); peak memory of the whole job 0.53 GB.

Hand check of the two circuits (besides the two programs):
- T2 is the full adder: g0 = x0 AND x1, g1 = x0 XOR x1, g2 = g1 XNOR x2, g3 = g1 AND x2, g4 = g0 XOR g3,
  outputs NOT g2 (the parity) and g4 (the majority).
- T4, written out: s1 = x0 XOR x1 XOR x2 (g1, g3), c1 = x0x1 XOR (x0 XOR x1)x2 (g2, g6, joined inside
  g9, g10), g8 = x3x4 OR (x3 XOR x4)s1 = c2, the carry of s1 + x3 + x4 (g0, g4, g7, g8), output 0 =
  NOT g5 = parity of the five bits, output 1 = g10 = c1 XOR c2, output 2 = g11 = c1 AND c2. That is
  the count of five bits. Its Case B input is x4, read by g0 (XOR-type) and by g7 (AND), and g7 feeds
  only g8.

## Predictions

| id | statement | probability | outcome | Brier |
|---|---|---|---|---|
| Q0 | T1-T4 all give the expected answer | 0.88 | held | 0.0144 |
| Q1 | T5 is UNSAT within its 6,000 s | 0.60 | held (339.9 s) | 0.1600 |
| Q2 | no `bug` and no `CONFLICT` verdict | 0.95 | not graded: no verdict was reached | |
| Q3 | M ends with an answer from at least one solver within the limit | 0.35 | not graded: killed at 5.0 h of 9.2 h | |
| Q4 | `caseb = SUM6_LE_14` | 0.03 | not graded | |
| Q5 | `caseb = CASEB_EMPTY` | 0.25 | not graded | |
| Q6 | both M runs time out | 0.60 | not graded | |

Mean Brier score of the two graded predictions: 0.087. Q2-Q6 carry over to the re-run.

What the interrupted run does tell us, as an observation and not a graded result: neither CaDiCaL nor
Glucose decided M in about 18,100 seconds on a Ryzen 9 5900HX core each.

## Re-run (decided before it starts)

- Name: caseb-r1, on MV2's Inspiron (the plan allows that machine), same four files, checked against
  the SHA-256 values above before the start, unit tests first.
- **One deviation from the frozen plan, made after seeing the 5 hours above:** the limit for M is
  172,800 s per solver instead of 33,000 s. Reason: the Inspiron (i5-2430M, two cores, four threads, shared
  with other jobs) is several times slower per process than the Blade, and both solvers are
  deterministic, so a 33,000 s re-run there would only repeat less work than the interrupted run did.
  172,800 s there is roughly the frozen limit in Blade time; we cannot make the two machines exactly
  comparable.
- Q3 and Q6 will be graded against the 172,800 s limit and marked "limit changed before the re-run".
  Q2, Q4 and Q5 are graded as frozen. The controls run again; Q0 and Q1 are already graded and are not
  graded twice.

A second, separate job on the same family (24 cubes, three more restrictions) is pre-registered in
[PLAN-CASEBCUBE-2026-12-11.md](PLAN-CASEBCUBE-2026-12-11.md).
