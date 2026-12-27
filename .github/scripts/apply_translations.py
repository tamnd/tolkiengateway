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


def source_identity(path: Path) -> tuple[tuple[bytes, bytes], ...]:
    front = front_matter(path)
    if not front:
        return ()
    keys = {b"page_id", b"namespace", b"revision_id", b"content_sha256", b"source_url"}
    fields = []
    for line in front.splitlines():
        key, separator, value = line.partition(b":")
        if separator and key in keys:
            fields.append((key, value.strip()))
    return tuple(sorted(fields))


def matches_source(source: Path, translated: Path) -> bool:
    if not source.is_file() or not translated.is_file():
        return False
    original = dict(source_identity(source))
    target = dict(source_identity(translated))
    return bool(original) and all(target.get(key) == value for key, value in original.items())


def apply(staging: Path, english: Path, translated: Path) -> tuple[int, int, int]:
    copied = skipped = removed = 0
    translated.mkdir(parents=True, exist_ok=True)
    for candidate in staging.rglob("*.md"):
        relative = candidate.relative_to(staging)
        source = english / relative
        if not matches_source(source, candidate):
            skipped += 1
            continue
        target = translated / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or not filecmp.cmp(candidate, target, shallow=False):
            shutil.copy2(candidate, target)
            copied += 1

    for target in translated.rglob("*.md"):
        source = english / target.relative_to(translated)
        if not matches_source(source, target):
            target.unlink()
            removed += 1
    return copied, skipped, removed


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: apply-translations.py STAGING ENGLISH TRANSLATED")
    copied, skipped, removed = apply(*(Path(arg) for arg in sys.argv[1:]))
    print(f"translations: {copied} applied, {skipped} stale staged, {removed} obsolete removed")
