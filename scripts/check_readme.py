#!/usr/bin/env python3
"""Keep the READMEs honest: every relative link in a README.md resolves, and the top README stays short.

    python3 scripts/check_readme.py        # exit 1 on a dead link or a top README over MAX_LINES
"""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MAX_LINES = 100
LINK = re.compile(r'(?:\]\(|src="|href=")([^)"#\s]+)')


def readmes():
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "*README.md"],
                         cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    return [REPO / f for f in out if (REPO / f).is_file()]


def dead_links(md):
    text = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
    return [t for t in LINK.findall(text)
            if not re.match(r"[a-z]+:", t) and not (md.parent / t).exists()]


def main():
    bad = []
    for md in readmes():
        bad += [f"{md.relative_to(REPO)}: dead link {t}" for t in dead_links(md)]
    n = len((REPO / "README.md").read_text(encoding="utf-8").splitlines())
    if n > MAX_LINES:
        bad.append(f"README.md: {n} lines, keep it under {MAX_LINES} and move detail to a sub-README")
    print("\n".join(bad) or "READMEs ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
