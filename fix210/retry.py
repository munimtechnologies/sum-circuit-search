# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Run a setup command again until it succeeds (job p12time-v2).

usage: python retry.py [--tries N] [--pause S] [--require FILE] [--label L] -- CMD ARGS...

A try succeeds when CMD exits 0 and, with --require, FILE exists afterwards
(build_march.py always exits 0, so its success is judged by the march_cu
binary being there). Between tries it waits S, 2S, 3S ... seconds. Exits 0 on
success, otherwise with the last exit code (1 when only the file is missing).
Only the standard library is needed."""
import argparse
import os
import subprocess
import sys
import time


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        print("usage: retry.py [--tries N] [--pause S] [--require FILE] [--label L] -- CMD",
              flush=True)
        return 2
    k = argv.index("--")
    ap = argparse.ArgumentParser()
    ap.add_argument("--tries", type=int, default=5)
    ap.add_argument("--pause", type=float, default=30.0)
    ap.add_argument("--require", default=None)
    ap.add_argument("--label", default="step")
    a = ap.parse_args(argv[:k])
    cmd = argv[k + 1:]
    if not cmd:
        print("retry.py: no command given", flush=True)
        return 2
    code = 1
    for t in range(1, a.tries + 1):
        print("RETRY %s try=%d/%d $ %s" % (a.label, t, a.tries, " ".join(cmd)), flush=True)
        try:
            code = subprocess.call(cmd)
        except OSError as exc:
            print("RETRY %s could not run: %r" % (a.label, exc), flush=True)
            code = 127
        if code == 0 and (a.require is None or os.path.isfile(a.require)):
            print("RETRY_OK %s try=%d" % (a.label, t), flush=True)
            return 0
        if code == 0:
            print("RETRY_MISSING %s %s" % (a.label, a.require), flush=True)
            code = 1
        if t < a.tries:
            time.sleep(a.pause * t)
    print("RETRY_FAILED %s tries=%d last_exit=%d" % (a.label, a.tries, code), flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
