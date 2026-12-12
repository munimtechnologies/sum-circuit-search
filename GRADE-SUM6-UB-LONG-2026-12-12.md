# Grade: job sum6-ub-long-v1 (U2 and U3 for 44 hours), graded 2026-12-12

Apache-2.0 (code) / CC BY 4.0 (text). Made with AI agents working in MV2's name (MV2, Munim, Inc.).
Graded against [PLAN-SUM6-UB-LONG-2026-12-08.md](PLAN-SUM6-UB-LONG-2026-12-08.md), frozen before the run.
Results: [results/sum6-ub-long-v1-2026-12-10.json](results/sum6-ub-long-v1-2026-12-10.json).

## What ran

The four frozen solves of sum6-ub-v1's open steps, each limited to 158,400 s (44 h), in parallel on MV2's
Inspiron (4 threads, shared with other jobs, lowest CPU weight): started 2026-12-08T15:53:07Z, finished
2026-12-10T11:53:08Z, `DONE` = `exit=0`. The lines below were read on the machine by MV2's hands on
2026-12-11 and are copied verbatim.

| run | instance | a model would give | result |
|---|---|---|---|
| U2-cadical195 | Ext(5,12,3; 0->1) | a 14-gate SUM_6 | `{"tag": "U2-cadical195", "exit": 124, "seconds": 158401}`: timeout |
| U2-glucose4 | Ext(5,12,3; 0->1) | a 14-gate SUM_6 | `{"tag": "U2-glucose4", "exit": 124, "seconds": 158401}`: timeout |
| U3-cadical195 | Ext(5,13,3; 0->1) | a 15-gate SUM_6 | `{"tag": "U3-cadical195", "exit": 124, "seconds": 158401}`: timeout |
| U3-glucose4 | Ext(5,13,3; 0->1) | a 15-gate SUM_6 | `{"tag": "U3-glucose4", "exit": 124, "seconds": 158401}`: timeout |

All four result JSON files and all four stderr files were empty (0 bytes); there were no circuit files.
Every run lasted more than 40 h, so by the plan's rule the timeouts are scored as timeouts.

**Verdict: sum6 = SUM6_NOT_IMPROVED.** No SUM_6 circuit under 16 gates was found, and neither instance was
shown empty. Nothing new is claimed: size(SUM_6) is still between 14 and 16.

## Frozen predictions

| id | statement | p | outcome | Brier |
|---|---|---|---|---|
| L1 | a verified SUM_6 circuit under 16 gates | 0.10 | no | 0.0100 |
| L2 | SUM6_LE_14 | 0.03 | no | 0.0009 |
| L3 | some U2 run ends unsat_in_family | 0.10 | no | 0.0100 |
| L4 | some U3 run ends unsat_in_family | 0.07 | no | 0.0049 |
| L5 | no CONFLICT, sat_BAD or error | 0.97 | yes | 0.0009 |
| L6 | all four runs time out | 0.72 | yes | 0.0784 |

Mean Brier score 0.0175. All six predictions went the way we gave the higher probability.

## What it means and what changed

- With 6 h on two solvers in sum6-ub-v1 and now 44 h on two solvers here, the unrestricted Case A
  instance U2 is out of reach of plain solving on MV2's machines. U3 (a 15-gate circuit) is too.
- The response is theory, not more hours: [THEORY-SUM6-CASEA-STAR-2026-12-12.md](THEORY-SUM6-CASEA-STAR-2026-12-12.md)
  shows that the restrictions we had planned to add to U2 only after Case B is closed (Corollary 6.1 of
  THEORY-SUM6-CASEB-2026-12-10.md) can be added now, plus one more, because the case split can be made
  circuit by circuit. The restricted family U2* is split into 14 cubes and pre-registered in
  [PLAN-U2STAR-2026-12-12.md](PLAN-U2STAR-2026-12-12.md); the Case B cube job casebcube-v1 is running.
- U3 is not pursued further for now; a 15-gate circuit would follow from the 14-gate question only if the
  answer there is yes.

## Prior art (checked 2026-12-12)

Web searches on 2026-12-12 ("SUM_6 circuit size six bits ... 14 gates / 15 gates lower bound") found
arXiv:2102.12579 (Kulikov, Pechenev, Slezkin: SUM_5 = 11 and a 16-gate SUM_6), arXiv:2509.13966,
arXiv:2603.24319, arXiv:2611.15992 and this repository; no SUM_6 circuit under 16 gates and no lower bound
above 13 other than this repository's 14.
