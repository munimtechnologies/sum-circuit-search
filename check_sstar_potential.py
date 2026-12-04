# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Check the potential certificate for search 4 (GRADE-SSTAR-2026-12-04.md).

Reads search 4's raw table (results/sstar-stage-search-v1/results.json: "codes2"
and "matrix") and checks, for all 81 pairs of 2-wire carry codes,

    lower(C -> C') >= 7 + phi(C') - phi(C),

where lower = the exact minimum when decided, else (largest size ruled out) + 1,
and phi = 0 for A codes, 1 for J codes, 2 for U codes. If every pair passes,
every cycle of layers costs at least 7 per layer (mu* >= 7). Stdlib only.

python check_sstar_potential.py [path/to/results.json]
"""
import json
import os
import sys

PHI = {"A0": 0, "A1": 0, "A2": 0, "J0": 1, "J1": 1, "J2": 1, "U0": 2, "U1": 2, "U2": 2}
DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results", "sstar-stage-search-v1", "results.json")


def lower(entry):
    if entry.get("min") is not None:
        return entry["min"]
    return entry["none_up_to"] + 1


def check(data):
    labels = [c["label"] for c in data["codes2"]]
    rows = []
    for i, a in enumerate(labels):
        for j, b in enumerate(labels):
            e = data["matrix"][i][j]
            need = 7 + PHI[b] - PHI[a]
            lb = lower(e)
            rows.append({"from": a, "to": b, "lower": lb, "exact": e.get("min") is not None,
                         "need": need, "slack": lb - need, "ok": lb >= need})
    return labels, rows


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    path = argv[0] if argv else DEFAULT
    with open(path) as fh:
        data = json.load(fh)
    labels, rows = check(data)
    bad = [r for r in rows if not r["ok"]]
    print("codes:", " ".join(labels))
    for r in rows:
        print("%s -> %s: lower %d%s, need %d, slack %d" % (
            r["from"], r["to"], r["lower"], "" if r["exact"] else " (bound)",
            r["need"], r["slack"]))
    print("pairs %d, failing %d" % (len(rows), len(bad)))
    print("CERTIFICATE_OK" if not bad and len(rows) == 81 else "CERTIFICATE_FAILS")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
