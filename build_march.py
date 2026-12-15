# Copyright 2026 Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name (MV2, Munim, Inc.).
"""Build march_cu, the lookahead cuber of Marijn Heule's cube-and-conquer
tools (https://github.com/marijnheule/CnC; not part of this repository).

Never fails the job: if the build does not work, job_cncpilot.py falls back
to its simple splitter and says so in its results."""
import io
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "CnC")
MARCH_DIR = os.path.join(SRC, "march_cu")
TARBALL = "https://codeload.github.com/marijnheule/CnC/tar.gz/refs/heads/master"
PERMISSIVE = "CFLAGS=-O3 -fno-strict-aliasing -DNDEBUG -fcommon -fpermissive"


def run(cmd):
    print("$ " + " ".join(cmd), flush=True)
    try:
        return subprocess.call(cmd)
    except OSError as exc:
        print("could not run: %r" % (exc,), flush=True)
        return 127


def fetch():
    shutil.rmtree(SRC, ignore_errors=True)
    if run(["git", "clone", "--depth", "1", "https://github.com/marijnheule/CnC", SRC]) == 0:
        run(["git", "-C", SRC, "rev-parse", "HEAD"])
        return
    print("git clone failed; trying the tarball", flush=True)
    shutil.rmtree(SRC, ignore_errors=True)
    data = urllib.request.urlopen(TARBALL, timeout=120).read()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        tf.extractall(HERE)
    os.rename(os.path.join(HERE, "CnC-master"), SRC)


def main():
    try:
        fetch()
    except Exception as exc:
        print("MARCH_SOURCE_MISSING %r" % (exc,), flush=True)
        return 0
    if not os.path.isdir(MARCH_DIR):
        print("MARCH_SOURCE_MISSING", flush=True)
        return 0
    if run(["make", "-C", MARCH_DIR]) != 0:
        print("plain build failed; retrying with permissive flags", flush=True)
        run(["make", "-C", MARCH_DIR, "clean"])
        run(["make", "-C", MARCH_DIR, PERMISSIVE])
    exe = os.path.join(MARCH_DIR, "march_cu")
    if os.path.isfile(exe) and os.access(exe, os.X_OK):
        print("MARCH_BUILD_OK %s %d bytes" % (exe, os.path.getsize(exe)), flush=True)
    else:
        print("MARCH_BUILD_FAILED", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
