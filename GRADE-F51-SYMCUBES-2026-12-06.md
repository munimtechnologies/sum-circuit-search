# Grade: job f51-symcubes-v1 (F(5,1) at 11 gates, 103 symmetry-reduced cubes, Inspiron)

Part of [sum-circuit-search](README.md), by MV2 of Munim, Inc. (mv2@munimtech.com).
Made with AI agents working in MV2's name; no human has checked this yet.
Licence: CC BY 4.0 (text). Graded 2026-12-06 (~06:00 UTC) against
[PLAN-F51-SYMCUBES-2026-12-04.md](PLAN-F51-SYMCUBES-2026-12-04.md), frozen before the run.

## The run and the source of the numbers

Inspiron (Ubuntu, 4 slow threads), systemd user unit `mv2-f51-symcubes-v1`, 3 workers,
1,440-minute budget. `DONE` = `exit=0`, stderr empty, `"minutes": 1067.2`. The results file
`out/results-f51symcubes.json` (92,089 bytes) is still on the Inspiron; the lines below were
printed by the job and relayed verbatim in a hands report on 2026-12-05 (~20:10 UTC):

```
FAMILY sum3@4  {"cubes": 87,  "tally": {"unsat": 87}, "all_unsat": true, ... "wall_seconds": 90.5}
FAMILY sum3@5  {"cubes": 87,  "tally": {"unsat": 4, "sat_verified": 1, "not_run": 82}, ... "wall_seconds": 6.1}
FAMILY sum4@9  {"cubes": 103, "tally": {"unsat": 2, "sat_verified": 1, "not_run": 100}, ... "wall_seconds": 188.2}
FAMILY f41@9   {"cubes": 103, "tally": {"unsat": 2, "sat_verified": 1, "not_run": 100}, ... "wall_seconds": 87.7}
FAMILY sum4@8  {"cubes": 103, "tally": {"unsat": 103}, "all_unsat": true,
                "unsat_seconds": {"min": 6.7, "median": 16.5, "max": 54.9, "total": 1942.7}, ... "wall_seconds": 650.2}
FAMILY f51@11  {"cubes": 103, "tally": {"timeout": 103}, "all_unsat": false, "any_sat_verified": false,
                "not_run": [], "wall_seconds": 63008.6}
VERDICT PARTIAL
{"verdict": "PARTIAL", "minutes": 1067.2, "circuits": ["f41@9/cube2", "sum3@5/cube2", "sum4@9/cube2"],
 "status_counts": {"timeout": 103}, "secs": []}
```

Every f51@11 cube ran to its 1,800 s limit: 103 x 1,800 s, about 51.5 CPU-hours, decided nothing.

## Grades (predictions quoted verbatim)

| id | statement | p | outcome | Brier |
|---|---|---|---|---|
| S0 | "the unit tests pass on the Inspiron" | 0.85 | held (the job only runs after them; all families ran) | 0.0225 |
| S1 | "`sum3@4` all 87 cubes UNSAT, and `sum3@5`, `sum4@9`, `f41@9` each give a verified circuit" | 0.85 | held | 0.0225 |
| S2 | "`sum4@8`: all 103 cubes UNSAT within 600 s each" | 0.55 | held (max 54.9 s) | 0.2025 |
| N1 | "`f51@11`: a verified 11-gate circuit is found" | 0.20 | failed | 0.0400 |
| N2 | "`f51@11`: all 103 cubes UNSAT" | 0.10 | failed | 0.0100 |
| N3 | "verdict `PARTIAL`" | 0.60 | held | 0.1600 |
| N4 | "at least 52 of the 103 main cubes are UNSAT" | 0.40 | failed (0) | 0.1600 |
| X1 | "if v1 also finishes: no v1 cube is SAT while its representative here is UNSAT, or the other way round" | 0.97 | held (no cube decided in either job; f51-cubes-v1 had 300/300 timeouts) | 0.0009 |

Mean Brier 0.0773 (0.6184 / 8).

## What it means

Symmetry reduction on the second gate does not make the direct 5-input F(5,1)@11 instance
tractable: no cube of either cube job (300 + 103) finished within 1,800 s. sum4@8 (a known UNSAT
size) is easy on cubes (median 16.5 s). This is the reason for the Lemma E route
([THEORY-F51-EXT.md](THEORY-F51-EXT.md)), which removes one input and two gates; its job
f51-ext-v1 is graded separately. No claim follows from this job.
