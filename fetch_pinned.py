# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Downloads the published code job sstar-cert-v1 imports, UNCHANGED, from the
repository at a pinned commit into the current folder, and writes their sha256
to fetch-sha256.json (also copied to /out when it exists).

python fetch_pinned.py
"""
import hashlib
import json
import os
import sys
import time
import urllib.request

COMMIT = "1220676b1a404740f9914ccbbc4412e349eb351b"
BASE = "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/%s/" % COMMIT
FILES = ["stagecore.py", "enc2.py", "job_cert.py", "brute.py"]


def main():
    hashes = {}
    for f in FILES:
        for attempt in range(5):
            try:
                with urllib.request.urlopen(BASE + f, timeout=60) as r:
                    data = r.read()
                break
            except Exception as exc:
                print("[fetch] %s attempt %d failed: %s" % (f, attempt + 1, exc), flush=True)
                time.sleep(30)
        else:
            sys.exit("could not download " + f)
        with open(f, "wb") as fh:
            fh.write(data)
        hashes[f] = hashlib.sha256(data).hexdigest()
        print("[fetch] %s %s" % (f, hashes[f]), flush=True)
    rec = {"commit": COMMIT, "base": BASE, "sha256": hashes}
    with open("fetch-sha256.json", "w") as fh:
        json.dump(rec, fh, indent=1)
    if os.path.isdir("/out"):
        with open("/out/fetch-sha256.json", "w") as fh:
            json.dump(rec, fh, indent=1)


if __name__ == "__main__":
    main()
