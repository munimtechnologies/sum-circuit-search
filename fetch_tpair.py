# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Fetch the released encoder this job reuses (extcore.py), from one tag of
github.com/munimtechnologies/sum-circuit-search, and print its SHA-256."""
import hashlib
import os
import sys
import urllib.request

TAG = "v0.2.21"
BASE = "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/%s/" % TAG
FILES = ("extcore.py",)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    bad = 0
    for f in FILES:
        dest = os.path.join(here, f)
        try:
            urllib.request.urlretrieve(BASE + f, dest)
            with open(dest, "rb") as fh:
                data = fh.read()
            print("%s %s %d" % (hashlib.sha256(data).hexdigest(), f, len(data)), flush=True)
        except Exception as exc:  # report and go on, then fail at the end
            print("FAILED %s %r" % (f, exc), flush=True)
            bad += 1
    print("TAG %s fetched=%d failed=%d" % (TAG, len(FILES) - bad, bad), flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
