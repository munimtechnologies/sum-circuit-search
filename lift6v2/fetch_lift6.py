# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Download brute.py, enc2.py and enc_ext2.py from tag v0.2.22 of the public
repository github.com/munimtechnologies/sum-circuit-search into this folder and
write fetched.json with each file's SHA-256. job_lift6.py compares the hashes
with its pins (the values cert14-v1 recorded) and refuses to grade on a
mismatch. Exits 1 if a file could not be downloaded. Standard library only."""
import hashlib
import json
import os
import sys
import time
import urllib.request

BASE = "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/v0.2.22/"
NAMES = ("brute.py", "enc2.py", "enc_ext2.py")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out, bad = {}, 0
    for name in NAMES:
        data = None
        for attempt in range(5):
            try:
                with urllib.request.urlopen(BASE + name, timeout=60) as resp:
                    data = resp.read()
                break
            except Exception as exc:
                print("WAIT %s attempt=%d %r" % (name, attempt + 1, exc), flush=True)
                time.sleep(10 * (attempt + 1))
        if data is None:
            bad += 1
            out[name] = {"ref": None}
            continue
        with open(os.path.join(here, name), "wb") as fh:
            fh.write(data)
        h = hashlib.sha256(data).hexdigest()
        out[name] = {"ref": "v0.2.22", "sha256": h, "bytes": len(data)}
        print("%s v0.2.22 %s %d" % (h, name, len(data)), flush=True)
    with open(os.path.join(here, "fetched.json"), "w") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
    print("FETCH fetched=%d failed=%d" % (len(NAMES) - bad, bad), flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
