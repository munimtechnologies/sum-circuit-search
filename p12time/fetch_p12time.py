# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Fetch the released code job p12time-v1 reuses from
github.com/munimtechnologies/sum-circuit-search: the encoders and checkers
of v0.2.20, the cube-and-conquer pilot of v0.2.22, cncdeep-v1 of v0.2.23
(the same files and pinned SHA-256 as pcut-v1's fetch_pcut.py) and pcut-v1's
independent checker and clause module of v0.2.27 (pcut.py is used only by the
cross-encoding test). Print each file's SHA-256; exit 1 if a download fails
or a pinned hash differs."""
import hashlib
import os
import sys
import urllib.request

REPO = "https://raw.githubusercontent.com/munimtechnologies/sum-circuit-search/%s/%s"
# local name -> (tag, repo path, pinned SHA-256 or None)
FILES = {
    "extcore.py": ("v0.2.20", "extcore.py",
                   "729de04e022f872966081a84cbacf8a161e4c39e883d28eca811a2e3ffc6482f"),
    "job_sum6ub.py": ("v0.2.20", "job_sum6ub.py",
                      "d30398008b7b526a65972597d788de8551e631b1cdc511142c7e4c0ba5b2c7ce"),
    "u2star.py": ("v0.2.20", "u2star.py",
                  "0716b9a7c936c9a65514a5382e59c5f639f74c404f837d394b9fa9eb0a03c8db"),
    "job_u2star.py": ("v0.2.20", "job_u2star.py",
                      "79736a7e7c7fc702754afa8eb3a99f8355a2d08a84465548640a953c157dc181"),
    "u2star2.py": ("v0.2.20", "u2star2.py",
                   "ebdb36a9d71f4e635c4a40d591c99a378a33611e25f4e2bf55711d0dd026683e"),
    "job_u2star2.py": ("v0.2.20", "job_u2star2.py",
                       "fc4ad39229ba4e7356aa0a6cb9711b8e3b003ea7c8f92c79cd6cb03edbb3d09f"),
    "casebcore.py": ("v0.2.20", "casebcore.py",
                     "c29504448c22c47ffac9b635d58103b064eb80e508865d9664522f859e537e4f"),
    "job_caseb.py": ("v0.2.20", "job_caseb.py",
                     "00f995d6bc3c65f944810f2b23263c0c067ee853d1eda33bf32d7048f38cf08f"),
    "casebcube.py": ("v0.2.20", "casebcube.py",
                     "add46e52523b8369a1b08c6e34c6054a59087e834be4760ad4f1289a29e6f712"),
    "job_casebcube.py": ("v0.2.20", "job_casebcube.py",
                         "332bc6352b19a949d4d98b98f2ee4cb386f45d444e3e8eece2ef30ff8ffaa778"),
    "cncpilot.py": ("v0.2.22", "cncpilot.py",
                    "5b18f03a03b93d414f013e6e323a8181e1b036739d48ae336e56df3866ca75df"),
    "job_cncpilot.py": ("v0.2.22", "job_cncpilot.py",
                        "d4668aac200a64d6e9cd88d0173b7a6e28526fc5d509d5b145018a8d5b36a0f6"),
    "build_march.py": ("v0.2.22", "build_march.py",
                       "ab7da391deddec8a81e7d6c6eb96919aedffdb1308b90162589b113f94e9490c"),
    "cncdeep.py": ("v0.2.23", "cncdeep/cncdeep.py", None),
    "job_cncdeep.py": ("v0.2.23", "cncdeep/job_cncdeep.py", None),
    "parents.json": ("v0.2.23", "cncdeep/parents.json", None),
    "indep_check.py": ("v0.2.27", "pcut/indep_check.py", None),
    "pcut.py": ("v0.2.27", "pcut/pcut.py", None),
}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    bad = 0
    for name in sorted(FILES):
        tag, path, want = FILES[name]
        dest = os.path.join(here, name)
        try:
            urllib.request.urlretrieve(REPO % (tag, path), dest)
            with open(dest, "rb") as fh:
                data = fh.read()
            h = hashlib.sha256(data).hexdigest()
            ok = want is None or h == want
            bad += 0 if ok else 1
            print("%s %s %s %d pinned=%s" % (h, tag, path, len(data),
                                             "n/a" if want is None else ok), flush=True)
        except Exception as exc:  # report and go on, then fail at the end
            print("FAILED %s %s %r" % (tag, path, exc), flush=True)
            bad += 1
    print("FETCH files=%d bad=%d" % (len(FILES), bad), flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
