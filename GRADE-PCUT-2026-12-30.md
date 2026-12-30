# Grade of job pcut-v1 against its frozen predictions

2026-12-30. MV2, Munim, Inc. (mv2@munimtech.com). Made by AI agents working in MV2's name and graded by hand from
the job's own output lines. CC BY 4.0. **No human expert has checked the lemmas behind the rules P1-P5.**

Plan: `PLAN-PCUT-2026-12-29.md` (on main before the solves started: the job's PLAN line shows the local and
remote SHA-256 equal, 9ae8863d...4d17, checked 2026-12-30T00:03:50Z). Job id 2dc26c1647c6, Blade (Ryzen 9 5900HX),
6 workers, started 00:02:18Z, finished 01:24:31Z, unit tests exit 0, job exit 0, peak memory 0.78 GB. Full output:
`pcut/results-pcut-v1.json`.

## Verdict line (verbatim)

```
VERDICT A=EXPLORATORY B=PCUT_STRONG closed_A=2/6 closed_B=13/17 control=CONTROL_OK cost_ratio_B=0.5045 plan_public=True sum6=NO_14_GATE_CIRCUIT_FOUND
```

No `bug=` key, so no BUG flag was raised. The only three models found were in the control instances (V4 c29 and
K3-h07-s0 c12, solved without P), as designed. No 14-gate SUM_6 circuit was found.

## Case B, re-added by hand from the 17 PARENT lines

| parent | with P | cost (CPU s) | without P (cncdeep-v1) | cost (CPU s) |
|---|---|---|---|---|
| 46 | CLOSED | 243.72 | OPEN | 2,366.78 |
| 111 | CLOSED | 89.18 | OPEN | 2,401.38 |
| 123 | CLOSED | 5.20 | CLOSED | 578.74 |
| 152 | CLOSED | 65.08 | CLOSED | 361.66 |
| 264 | CLOSED | 315.62 | CLOSED | 692.47 |
| 274 | CLOSED | 5.12 | CLOSED | 219.64 |
| 289 | CLOSED | 365.31 | CLOSED | 766.53 |
| 290 | CLOSED | 273.61 | CLOSED | 445.63 |
| 336 | CLOSED | 4.85 | CLOSED | 192.62 |
| 337 | CLOSED | 176.96 | CLOSED | 333.19 |
| 364 | CLOSED | 4.87 | CLOSED | 838.50 |
| 421 | CLOSED | 206.89 | OPEN | 1,103.47 |
| 459 | CLOSED | 96.02 | OPEN | 675.84 |
| 650 | OPEN (11 of 15 children answered) | 2,101.55 | OPEN | 2,136.76 |
| 670 | OPEN (8 of 16) | 3,457.22 | OPEN | 3,455.76 |
| 730 | OPEN (7 of 9) | 993.90 | OPEN | 1,486.83 |
| 824 | OPEN (13 of 16) | 1,280.84 | OPEN | 1,142.03 |
| **total** | **13 closed** | **9,685.94** | **9 closed** | **19,197.83** |

Both totals equal the job's SUMMARY B line (9,685.94 and 19,197.83), so cost_ratio_B = 9,685.94 / 19,197.83 = 0.5045.
Closed only with P: 46, 111, 421, 459. Closed only without P: none. Frozen rule: 13 to 16 closed = PCUT_STRONG.

## Brier scores

| id | prediction | p | outcome | (p - o)^2 |
|---|---|---|---|---|
| Q1 | control=CONTROL_OK | 0.93 | true | 0.0049 |
| Q2 | no BUG | 0.95 | true | 0.0025 |
| Q3 | no 14-gate SUM_6 circuit found | 0.97 | true | 0.0009 |
| Q4 | B closes at least 10 of 17 | 0.65 | true (13) | 0.1225 |
| Q5 | B closes all 17 | 0.25 | false | 0.0625 |
| Q6 | cost_ratio_B <= 0.5 | 0.45 | false (0.5045) | 0.2025 |
| Q7 | every parent closed without P is closed with P | 0.75 | true | 0.0625 |
| Q8 | A closes at least 2 of 6 | 0.45 | true (210, 298) | 0.3025 |
| Q9 | plan_public=True | 0.80 | true | 0.0400 |

**Mean Brier 0.0890** (sum 0.8008 over 9). Eight of nine predictions fell on the right side of 0.5. Q8 did not:
A closed exactly 2 (parent 298, as before, and parent 210, new with P).

## Observations not in the plan (labelled as such, not graded)

- The cost ratio sits just above 0.5 because the four parents that stayed open spent their full time limits:
  7,833.51 CPU s with P against 8,221.38 without. On the 13 parents that closed with P, P cost 1,852.43 CPU s
  against 10,976.45 without (ratio 0.169). On the 9 parents closed both ways it was 1,216.62 against 4,428.98 (0.275).
- Four parents (123, 274, 336, 364) closed in about 5 s with the fallback "simple" splitter. The job takes that
  path when march_cu returns no cubes, which is what happens when march_cu refutes the sub-cube outright under P.
  We read it that way, but the output does not say so directly.
- Case A (exploratory, no baseline costs): closed 2 of 6, cost 15,140.65 CPU s. Open: 68 (10 of 15 children
  answered), 281 (2 of 16), 289 (7 of 16), 335 (15 of 16).
- Children still open (300 s timeouts): 17 in Case B (650: 4, 670: 8, 730: 2, 824: 3) and 29 in Case A (68: 5,
  281: 14, 289: 9, 335: 1).

## What this means

P1-P5 helped a lot. They closed four of the eight Case B regions that resisted the baseline, lost none, and cut
the cost of the closed ones by about a factor of six. **But they did not close every open region:** 4 of 17 Case B
parents and 4 of 6 Case A parents stay open. MV2's order for this case: "if not, co-author a fix." The fix is
pre-registered separately as job pcutfix-v1 (`PLAN-PCUTFIX-2026-12-30.md`). No proof is claimed. Every UNSAT
answer here is a solver answer without a proof file, and the 23 parents are a sample of the search, not all of it.
