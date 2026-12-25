#!/usr/bin/env python3
"""Validate Git commit messages against English Conventional Commits."""

from __future__ import annotations

import re
import sys
from pathlib import Path

PATTERN = re.compile(
    r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9._-]+\))?!?: [ -~]+$"
)


def main() -> int:
    if len(sys.argv) < 2:
        print("commit_msg_check.py: missing commit message file argument", file=sys.stderr)
        return 1

    msg_path = Path(sys.argv[1])
    lines = msg_path.read_text(encoding="utf-8", errors="replace").splitlines()
    subject = ""
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        subject = stripped
        break

    if not subject:
        print("Commit rejected: empty commit message.", file=sys.stderr)
        return 1

    if subject.startswith("Merge ") or subject.startswith("Revert "):
        return 0

    if not PATTERN.match(subject):
        print(
            "Commit rejected: message must follow English Conventional Commits (ASCII only).\n"
            "Expected: <type>(<scope>): <subject>   e.g. feat(player): add touch jump buffer\n"
            "Allowed types: feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert\n"
            f"Got: {subject}",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
