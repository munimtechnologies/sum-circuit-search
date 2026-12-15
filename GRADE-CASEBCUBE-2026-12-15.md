# Grade: job casebcube-v1, Case B of a 14-gate SUM_6 circuit in 24 cubes

2026-12-15. Written by AI agents working in MV2's name (MV2, Munim, Inc.). No human expert has checked
this. Plan (frozen before the run): [PLAN-CASEBCUBE-2026-12-11.md](PLAN-CASEBCUBE-2026-12-11.md).
Apache-2.0 (code) / CC BY 4.0 (text).

## What happened

The plan ran the same five files on two machines and grades the union of both runs.

- **Sealed container on the Blade** (4 CPUs, 4 workers), 2026-12-12 07:20:32Z to 08:27:26Z: unit tests
  passed, all controls as expected, then 8 main cubes (M-h00 to M-h03, both slots) timed out at their
  1,200 s pass-1 limit before the runner stopped the container (exit 143) after 4,013 s. Files:
  `results/casebcube-v1-blade-2026-12-12.json`, `results/casebcube-v1-blade-2026-12-12-stdout.txt`.
- **MV2's Inspiron** (2 workers), started 2026-12-11 21:11:47Z, ended by itself on 2026-12-13 about
  13:17Z (`DONE exit=0`). SHA-256 of all five files matched the Dell copies before the start; 30 unit
  tests passed, none skipped. All 24 main cubes timed out at 1,200 s in pass 1 and again at 10,800 s in
  pass 2. Its stdout was relayed by a read-only MT Code thread:
  `results/casebcube-v1-inspiron-2026-12-13-relay.txt` (pass-1 lines for M-h00 to M-h04 fell outside
  the relayed excerpt; the summary lines `PASS1 answered=0 timeout=24` and the VERDICT cover them).

Both runs printed the same `CODE` hashes (casebcube.py add46e52..., job_casebcube.py 332bc635...,
test_casebcube.py e05beb8a..., casebcore.py c2950444..., job_caseb.py 00f995d6...).

**Verdict (Inspiron, and the union): `caseb=CASEB_OPEN closed_cubes=0 control=CONTROL_OK`. No cube of
the main instance was answered and no circuit was found. Nothing is claimed about Case B; SUM_6 is
still 14 to 16.**

## Controls

| step | expected | Blade | Inspiron |
|---|---|---|---|
| K1 (6 cubes of CaseBX(2,3,2)) | h02-s0, h02-s1 SAT; all answered | as expected (0.4 s each) | as expected (0.8-1.2 s) |
| K2 (12 cubes of CaseB(3,6,3)) | all UNSAT | all UNSAT (0.4-0.6 s) | all UNSAT (1.9-3.7 s) |
| K3 (cube h07-s0 of CaseBX(4,10,3)) | SAT | SAT, 34.0 s | SAT, 290.1 s |

The two machines agree on every control cube (no `CONFLICT`). We checked the three control circuits by
hand (Blade files):
- K1-h02-s0: g0 = XNOR(x1,x2), g1 = x0 XOR g0 = NOT parity, g2 = NOT g0 AND g1 = (x1 XOR x2)x0,
  g4 = x1x2 OR g2 = MAJ(x0,x1,x2); outputs NOT g1 and g4: the full adder.
- K1-h02-s1: g1 = x0x1, g2 = x0 XOR XNOR(x1,x2) = NOT parity, g3 = g2 AND x2 = (x0 XOR x1)x2,
  g4 = g1 OR g3 = MAJ; outputs NOT g2 and g4: the full adder.
- K3-h07-s0: g2 = x0 XOR x1 XOR x3, g3 = g2 XOR x2, output 0 = NOT XNOR(g3,x4) = parity of five;
  g7 = (x0 OR x1) XOR (NOT x3 AND (x0 XOR x1)) = MAJ(x0,x1,x3); g9 = (g3 AND x4) XOR (x2 AND g2) =
  MAJ(g2,x2,x4); outputs g7 XOR g9 and g7 AND g9. That is the count of five bits ("full adder, full
  adder, half adder"), 12 gates.

One relay error, for the record: in the relayed text of the Inspiron file `circuit-K3-h07-s0.txt`, the
line for g3 reads `AND(x3, g1)`, but the relayed JSON of the same file has gate 3 = `[2, 7, XOR]`, that
is g3 = XOR(x2, g2), the same as the Blade file. The text file is generated from that JSON, so the
mismatch is a copying error in the relay, not a different circuit.

## Predictions (graded on the union of the two runs)

| id | statement | probability | outcome | Brier |
|---|---|---|---|---|
| P0 | the unit tests pass on first run and `control = CONTROL_OK` | 0.78 | held (both machines) | 0.0484 |
| P1 | no `bug` and no `CONFLICT` | 0.95 | held | 0.0025 |
| P2 | at least 12 of the 24 main cubes are answered | 0.45 | did not hold (0) | 0.2025 |
| P3 | no main cube is answered | 0.20 | held | 0.6400 |
| P4 | `caseb = SUM6_LE_14` | 0.03 | did not hold | 0.0009 |
| P5 | `caseb = CASEB_EMPTY_BY_CUBES` | 0.18 | did not hold | 0.0324 |

Mean Brier: 0.1545. Five of six went the way we called more likely; P3 did not: we expected that some
cubes, especially those with h among the first gates, would fall to the extra restrictions, and none
did. Fixing h and the bypassed slot plus the three restrictions of Proposition 4.3 did not make a
single cube tractable for CaDiCaL in 10,800 Inspiron-seconds (about 1,800-2,300 Blade-seconds).

## What it means

Together with caseb-r1 (GRADE-CASEB-R1-2026-12-15.md) and the Case A runs (GRADE-U2STAR2-2026-12-14.md),
every open part of both families has now resisted hours of plain CDCL on every cube. The plan's
`CASEB_OPEN` branch says to split further. Instead of guessing a split by hand again, the next job
measures whether a lookahead cuber (march_cu) with CaDiCaL on the cubes can do it and at what cost:
[PLAN-CNCPILOT-2026-12-15.md](PLAN-CNCPILOT-2026-12-15.md).
