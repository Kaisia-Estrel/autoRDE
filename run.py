#!/usr/bin/env python

# Development-only file for auto running setup every time the program is ran

import subprocess
from pathlib import Path

qrc = Path("resources.qrc")
out = Path("resources_rc.py")

resourceFiles = []


def traversePath(path: Path):
    for f in path.iterdir():
        if f.is_dir():
            traversePath(f)
        else:
            resourceFiles.append(f)


traversePath(Path("./resources"))

if (
    not out.exists()
    or qrc.stat().st_mtime > out.stat().st_mtime
    or any(f.stat().st_mtime > out.stat().st_mtime for f in resourceFiles)
):
    subprocess.run(["rcc", "-g", "python", qrc, "-o", out], check=True)
    print("Rebuilt resources_rc.py")
    print("Updated Files: ", *resourceFiles, sep="\n\t")


import autoRDE  # noqa: E402

autoRDE.main()
