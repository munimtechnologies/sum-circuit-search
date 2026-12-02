# Certified answers: every "no circuit exists" checked by a verified proof checker (added 2026-12-02)

Apache-2.0. Made with AI agents working in MV2's name (MV2, Munim, Inc., mv2@munimtech.com). No human has
checked this plan or its code yet. Written and committed **before** job `circuit-cert-v1` has run. Nothing
earlier in this repository is changed by it.

## Why

Every lower bound in this project is a SAT solver saying UNSAT. Readers have to trust three things: the
solver, the encoder that turns "is there a circuit with at most s gates?" into CNF, and the claim that
the right CNF was solved. If the searches answer the main question (does counting six bits need 14
gates? see THEORY-SUM6-ADDENDUM.md), an unchecked UNSAT will not be enough. This job builds the checking
pipeline first and runs it on small cases.

1. **Solver output is certified.** CaDiCaL (release `rel-2.1.3`, built from source) writes an LRAT proof
   for every UNSAT answer. The proof is checked by `cake_lpr` (commit `033aad5`), a checker whose
   correctness is proved in CakeML/HOL4 down to machine code (Tan, Heule and Myreen). Only the line
   `s VERIFIED UNSAT` counts. Factoring is turned off if this CaDiCaL version has it, so the proof stays
   plain LRAT.
2. **The encoder is doubled.** Each instance is encoded twice: by `stagecore.encode_relation` (the
   encoder of searches 4 to 6) and by `enc2.py`, written separately with no shared code and a different
   variable layout. It uses one selector per (gate, inputs, function) and one per (output, source,
   polarity), and has no per-row copies of gate inputs. Both CNFs must give the same answer, and both
   UNSAT answers must be certified.
3. **Tiny cases need no solver at all.** `brute.py` decides the 2- and 3-input cases by exhaustive search
   over truth tables. Its two prunings are proved sound in its docstring.
4. **Every SAT answer is re-checked** on every input row by `brute.check_circuit`, which shares no code
   with either encoder.

Model (both encoders, and brute.py): gates are any non-degenerate two-input gate normalised to output 0
on input 00; outputs may be any node or the constant, with free negation; unused gates are allowed, so
UNSAT at s means "no circuit with at most s gates".

## Instances (F(k, c) = c + number of ones among k bits, in binary; F(k, 0) = SUM_k)

| instance | known answer | why it is here |
|---|---|---|
| SUM_2 at 1 and 2, SUM_3 at 4 and 5 | UNSAT, SAT, UNSAT, SAT | half adder 2, full adder 5 |
| F(3,2) at 4 and 5 | UNSAT, SAT | a full adder with one output negated (5) |
| SUM_4 at 8 and 9 | UNSAT, SAT | size(SUM_4) = 9 |
| **F(4,1) and F(4,2) at 8** | **open** | size(F(4,1)) is 7, 8 or 9 (THEORY-SUM6-ADDENDUM.md) |
| F(4,1) at 9 | SAT | our 9-gate circuit (job_f51.py) |
| SUM_5 at 11 | SAT | 11-gate SUM_5 circuits exist |
| SUM_5 at 10 (stagecore only, 75 min) | UNSAT | size(SUM_5) = 11; measures how hard 5-input proofs are |
| F(5,1) at 10 (stagecore only, 75 min) | open | Lemma 0' consistency check K1 |
| F(5,1) at 11: CNF written and hashed only | open | UNSAT here proves size(SUM_6) >= 14 |

The F(5,1) at 11 CNF is put in the job's output as a standalone DIMACS file, so anyone can attack it with
any solver. Small instances get 20 minutes per solver call; proofs are capped at 3 GB and deleted after
checking (SHA-256 and size are kept). Every CNF's SHA-256 is recorded, and the code that writes it is in
this repository, so each file can be rebuilt and compared byte for byte.

Controls: the pigeonhole formula PHP(3,2) must be proved and verified, and an **empty** proof for it must
be **rejected** by the checker. Proofs are written as binary LRAT; if the pigeonhole control does not
verify in binary, the job switches to plain-text LRAT for the whole run and records which one it used.

## Frozen predictions (2026-12-02, before any run)

| id | statement | our probability |
|---|---|---|
| X1 | both controls pass | 95% |
| X2 | brute force agrees with the known answers on all six tiny instances | 97% |
| X3 | all nine known small instances are reproduced by both encoders: every UNSAT certified by cake_lpr, every SAT circuit verified | 75% |
| X4 | F(4,1) and F(4,2) at 8 are UNSAT for both encoders and both are certified, so size(F(4,1)) = size(F(4,2)) = 9 | 60% |
| X5 | no encoder conflict (one encoder SAT with a verified circuit, the other UNSAT) anywhere, and the duality F(4,1) ~ F(4,2) holds | 98% |
| X6 | SUM_5 at 10 is certified UNSAT within its 75 minutes | 30% |
| X7 | F(5,1) at 10 is certified UNSAT within its 75 minutes | 25% |

Grading rules, fixed now: a timeout or a proof over the cap proves nothing and counts against the
prediction that needed the answer. If X1 fails, every "certified" label from this run is void. An
encoder conflict or a rejected proof is a bug report, never a result. If X4 holds, Lemma 0' gives
size(F(5,1)) >= 11 with every computer step certified (the lemma itself is a hand proof); that is not
new as a bound on SUM_6, but it is the certified first link of the chain to S_6 >= 14.

## Prior art (searched 2026-12-02)

- Kulikov, Pechenev and Slezkin (arXiv:2102.12579) compute exact small circuit sizes with SAT solvers,
  including size(SUM_5) = 11; we found no proof certificates published with them.
- certlab (github.com/totobusnello/certlab, 2026) certifies minimum sizes with DRAT proofs checked by
  drat-trim, for single-output functions over AIG/XAG/MIG bases; its README says multi-output minimum
  sizes "rest on the solver's UNSAT answer".
- Lean-checked circuit lower bounds are active in 2026: Yianni and Allahyar (arXiv:2611.30887) give Lean
  proofs for their (17/7 - o(1))n bound for binary-encoded 3-SAT. LRAT certificates can be streamed into
  Lean theorems (Szeider, "Streaming LRAT Certificates into Lean Theorems", arXiv:2607.00815), which is
  the natural next step for the UNSAT answers here.
- cake_lpr (github.com/tanyongkiam/cake_lpr; Tan, Heule and Myreen) is a formally verified LRAT/LPR
  proof checker.

We found no published exact size for F(4,1) or F(5,1). We also found no multi-output exact circuit sizes
over the full binary basis whose lower bounds come with proofs checked by a formally verified checker
and cross-checked by two independent encoders. That is what this job adds. Its first new number would
be size(F(4,1)).

## Limits

The encoders themselves are not formally verified; two independent encoders and brute force on the tiny
cases reduce that risk but do not remove it. A Lean statement of the encoding is the next step (see the
README).

Files: `brute.py`, `enc2.py`, `job_cert.py`, `test_cert.py` (stdlib; the job also downloads
`stagecore.py` from this repository and builds CaDiCaL and cake_lpr from their public sources).
