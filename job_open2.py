# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Search 1c: 4 hours per size step for the 10 shapes the solver can still close.

Search 1b (job sum-open-shapes-v1, graded in GRADE-OPEN-2026-12-04.md) closed 4 more of
the 22 one-column shapes that search 1 left open. 14 remain open
(results/open22-status-2026-12-04.json). Four of them have binary outputs
P@0+P@1+P@2 and depend only on size(SUM_6), so they are left out. This job reruns the
other 10 with longer limits.

It runs search 1b's job_open.py UNCHANGED (which runs search 1's exact code, downloaded
from the v0.1.0 snapshot with sha256 recorded). The only change is the shape table:
OPEN2 below replaces job_open.OPEN before job_open.main() runs, so each shape starts at
the bound proved by search 1 and search 1b together, plus 1.

python job_open2.py --out-dir /out --minutes 1080 --step-timeout 14400 \
    --shape-budget 21600 --workers 4
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import job_open  # noqa: E402

# (inputs, outputs) -> largest size proved UNSAT by search 1 + search 1b
# (results/sum-open-shapes-v1/results.json "no_circuit_up_to"); id = open22.json id
OPEN2 = {
    ("P@0+P@0+P@0+P@0+D@0", "P@0+P@1+D@1"): 7,          # id 3,  s_max 8
    ("P@0+P@0+P@0+P@0+D@0", "P@0+P@0+D@1"): 7,          # id 4,  s_max 8
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@0+P@1+P@1"): 7,  # id 6,  s_max 8
    ("P@0+P@0+P@0+P@0+D@0", "D@0+D@1"): 8,              # id 10, s_max 9
    ("P@0+P@0+P@0+P@0+P@0+P@0", "D@0+P@1+P@2"): 8,      # id 11, s_max 9
    ("P@0+P@0+P@0+P@0+P@0+P@0", "D@0+P@1+P@1"): 8,      # id 12, s_max 9
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+D@0+P@2"): 8,      # id 14, s_max 9
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@1+D@1"): 7,      # id 15, s_max 9
    ("P@0+P@0+P@0+P@0+P@0+P@0", "P@0+P@0+D@1"): 7,      # id 16, s_max 9
    ("P@0+P@0+P@0+P@0+P@0+P@0", "D@0+D@1"): 8,          # id 19, s_max 10
}


def main():
    job_open.OPEN = OPEN2   # job_open.main() reads the module global at call time
    job_open.main()


if __name__ == "__main__":
    main()
