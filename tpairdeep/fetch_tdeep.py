# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Fetch the released code job tpairdeep-v1 reuses from tags of
github.com/munimtechnologies/sum-circuit-search: the encoder (extcore.py) and
tpair's own files exactly as job tpair-v1 ran them, and the cube-and-conquer
helpers exactly as job cncdeep-v1 ran them. Print each file's SHA-256 and
whether it equals the hash printed in that job's CODE line.
Exit 1 only if a download fails."""
import hashlib
import os
import sys
import urllib.request

REPO = "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/%s/%s"
# file -> (tag, SHA-256 printed by tpair-v1 or cncdeep-v1)
FILES = {
    "extcore.py": ("v0.2.21", "729de04e022f872966081a84cbacf8a161e4c39e883d28eca811a2e3ffc6482f"),
    "tpair.py": ("v0.2.22", "4917c4d14f35dbd89711a38d1c41ad3e875e20b28fb7c8f510fe7d69ff6fb6a3"),
    "job_tpair.py": ("v0.2.22", "6bdc6cb122e53586a8f026039ad8147ff89878c7025df03e38f6e5266055286a"),
    "cncpilot.py": ("v0.2.22", "5b18f03a03b93d414f013e6e323a8181e1b036739d48ae336e56df3866ca75df"),
    "job_cncpilot.py": ("v0.2.22", "d4668aac200a64d6e9cd88d0173b7a6e28526fc5d509d5b145018a8d5b36a0f6"),
    "build_march.py": ("v0.2.22", "ab7da391deddec8a81e7d6c6eb96919aedffdb1308b90162589b113f94e9490c"),
}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    bad = 0
    differ = 0
    for name in sorted(FILES):
        tag, want = FILES[name]
        dest = os.path.join(here, name)
        try:
            urllib.request.urlretrieve(REPO % (tag, name), dest)
            with open(dest, "rb") as fh:
                data = fh.read()
            h = hashlib.sha256(data).hexdigest()
            same = h == want
            differ += 0 if same else 1
            print("%s %s %s %d earlier_match=%s" % (h, tag, name, len(data), same), flush=True)
        except Exception as exc:  # report and go on, then fail at the end
            print("FAILED %s %s %r" % (tag, name, exc), flush=True)
            bad += 1
    print("FETCH fetched=%d failed=%d differ_from_earlier=%d" % (len(FILES) - bad, bad, differ),
          flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
