# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Fetch the released encoder and tool code job cert14-v1 needs from tags of
github.com/munimtechnologies/sum-circuit-search (the same tags job tcert-v1
fetched on 2026-12-28). If a tag fetch fails, main is tried and that is
reported. Prints each file's SHA-256 and the ref it came from, and writes
fetched.json. The real identity check is done later by the job: the rebuilt
CNFs must have the SHA-256 recorded by the original certified runs.
Exit 1 only if some file could not be fetched at all."""
import hashlib
import json
import os
import sys
import time
import urllib.request

REPO = "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/%s/%s"
FILES = {
    "brute.py": "v0.2.22",
    "enc2.py": "v0.2.22",
    "stagecore.py": "v0.2.22",
    "job_cert.py": "v0.2.22",
    "enc_ext2.py": "v0.2.22",
    "test_enc_ext2.py": "v0.2.22",
    "job_f51cert.py": "v0.2.22",
    "extcore.py": "v0.2.21",
}


def fetch(url, dest, tries=3):
    last = None
    for i in range(tries):
        try:
            urllib.request.urlretrieve(url, dest)
            return
        except Exception as exc:  # retry, then give up
            last = exc
            time.sleep(5 * (i + 1))
    raise last


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = {}
    bad = 0
    for name in sorted(FILES):
        dest = os.path.join(here, name)
        got = None
        for ref in (FILES[name], "main"):
            try:
                fetch(REPO % (ref, name), dest)
                got = ref
                break
            except Exception as exc:  # try the next ref
                print("FAILED %s %s %r" % (ref, name, exc), flush=True)
        if got is None:
            bad += 1
            out[name] = {"ref": None}
            continue
        with open(dest, "rb") as fh:
            data = fh.read()
        h = hashlib.sha256(data).hexdigest()
        out[name] = {"ref": got, "wanted_ref": FILES[name], "sha256": h, "bytes": len(data)}
        print("%s %s %s %d" % (h, got, name, len(data)), flush=True)
    with open(os.path.join(here, "fetched.json"), "w") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
    print("FETCH fetched=%d failed=%d" % (len(FILES) - bad, bad), flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
