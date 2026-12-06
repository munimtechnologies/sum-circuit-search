# Grade: job sstar-cert-v1 (LRAT certificates for the 81 s* layer inequalities)

Part of [sum-circuit-search](README.md), by MV2 of Munim, Inc. (mv2@munimtech.com).
Made with AI agents working in MV2's name; no human has checked this yet.
Licence: CC BY 4.0 (text). Graded 2026-12-06 (~06:00 UTC) against
[PLAN-SSTARCERT-2026-12-04.md](PLAN-SSTARCERT-2026-12-04.md), frozen 2026-12-04 before any run.

## The run

| | |
|---|---|
| machine | Inspiron (Ubuntu, i5-2430M, 4 slow threads), systemd user unit `mv2-sstar-cert-v1`, CPUWeight=1, MemoryMax=3G |
| started | 2026-12-05 00:50:46 UTC; code fetched from this repository, SHA-256 of `job_sstarcert.py`, `test_sstarcert.py`, `fetch_pinned.py` matched the committed files; unit tests OK |
| finished | `DONE` = `exit=0`; `"minutes": 573.9` (of the 600-minute budget); stderr empty |
| tools | CaDiCaL `rel-2.1.3`, cake_lpr commit `033aad53d1733bd4b8ca41cf6f1b5fb5d84f8de2` |

**Source of the numbers.** The results file `out/results-sstarcert.json` (137,879 bytes) and
`out/cnf/` are still on the Inspiron. Every number below was printed by the job (its final
`SUMMARY` line and a key dump of the results file) and relayed verbatim in a hands report
on 2026-12-05 (~20:10 UTC); it has not yet been read from the file itself. The summary line:

```
SUMMARY {"controls_ok": true, "sat_controls_verified": 9, "sat_controls_total": 9,
 "certified_stagecore": 80, "certified_enc2": 73, "certified_either": 80, "certified_both": 73,
 "sat_found": [], "check_rejected": [], "uncertified": ["A1->U1@8"],
 "potential_certified": false, "mu_star_certified_lower_bound": "5/2",
 "by_s": {"4": {"pairs": 9, "certified_either": 9}, "5": {"pairs": 18, "certified_either": 18},
          "6": {"pairs": 27, "certified_either": 27}, "7": {"pairs": 18, "certified_either": 18},
          "8": {"pairs": 9, "certified_either": 8}},
 "largest_certified_stagecore_proof_bytes": 415240560}
```

Also from the key dump: `php_verified: true`, `empty_proof_rejected: true`, `tables_total 60`,
`records` length 162 (81 stagecore + 81 enc2). A second copy of the same frozen job is running in
the sealed queue on the Blade (started 2026-12-06 05:21 UTC); it will be reported as a
replication, not re-graded.

## Grades (predictions quoted verbatim)

**Q0 (90%).** "Valid run: tools build, both controls pass, all 9 SAT controls are found and
verified." **HELD.** Tools built, `controls_ok` true, 9 of 9 SAT controls verified.

**Q1 (97%).** "No main instance is SAT." **HELD.** `sat_found` is empty and no proof was rejected.

**Q2 (70%).** "All 81 main instances are certified by the stagecore encoder, so mu* >= 7 is
certified (`potential_certified` true, `mu_star_certified_lower_bound` "7")." **FAILED.**
80 of 81 certified by stagecore. The one that is not, A1 -> U1 at s = 8 ("is there a layer from
plain bits A1 to code U1 with at most 8 gates?"), was not certified by either encoder.

**Q3 (80%).** "All 72 instances with s <= 7 are certified by at least one encoder." **HELD.**
9 + 18 + 27 + 18 = 72 of 72.

**Q4 (45%).** "The enc2 encoder certifies at least 72 of the 81." **HELD.** 73.

**Q5 (60%).** "The largest certified stagecore proof is under 2 GB." **HELD.** 415,240,560 bytes
(about 0.39 GiB).

| prediction | p | outcome | Brier |
|---|---|---|---|
| Q0 | 0.90 | held | 0.0100 |
| Q1 | 0.97 | held | 0.0009 |
| Q2 | 0.70 | failed | 0.4900 |
| Q3 | 0.80 | held | 0.0400 |
| Q4 | 0.45 | held | 0.3025 |
| Q5 | 0.60 | held | 0.1600 |

Mean Brier 0.1672 (1.0034 / 6), against 0.25 for always saying 50%.

## What is now certified, and what is not

- 80 of the 81 inequalities cost(C -> C') >= 7 + phi(C') - phi(C) are now backed by binary LRAT
  proofs that the formally verified checker cake_lpr accepted ("s VERIFIED UNSAT"); 73 of them by
  two independent encoders.
- The missing one is exactly the one the bound needs. With phi = 0 / 1 / 2 on the A / J / U codes,
  any cycle of codes that uses A1 -> U1 once and then returns to A1 in m layers by certified
  steps has at least c + 7m - 2 gates in m + 1 layers, where c is the certified lower bound on
  A1 -> U1. Today c is only trivial, so the job's Karp value (0 for every uncertified entry) is
  5/2 per layer, from the cycle A1 -> U1 -> A1 (0 + 5). If A1 -> U1 >= 8 were certified, the
  cycle A1 -> U1 -> J1 -> A1 (8 + 6 + 6) would still allow 20/3 < 7. **The certified layered
  bound 3.5n - 7 needs A1 -> U1 >= 9 itself**, which search 4 found by a solver run without a
  proof (A1 -> U1 = 9 exactly; a 9-gate layer exists).
- So the statement "layered s* circuits with two carry wires need 3.5n - 7 gates" stays
  conditional on one uncertified UNSAT answer (A1 -> U1 at 8 gates). Everything else it uses is
  certified.

## Next

A focused, pre-registered job, sstar-a1u1-v1 ([PLAN-SSTAR-A1U1-2026-12-06.md](PLAN-SSTAR-A1U1-2026-12-06.md)),
attacks only this instance: the whole CNF with an 8-hour limit and, in parallel, cube-and-conquer
in which every cube needs its own verified LRAT proof and the cubes are checked to cover every
assignment. The Blade replication of sstar-cert-v1 may also certify it on a faster CPU.
