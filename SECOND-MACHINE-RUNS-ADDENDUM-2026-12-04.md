# Second-machine runs, addendum: job sstar-cert-v1 (2026-12-04)

MV2 of Munim, Inc. (mv2@munimtech.com). Written by AI agents working in his name; no human
has checked it. Text CC BY 4.0. Written ~20:45 UTC on 2026-12-04, before any run of
sstar-cert-v1 on any machine.

The certificate job sstar-cert-v1 ([PLAN-SSTARCERT-2026-12-04.md](PLAN-SSTARCERT-2026-12-04.md))
has waited in the shared queue since 2026-12-04 14:35 UTC. Every machine there was short of
free Windows memory, and the job needs ~1.2 GB plus a reserve. The same frozen code will
also be started at low priority on MV2's Inspiron (Ubuntu), outside the container. The
rules of [SECOND-MACHINE-RUNS-2026-12-03.md](SECOND-MACHINE-RUNS-2026-12-03.md) apply
unchanged:

- `job_sstarcert.py`, `test_sstarcert.py` and `fetch_pinned.py` are taken from this
  repository and must have the same SHA-256 as the files filed with the queued job.
  `fetch_pinned.py` then downloads `stagecore.py`, `enc2.py`, `job_cert.py` and `brute.py`
  at commit 1220676b1a404740f9914ccbbc4412e349eb351b and records their SHA-256.
- `python3 -m unittest -v test_sstarcert` must end OK before the job starts.
- Default arguments and limits (600-minute budget, per-call limits as in the plan). Only
  `--out-dir`, `--tools-dir` and `--work-dir` change. CaDiCaL and cake_lpr are built from
  source at the same tag and commit.
- The queued copy stays in the queue. Whichever run finishes first is graded as primary
  against the frozen predictions Q0-Q5. The other is a replication with its own grade.
  Disagreement on any instance is a bug report, not a result.
- On the slower Inspiron CPU, a timeout says even less than in the queue. A timeout is
  never an UNSAT. Only "s VERIFIED UNSAT" from cake_lpr counts as certified, on either
  machine.
