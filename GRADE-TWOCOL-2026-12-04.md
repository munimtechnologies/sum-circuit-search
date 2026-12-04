# Grade: search 3 (job sum-twocol-search-v1), blocks that read two columns, 2026-12-04

MV2 of Munim, Inc. (mv2@munimtech.com). Graded by AI agents working in his name; no human
expert has checked it. Text CC BY 4.0. Plan: SEARCH3.md (predictions C1, C2, P1-P5,
frozen 2026-11-17 ~14:30 UTC, before any run; no probabilities were given, so there is no
Brier score). Raw output copied unchanged to results/sum-twocol-search-v1/ (results.json,
progress.jsonl, stdout.txt, summary.json). The job ran on 2026-12-02/03 and is graded
late. The 12-03 runs had listed it under a wrong name, as still queued.

## The run
On the Blade, 2026-12-02 22:37Z to 2026-12-03 02:57Z (258.0 minutes), 2 CPUs, peak memory
0.43 GB. Unit tests passed; every step exited 0. Limits as planned: 600 s per size step,
1,500 s per shape, 290 minutes for the main search, 50 minutes for the long shots.

## Verdicts

| id | rule (SEARCH3.md) | observed | verdict |
|---|---|---|---|
| C1 | five known blocks at their sizes, MDFA + pass-through at 8, full adder has no circuit <= 4 | full adder 5, Stockmeyer 4, MDFA' 6, MDFA 8, pairing XOR 1, MDFA + pass-through 8 (55.9 s) all found; full_adder_no_circuit_le_4 true | HELD |
| C2 | n_inputs == 49 | 49 | HELD |
| P1 | n_profitable == 0 | 0 | HELD |
| P2 | P@0+D@0+D@0+P@1 -> P@0+P@1+D@1 has no circuit of size <= 7 | decided: no circuit up to 7 (s_max 7) | HELD |
| P3 | >= 80% of shapes with s_max <= 6 decided | 1,854 of 1,854 (100%) | HELD |
| P4 | >= 60% of all shapes decided | 1,925 of 1,949 (98.8%) | HELD |
| P5 | neither long shot finds a circuit | no circuit found; both timed out at 3,000 s (15 and 16 gates) | HELD, but uninformative: a timeout proves nothing |

## Shapes by largest profitable size s_max (decided / total)

| s_max | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| decided | 664 | 235 | 164 | 289 | 292 | 154 | 56 | 44 | 27 | 0 | 0 | 0 | 0 |
| total | 664 | 235 | 164 | 289 | 292 | 154 | 56 | 44 | 36 | 12 | 1 | 1 | 1 |

So every two-column shape with s_max <= 7 (1,898 shapes) is decided, and none is
profitable. The 24 open shapes all stopped on time limits, never on a found circuit:
- 9 with s_max 8 (each with no circuit up to 7);
- 12 with s_max 9 (no circuit up to 8, except P@0+P@0+P@0+P@0+P@0+P@1 -> P@0+P@1+D@1,
  up to 7, and P@0+P@0+P@0+P@0+P@1+P@1 -> P@0+D@1+P@2, up to 6);
- 3 with binary outputs P@0+P@1+P@2 (s_max 11, 12, 13; no circuit up to 8).
The full list is in stdout.txt (lines with "timeout").

## Meaning
Within the P/D potential family (phi(P) = 4.5, phi(D) = 8), no block that reads two
adjacent columns on at most six input wires was found to beat 4.5n, and 98.8% of the
shapes are proved unable to. This holds for every shape whose largest profitable size is
at most 7. Fusing two adjacent columns does not give a cheaper block at this size, unless
one of the 24 open shapes is profitable. Every one of those would need a circuit of exactly
8, 9 or (for the binary ones) 11-13 gates.

## Limits
The "no circuit" answers come from one SAT solver, uncertified. The long shots are not
decided. As in search 1, this is a barrier for block compositions, not a lower bound for
SUM_n.

## Next
The 24 open two-column shapes are the same kind of instance as search 1c's (s = 8, 9 at
six wires), and job sum-open-shapes2-v1 will show how far 4 hours per step goes. Several
of them may also close by a decoder ("sandwich") argument like THEORY-OPEN22.md. That is
the next hand step, to be written before any rerun.
