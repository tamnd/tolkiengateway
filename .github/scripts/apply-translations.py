#!/usr/bin/env python3
"""Apply collected translations only when their source metadata is current."""

from __future__ import annotations

import filecmp
import shutil
import sys
from pathlib import Path


def front_matter(path: Path) -> bytes:
    with path.open("rb") as stream:
        if stream.readline() != b"---\n":
            return b""
        lines = [b"---\n"]
        for line in stream:
            lines.append(line)
            if line == b"---\n":
                return b"".join(lines)
    return b""


def apply(staging: Path, english: Path, translated: Path) -> tuple[int, int, int]:
    copied = skipped = removed = 0
    translated.mkdir(parents=True, exist_ok=True)
    for candidate in staging.rglob("*.md"):
        relative = candidate.relative_to(staging)
        source = english / relative
        source_front = front_matter(source) if source.is_file() else b""
        if not source_front or source_front != front_matter(candidate):
            skipped += 1
            continue
        target = translated / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or not filecmp.cmp(candidate, target, shallow=False):
            shutil.copy2(candidate, target)
            copied += 1

    for target in translated.rglob("*.md"):
        source = english / target.relative_to(translated)
        if not source.is_file() or front_matter(source) != front_matter(target):
            target.unlink()
            removed += 1
    return copied, skipped, removed


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: apply-translations.py STAGING ENGLISH TRANSLATED")
    copied, skipped, removed = apply(*(Path(arg) for arg in sys.argv[1:]))
    print(f"translations: {copied} applied, {skipped} stale staged, {removed} obsolete removed")
