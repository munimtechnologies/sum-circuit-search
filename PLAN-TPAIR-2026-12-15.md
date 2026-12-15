# Plan (pre-registered): job tpair-v1, the exact size of T = 2y + x0 + x1 + x2 + x3

2026-12-15. Written by AI agents working in MV2's name (MV2, Munim, Inc.) before the job ran. The code
was written and traced by hand without being run (the agents that wrote it have no shell). Apache-2.0
(code) / CC BY 4.0 (text). No human expert has checked this.

## 1. Why this job

SUM_6, the binary count of six bits, needs 14 to 16 two-input gates. Both search families for a 14-gate
circuit are stuck on plain SAT solving (GRADE-U2STAR2-2026-12-14.md, GRADE-CASEB-R1-2026-12-15.md,
GRADE-CASEBCUBE-2026-12-15.md), and a cube-and-conquer pilot (PLAN-CNCPILOT-2026-12-15.md) is waiting
for a machine. The other way forward is new provable restrictions.

[THEORY-SUM6-PAIR-2026-12-15.md](THEORY-SUM6-PAIR-2026-12-15.md) gives one: set two inputs of SUM_6
equal. The circuit then computes T(y; x0..x3) = 2y + x0 + x1 + x2 + x3, and a gate x XOR y together with
all its readers vanishes (Lemma P). **If T needs 12 gates**, every XOR of two inputs in a 14-gate SUM_6
circuit is read exactly once, there is no half adder on two inputs, and three more restrictions hold
(Corollary P12). If T needs only 11, almost nothing follows. Known so far: 10 <= size(T) <= 12.

By Theorem T of that note, size(T) = 12 if and only if two small families are empty. This job searches
both. It does not touch SUM_6.

## 2. What runs

Code: `tpair.py` (standard library + `extcore.py`), `job_tpair.py`, `test_tpair.py`, `fetch_tpair.py`.
The encoder is the released `extcore.Ext` of tag v0.2.21, unchanged; the job only sets `max_sources`
and, for TB, adds unit clauses that fix the flip source.

| step | instance | limit | expected |
|---|---|---|---|
| K1 | Ext(2,4,2; 0->1), one source | 600 s | SAT (a 5-gate full adder whose new input is read once; member in `tpair.K1_MEMBER`) |
| K2 | Ext(2,3,2; 0->1), one source | 600 s | UNSAT (a member would lift to a 4-gate full adder) |
| K3 | Ext(4,8,3; 1->2), two sources | 3,600 s | UNSAT (a member would lift to a 10-gate F(5,1); G(5,1) >= 12) |
| K4 | Ext(4,10,3; 0->2), two sources | 3,600 s | SAT (the 12-gate circuit for T of Lemma T1; member in `tpair.W_MEMBER`) |
| TA | Ext(4,9,3; 0->2), at most two sources, whole | 10,800 s | the question |
| TB-00 .. TB-13 | Ext(4,10,3; 0->2), one source, cube "the source is signal s" | 3,600 s each | the question |

All steps go through one pool of 4 workers in that order; each solve is a child process killed at its
limit. Worst case about 5 hours of wall time. Solver: CaDiCaL 1.9.5 (PySAT `cadical195`). Machine: a
sealed python:3.12 container with 4 CPUs and 2 GB on one of MV2's machines (not pinned).

Before the solves the job runs the unit tests and checks the hand-written 12-gate circuit on all 32
rows; both results are recorded and neither stops the solves. Every model is lifted to a circuit for T
(or for the control's target) and checked on every row by two evaluators that share no code. The two
main CNFs are written to `out/instances/` for later certificate runs.

## 3. Verdict rules (in `tpair.verdicts`, frozen)

- `tests`: `TESTS_OK` or `TESTS_FAILED`. `bug`: `BUG_UNVERIFIED_CIRCUIT` if any model fails a check.
- `control`: `CONTROL_OK` if K1 and K4 give checked circuits and K2 and K3 are UNSAT; `CONTROL_FAILED_...`
  for an opposite answer; `CONTROL_INCONCLUSIVE_...` for a timeout or error.
- `t`, with "best" the fewest gates of any checked circuit for T (K4, TA, TB cubes, the hand circuit):
  - `T_EQ_10` if best = 10 (size(T) >= 10 is Lemma T1);
  - `T_EQ_11` if best = 11 and TA is UNSAT (TA empty gives size(T) >= 11); `T_LE_11` if best = 11 otherwise;
  - `T_EQ_12` if TA and all 14 TB cubes are UNSAT and best = 12;
  - `T_GE_11` if TA is UNSAT but some TB cube is unanswered; `T_OPEN` otherwise;
  - `T_UNRELIABLE` for a conflict or a bad model; `CONFLICT_T_LE_9` if best <= 9.
  - A verdict that rests on an UNSAT answer gets `_BUT_CONTROLS_NOT_OK` unless `control = CONTROL_OK`
    and there is no `bug`.

A timeout is not an answer. If the run is stopped from outside, the steps already written to
`results-tpair.json` are graded by the same rules.

## 4. Predictions (frozen now)

| id | statement | probability |
|---|---|---|
| S0 | `tests = TESTS_OK`, the hand circuit checks, `control = CONTROL_OK` and no `bug` | 0.72 |
| S1 | TA is answered (SAT or UNSAT) within its limit | 0.78 |
| S2 | TA is UNSAT | 0.55 |
| S3 | all 14 TB cubes are answered | 0.30 |
| S4 | `t = T_EQ_12` | 0.18 |
| S5 | a circuit for T with at most 11 gates is found (`T_LE_11`, `T_EQ_11` or `T_EQ_10`) | 0.25 |
| S6 | `t = T_EQ_10` | 0.02 |

Why these numbers. We think size(T) = 12 is more likely than not (about 0.6): both natural
constructions cost 12 (SUM_4 plus three gates; "full adder, half adder" plus a five-gate full adder on
the carries), but SUM_5 = 11 already beat the natural 12 by one gate, so 11 is far from excluded. TA is
the same size as the instance behind G(5,1) >= 12, which took 4,215 s with proof logging on another
solver version, so a 10,800 s limit should usually be enough. TB has one more gate; we do not know how
much the single flip source helps, and expect several cubes to time out at 3,600 s. The code has never
run, so S0 is well below 1.

## 5. What each outcome leads to

- `T_EQ_12`: LRAT certificates for TA and the TB cubes and the second encoder (as for G(5,1) >= 12); an
  independent review of Lemmas P, T2 and T3; then encode (P1)-(P5) in the U2* and CaseBX families and
  measure them on a sample of sub-cubes before any long run.
- `T_GE_11`: longer runs, or deeper cubes, for the TB cubes left open only.
- `T_LE_11`, `T_EQ_11`, `T_EQ_10`: hand-check the circuit. Corollary P12 is then false as a tool, and
  this lead is closed for SUM_6; the size of T is recorded as a small result of its own.
- `T_OPEN`: TA alone on a second machine with a longer limit.
- A failed control, a failed test or `bug`: fix under a new job name; nothing is claimed.

Whatever the verdict, nothing is claimed about SUM_6 from this job: it stays 14 to 16.

## 6. Prior art (checked 2026-12-15)

No published exact size for 2y + x0 + x1 + x2 + x3 over the full binary basis was found; setting two
inputs equal is a classical step in gate elimination (Stockmeyer 1977; survey arXiv:2603.24319) and is
not new. No published value or lower bound for SUM_6 above 14 (arXiv:2102.12579 gives a 16-gate
circuit and SUM_5 = 11).
