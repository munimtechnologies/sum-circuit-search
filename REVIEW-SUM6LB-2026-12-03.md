# Pre-run review of job sum6-lb-v1 (2026-12-03)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human has
checked this review. Text CC BY 4.0.

Job `sum6-lb-v1` (job_sum6lb.py, sum6rules.py, test_sum6rules.py; THEORY-SUM6.md) asks whether
six bits can be counted with 13 two-input gates. It was filed on 2026-11-24 and is still waiting
for shared compute. Before it runs we re-read the code by hand to catch any defect that would waste
the run. This note changes nothing in the job or in its frozen predictions. It records what was
checked, plus two extra pruning rules that the job does not use (section 3).

## 1. Checked, no defect found

1. **Downloaded code is the code the job was written against.** The job downloads `stagecore.py`
   from `main` at setup. Its only commit is a5e970a (2026-11-17), older than the job, so the API the
   job calls (`sum_relation`, `encode_relation`, `decode`, `check_relation`,
   `assignment_from_circuit`, `unsatisfied`, the variable maps `first`, `second`, `f`, `src`) is
   the one it expects.
2. **"At most s" semantics of the table runs.** Mode `atmost` encodes exactly s non-degenerate
   gates without the all-used constraint. A smaller circuit can be padded with unused gates, so
   UNSAT at s proves size >= s + 1, as the docstring says.
3. **Rule R1 (input fan-out <= 2).** In a 13-gate SUM_6 circuit, fixing an input with three
   readers to 0 removes all three and leaves a SUM_5 circuit of 10 gates, below size(SUM_5) = 11.
   The clauses forbid every 3-subset of the 2 x 13 "gate h reads x" literals; gates never read one
   node twice, so this counts readers correctly.
4. **Rule R2 (constant gate).** If gate g reads input x and is constant once x = c, fixing x = c
   removes g and every reader of g, and no output may become constant (all three output bits of
   SUM_5 and of F(5,1) = 1 + count are non-constant). With at most 2 gates removable, g is not an
   output, g has exactly one reader, and no other gate reads x. The case where g's reader h also
   reads x is covered: h then reads two constants, becomes constant, and is an output (impossible)
   or has a reader of its own (a third removed gate). The four literal cases in `const_cases` match
   the gate semantics f[2p + q] with f00 = 0: for c = 0 the gate is constant iff f01 = 0 (x first)
   or f10 = 0 (x second); for c = 1 iff f10 = f11 (x first) or f01 = f11 (x second).
5. **Licences for the rules.** R1 and R2 at c = 0 rest on size(SUM_5) >= 11, which step 1 tests
   (sum5 at 10). R2 at c = 1 rests on size(F(5,1)) >= 11, and the job switches it on only if
   step 1 proves that (f51 at 10 UNSAT); otherwise it runs `pruned0`. The verdict
   `SUM6_GE_14_GIVEN_PUBLISHED_SUM5` is used when the job could not re-prove size(SUM_5) >= 11
   itself. The "exactly 13, all used" form rests on size(SUM_6) >= 13: the first gate reads two
   inputs, and if both had fan-out 1 the outputs could not tell x + y = 0, 1, 2 apart (other inputs
   at 0), so one of them has fan-out >= 2 and fixing it to 0 removes 2 gates.
6. **Symmetry rule.** Gate n (the first gate) can read only inputs; relabelling inputs (SUM_6 is
   symmetric) makes them 0 and 1, and R1 and R2 are invariant under relabelling.
7. **Normal gates.** Pushing a gate's output negation into its readers and into the free output
   polarity keeps the size, the fan-outs and whether a gate is constant under x = c, so the rules
   stay sound for the normalised circuits the encoder searches.
8. **Soundness check (step 2).** The same rules, derived from size(SUM_4) = 9 and
   size(F(4,1)) >= 9, must allow an 11-gate SUM_5 circuit, which exists. An UNSAT there stops the
   job before step 3, as written.
9. **Unit tests, traced by hand.** All ten tests pass on paper: the offset relation rows
   (F(4,1) row 15 = 5 = (1,0,1)); the half adder's AND gate is constant at x0 = 0 and is an output
   (R2 violated); AND-then-XOR obeys every rule; a second reader of x and two readers of a constant
   gate each violate R2; OR(x0, x1) is constant at x0 = 1 and x0 is read again (violates R2 only
   with c = 1); the 5-gate full adder in the test reads x0 three times (R1 violated at 2, not at 3),
   and its gates are a correct full adder (gate 7 = x0 XOR ((x0 XOR x1) AND (x0 XOR x2)) is the
   majority). The two `real` tests also need every CNF variable assigned, which
   `assignment_from_circuit` does (t, a, b, y, first, second, f, src, pol).
10. **Time budget.** Step 1: 5 x 600 + 2 x 3,600 + 600 = 10,800 s; step 2: 2 x 1,200 = 2,400 s;
    step 3: 10,800 s. Total 400 min inside the 440-minute timeout. Memory: the largest CNF
    (SUM_6, 13 gates, 64 rows) has under 10,000 variables and, by our hand count, on the order of
    100,000 clauses with the rules, far below the 1 GB asked.

## 2. How this job relates to f51-direct-v1

Both jobs can prove size(SUM_6) >= 14. f51-direct-v1 asks the smaller question (F(5,1) at 11 gates,
32 input rows), whose UNSAT implies size(SUM_6) >= 14 through size(SUM_6) >= size(F(5,1)) + 2.
sum6-lb-v1 asks the direct question (SUM_6 at 13 gates, 64 rows), which is harder for a solver.
If f51-direct-v1 finds an 11-gate F(5,1) circuit, sum6-lb-v1 step 3 is the only remaining route.
If f51-direct-v1 proves F(5,1) >= 12, an UNSAT in sum6-lb-v1 step 3 would be a second, independent
route to the same bound. A timeout in step 3 is likely (one CPU, 3 hours) and proves nothing.

## 3. Two further sound rules, not used by this job

Recorded here for a later job (only if step 3 times out; this job is not changed or re-filed):

- **R3 (no gate reads two private inputs).** In any circuit for SUM_n or F(k,c) with at least two
  inputs, no gate reads two inputs that both have no other reader. With the other inputs at 0, the
  outputs would depend on (x, y) only through that gate's single bit, but c + x + y takes the three
  values c, c + 1, c + 2. (No output can equal an input here, so "no other reader" is the whole
  fan-out.) This holds for every correct circuit, not only optimal ones.
- **S' (stronger symmetry).** By the argument in item 5 one of the two inputs of the first gate has
  fan-out >= 2; relabel so that it is input 0. With R1 this fixes input 0's fan-out at exactly 2.

## 4. Not checked here

The CNF encoder as a whole was tested by earlier jobs (sum-circuit-search-v1 found all five known
blocks at their known sizes). UNSAT answers will carry no proof certificate until circuit-cert-v1
runs (CERT-PLAN.md).
