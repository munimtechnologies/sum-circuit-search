# Running the frozen jobs on a second machine: grading rules fixed before any result (2026-12-03)

Apache-2.0 (text CC BY 4.0). Made with AI agents working in MV2's name (MV2, Munim, Inc.,
mv2@munimtech.com). No human has checked this note yet.

## Why

`f51-direct-v1` (queued 2026-11-26) and `circuit-cert-v1` (queued 2026-12-02) are still waiting in MV2's
shared compute queue, with a few hundred jobs ahead of them. Both are small: 1 CPU, with 1 GB and 2 GB of
memory. So the **same frozen code** is also being started on MV2's Inspiron computer (Ubuntu, Intel
i5-2430M, a shared and slower CPU) as low-priority processes outside the container. The queued jobs stay
in the queue unchanged.

## What is run

The files are taken from this repository at commit `313ccf466d8a9140586655c2674ef3d1780eb163`:
- `job_f51.py`, `test_f51.py`, `stagecore.py`, `sum6rules.py`;
- `job_cert.py`, `enc2.py`, `brute.py`, `test_cert.py`, `stagecore.py`.

Before the start, each job file's SHA-256 must equal the SHA-256 of the file filed with the queued job.
If one differs, that job is not started there. Each job runs with its default arguments and limits, after
its unit tests pass. The only exception is the directory arguments (`--out-dir`; for the certificate job
also `--tools-dir` and `--work-dir`).

## Rules, fixed now

1. Every run of the frozen code that **completes** is graded separately. The same grading plan applies
   (GRADING-PLAN-F51-2026-12-03.md, GRADING-PLAN-CERT-2026-12-03.md), with the same Brier score. The grade
   names the machine.
2. The run that completes first is the **primary** grade of the frozen predictions. The other is reported
   as a replication, with its own grade. Neither is chosen after the results are seen.
3. A SAT answer with a verified circuit, or an UNSAT answer, is a fact about the formula, whichever
   machine produced it. Two runs that decide the same instance differently (SAT vs UNSAT) are a **bug
   report**, not a result.
4. The limits are wall-clock. A slower, shared CPU buys less search in the same time, so a timeout on
   the second machine says even less than a timeout in the queue. Timeouts never count as UNSAT.
5. An "UNSAT" from a run outside the container is reported with its host and Python and PySAT versions.
   Like any UNSAT from these jobs, it is not called a proof until the CERT-PLAN.md pipeline has certified
   the same instance.
6. A run that is killed or lost before it completes is not graded. The queued job then decides.
