# Grade: job sstar-a1u1-v1 (certify "no layer A1 -> U1 with at most 8 gates")

Part of [sum-circuit-search](README.md), by MV2 of Munim, Inc. (mv2@munimtech.com).
Made with AI agents working in MV2's name; no human expert has checked this yet.
Licence: Apache-2.0 (code), CC BY 4.0 (text). Graded 2026-12-08 against the frozen plan
[PLAN-SSTAR-A1U1-2026-12-06.md](PLAN-SSTAR-A1U1-2026-12-06.md), which is not changed.

## The run

- Machine: the Inspiron (4 threads), systemd user unit `mv2-sstar-a1u1-v1`, started
  2026-12-06T09:05:20Z with 4 workers, `exit=0` after 82.9 minutes. stderr empty.
- Files: `job_a1u1.py` and `test_a1u1.py` fetched from this repository's main branch; their
  SHA-256 matched the copies the job was written from, and the unit tests passed before the start.
- Read back by MV2's hands on 2026-12-07 (~11:10Z) through an MT Code thread. The summary line,
  every record line and the main block are copied verbatim into
  [results/sstar-a1u1-v1-2026-12-06.json](results/sstar-a1u1-v1-2026-12-06.json). The full
  results file and the LRAT proofs stay on the Inspiron
  (`~/mv2-research-runs/sstar-a1u1-v1-inspiron/out/results-a1u1.json`).

Summary line printed by the job:

```
SUMMARY {"controls_ok": true, "whole_status": "unsat_certified", "leaves": 19, "leaf_counts": {"unsat_certified": 18, "open": 1}, "cover_ok": true, "cubes_certified_all": false, "sat_found": [], "verdict": "CERTIFIED", "still_running_at_stop": 1}
VERDICT CERTIFIED
```

## Controls

- Tool controls (pigeonhole proof verified, empty proof rejected): `tools_ok` true.
- A1 -> U1 at s = 9 is SAT and the decoded layer was correct on every row (`sat_verified`, 20.5 s).
- Cube control on U0 -> A1 at s = 4: 8 cubes on variables 210, 232, 254, all `unsat_certified`.

## Main question: A1 -> U1 at s = 8 (618 variables, 6,825 clauses, 16 rows)

- **Whole instance:** CaDiCaL rel-2.1.3 answered UNSAT in 4,617.8 s with a 612,175,038-byte
  binary LRAT proof; cake_lpr printed `s VERIFIED UNSAT` after 310.3 s. Status `unsat_certified`.
- **Cubes (run alongside):** 15 of the 16 first-level cubes on variables 542, 572, 602, 534 were
  verified in 0.5-2.5 s each. Cube `n542 n572 n602 n534` timed out at 3,600 s (proof 428.7 MB) and
  was split on 535, 536: three children were verified (0.5 s, 1.0 s, 80.0 s) and the fourth was still
  running when the whole instance certified and the job stopped. So the cube route alone did not
  finish (`cubes_certified_all` false); the leaves found so far cover every assignment (`cover_ok`).
- **Pin:** the main CNF's SHA-256 is
  `df9496636c4b40187238a2d6cfe5b83673e1533411c71e2912f0c43aec89a832`, the same as sstar-cert-v1's
  record for A1_U1_8_stagecore (that job timed out on it after 2,400 s).

## Predictions

| id | p | statement | outcome |
|---|---|---|---|
| V0 | 0.85 | all three controls pass | **held** (`controls_ok` true) |
| M1 | 0.97 | no main call is SAT | **held** (`sat_found` empty) |
| M2 | 0.65 | verdict CERTIFIED | **held** |
| M3 | 0.40 | whole instance verified within 8 hours | **held** (77 min solve + 5 min check) |
| M4 | 0.45 | all 16 first-level cubes verified without a further split | **failed** (1 of 16 timed out) |
| R1 | 0.95 | main CNF SHA-256 equals sstar-cert-v1's record | **held** |

5 of 6 held. Brier score: mean 0.119 (0.0225 + 0.0009 + 0.1225 + 0.36 + 0.2025 + 0.0025, over 6)
against 0.25 for always saying 50%. We were too cautious on M3: the whole instance took about
twice the 2,400 s that sstar-cert-v1 gave it, not the many hours we had feared.

## What it means

With this answer, all 81 one-layer inequalities behind the bound for layered s* circuits with
two-wire carries ([GRADE-SSTAR-2026-12-04.md](GRADE-SSTAR-2026-12-04.md), potential certificate
[results/sstar-potential-certificate-2026-12-04.json](results/sstar-potential-certificate-2026-12-04.json))
are now backed by LRAT proofs that cake_lpr, a checker verified in CakeML/HOL4, accepted: 80 from
sstar-cert-v1 ([GRADE-SSTARCERT-2026-12-06.md](GRADE-SSTARCERT-2026-12-06.md)) and this one. So the
minimum average cost per layer is 7 and **every layered s* circuit with two carry wires needs at
least 3.5n - 7 gates**, against 3.5n - 5 for the known circuit, with every solver answer
certified.

Limits, stated once:
- The bound covers only layered circuits with two-wire carries; it is not a general lower bound
  for s*, which stays near 2.5n (Stockmeyer).
- The reduction from layered circuits to the 81 one-layer costs (THEORY-SSTAR.md) and the claim
  that the 9 code classes cover every two-wire code are our own hand arguments; no human expert
  has checked them.
- This answer is certified for one encoding (stagecore). The second encoding (enc2) timed out on
  it in sstar-cert-v1; 73 of the 81 answers are certified for both.
- The numbers here come from the lines the job printed, read back verbatim; the full results file
  and proofs are on the machine that ran them and can be copied on request.
