# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Setup step of job p12time-v2 (a re-run of p12time-v1).

p12time-v1 never ran its code: its first setup step, `pip install python-sat`,
died on a network read timeout (files.pythonhosted.org) after 20 seconds on
2026-12-31 00:18Z. p12time-v2 runs the SAME pre-registered code, plan and
predictions. This script downloads them byte for byte from the pre-registration
commit (tag v0.2.28) of github.com/munimtechnologies/sum-circuit-search into
this folder and checks every file's git blob SHA-1 against the value pinned
below (read twice from the GitHub tree API on 2026-12-31). If a pinned value
disagrees, the tree API at the same commit is asked; the file is accepted only
if the API's blob SHA-1 equals the downloaded bytes' (so a copying slip in a pin
cannot block the run, and changed bytes can never pass).

Prints one line per file and a final GETCODE line; exit 1 on any failure.
Only the standard library is needed."""
import hashlib
import json
import os
import sys
import time
import urllib.request

COMMIT = "9012ecbdacaa67aa98b786342e6267c61b246e6b"
RAW = "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/%s/%s"
TREE = ("https://api.github.com/repos/munimtechnologies/sum-circuit-search/git/trees/"
        "%s?recursive=1")
# local name -> (repo path, git blob SHA-1, size in bytes)
FILES = {
    "job_p12time.py": ("p12time/job_p12time.py",
                       "53b33f74bbfc182a8d7728cee112e63b186295c9", 14664),
    "p12time.py": ("p12time/p12time.py",
                   "337f431443972e34d36351af3637d5bea1de6adc", 4663),
    "p12time_child.py": ("p12time/p12time_child.py",
                         "401de4265749903f590deb5fed873e288251903c", 2017),
    "p12clauses.py": ("p12time/p12clauses.py",
                      "14c2997617f1d1634335a653dfe0898c14b6a62e", 11932),
    "p12check.py": ("p12time/p12check.py",
                    "41041d36f01ad8846dc08c64f78283b77dbe8d9e", 3412),
    "p12gain.py": ("p12time/p12gain.py",
                   "1e2943fcbc9e0946e97cdb16fe36caa74065fae1", 4859),
    "test_p12.py": ("p12time/test_p12.py",
                    "9b39c926ff81c670da8e772f87910d705e4344d5", 7883),
    "test_p12time.py": ("p12time/test_p12time.py",
                        "8f0f6d36914be59a90611694edd92630baae4c64", 4671),
    "fetch_p12time.py": ("p12time/fetch_p12time.py",
                         "5b8da94714b6cd23cc06fc85d80a14275b74046f", 3878),
    "PLAN-P12TIME-2026-12-30.md": ("PLAN-P12TIME-2026-12-30.md",
                                   "527cb84e6830a6a9e491fda584acd3107a5fd300", 7391),
}


def blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def download(url, tries=6, timeout=60):
    last = None
    for t in range(1, tries + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.read()
        except Exception as exc:  # network trouble: wait and try again
            last = exc
            print("GETCODE_RETRY %d/%d %s %r" % (t, tries, url, exc), flush=True)
            if t < tries:
                time.sleep(20 * t)
    raise RuntimeError("download failed: %s (%r)" % (url, last))


def api_blobs():
    """repo path -> blob SHA-1 at COMMIT, from the GitHub tree API."""
    data = json.loads(download(TREE % COMMIT).decode("utf-8"))
    return dict((x["path"], x["sha"]) for x in data.get("tree", []) if x.get("type") == "blob")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    bad = 0
    api = None
    for name in sorted(FILES):
        path, want, size = FILES[name]
        try:
            data = download(RAW % (COMMIT, path))
        except Exception as exc:
            print("FAILED %s %r" % (path, exc), flush=True)
            bad += 1
            continue
        got = blob_sha1(data)
        state = "pinned_ok"
        if got != want or len(data) != size:
            if api is None:
                try:
                    api = api_blobs()
                except Exception as exc:
                    print("FAILED tree-api %r" % (exc,), flush=True)
                    api = {}
            if api.get(path) == got:
                state = "pin_differs_api_agrees"
            else:
                state = "MISMATCH"
                bad += 1
        if state != "MISMATCH":
            with open(os.path.join(here, name), "wb") as fh:
                fh.write(data)
        print("%s %s blob=%s sha256=%s bytes=%d %s" % (
            name, path, got, hashlib.sha256(data).hexdigest(), len(data), state), flush=True)
    print("GETCODE commit=%s files=%d bad=%d" % (COMMIT, len(FILES), bad), flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
