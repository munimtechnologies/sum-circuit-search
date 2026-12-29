# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Fetch the released code job tcert-v1 reuses from tags of
github.com/munimtechnologies/sum-circuit-search:
  * the published encoder and tpair's files exactly as tpair-v1 and
    tpairdeep-v1 ran them (their SHA-256 was printed in those jobs' CODE lines);
  * the second encoder, its tests, and the proof tools (CaDiCaL 2.1.3 + cake_lpr
    build and run helpers) exactly as released at v0.2.22 (job f51-cert-v1 used
    them; their hashes are printed here and recorded by the job).
Print each file's SHA-256 and, where an earlier hash exists, whether it matches.
Retries each download 3 times. Exit 1 only if a download fails."""
import hashlib
import os
import sys
import time
import urllib.request

REPO = "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/%s/%s"
# file -> (tag, SHA-256 printed by an earlier job, or None)
FILES = {
    "extcore.py": ("v0.2.21", "729de04e022f872966081a84cbacf8a161e4c39e883d28eca811a2e3ffc6482f"),
    "tpair.py": ("v0.2.22", "4917c4d14f35dbd89711a38d1c41ad3e875e20b28fb7c8f510fe7d69ff6fb6a3"),
    "job_tpair.py": ("v0.2.22", "6bdc6cb122e53586a8f026039ad8147ff89878c7025df03e38f6e5266055286a"),
    "enc_ext2.py": ("v0.2.22", None),
    "test_enc_ext2.py": ("v0.2.22", None),
    "job_f51cert.py": ("v0.2.22", None),
    "job_cert.py": ("v0.2.22", None),
    "brute.py": ("v0.2.22", None),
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
    bad = 0
    differ = 0
    for name in sorted(FILES):
        tag, want = FILES[name]
        dest = os.path.join(here, name)
        try:
            fetch(REPO % (tag, name), dest)
            with open(dest, "rb") as fh:
                data = fh.read()
            h = hashlib.sha256(data).hexdigest()
            if want is None:
                same = "no_earlier_hash"
            else:
                same = str(h == want)
                differ += 0 if h == want else 1
            print("%s %s %s %d earlier_match=%s" % (h, tag, name, len(data), same), flush=True)
        except Exception as exc:  # report and go on, then fail at the end
            print("FAILED %s %s %r" % (tag, name, exc), flush=True)
            bad += 1
    print("FETCH fetched=%d failed=%d differ_from_earlier=%d" % (len(FILES) - bad, bad, differ),
          flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
