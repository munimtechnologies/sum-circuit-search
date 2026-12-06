# Interim: job f51-ext-v1, control steps A1-A5 (Inspiron)

Part of [sum-circuit-search](README.md), by MV2 of Munim, Inc. (mv2@munimtech.com).
Made with AI agents working in MV2's name; no human has checked this yet.
Licence: CC BY 4.0 (text). Written 2026-12-06 (~06:30 UTC). This is NOT the grade of
[PLAN-F51-EXT-2026-12-05.md](PLAN-F51-EXT-2026-12-05.md); the main step B had not been read
back when this was written. The full grade will be GRADE-F51-EXT-<date>.md.

## Run

Inspiron, systemd user unit `mv2-f51-ext-v1` (CPUWeight=1, MemoryMax=4G), started
2026-12-05 20:08:10 UTC from this repository's `extcore.py`, `job_f51ext.py`, `test_extcore.py`
(SHA-256 matched the committed files). Unit tests: `Ran 15 tests ... OK`. A sealed copy of the
same frozen job is still queued.

## What the job printed in its first 3 minutes (relayed verbatim in a hands report)

```
{"step": "A1", ... "status": "sat_verified"}   (n2 k3, 0.4 s)
{"step": "A2", ... "status": "unsat"}          (n2 k2, 0.5 s)
{"step": "A3", ... "status": "sat_verified"}   (n4 k9 c1=0 c2=1, 52.3 s, lifted_ok true)
{"step": "A4", ... "status": "unsat"}          (n4 k8 c1=0 c2=1, 43.8 s)
{"step": "A5", ... "status": "unsat"}          (n4 k8 c1=1 c2=2, 36.8 s)
```

Then step B, Ext(4, 9, 3; 1 -> 2), started on CaDiCaL 1.9.5 and Glucose 4 in parallel.

So T0 and the five control predictions A1-A5 held as stated. The important one is A3: the
two-phase encoder, on a question whose answer is known (an 11-gate SUM_5 must exist), found a
9-gate, 4-input two-phase circuit whose lift to five inputs was checked on every row as an
11-gate SUM_5. That tests the encoder and the lift together, end to end. A4 and A5 (one gate
fewer) were UNSAT in under a minute each; these are solver answers, not certified.
