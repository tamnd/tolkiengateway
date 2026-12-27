#!/usr/bin/env python3
"""Build a revision-aware, page-by-page Vietnamese review queue."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from apply_translations import matches_source


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def previous_reviews(path: Path) -> dict[str, dict]:
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as stream:
        return {row["path"]: row for line in stream if (row := json.loads(line))}


def qa_checks(path: Path | None) -> dict[str, list[str]]:
    checks: dict[str, set[str]] = defaultdict(set)
    if path and path.is_file():
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                checks[row["page"]].add(row["check"])
    return {page: sorted(found) for page, found in checks.items()}


def build(corpus: Path, output: Path, qa: Path | None = None) -> Counter:
    english = corpus / "content/en"
    vietnamese = corpus / "content/vi"
    old = previous_reviews(output)
    issues = qa_checks(qa)
    totals: Counter = Counter()
    rows = []
    for source in sorted(english.rglob("*.md")):
        relative = source.relative_to(english)
        name = relative.as_posix()
        en_data = source.read_bytes()
        target = vietnamese / relative
        vi_data = target.read_bytes() if target.is_file() else b""
        status = "current" if vi_data and matches_source(source, target) else "stale" if vi_data else "missing"
        source_hash = digest(en_data)
        translation_hash = digest(vi_data) if vi_data else ""
        checks = issues.get(name, [])
        if status != "current":
            priority = "source_changed_or_missing"
        elif any(check in checks for check in ("numbers", "markup", "tag")):
            priority = "structural_error"
        elif checks:
            priority = "qa_finding"
        else:
            priority = "routine"
        previous = old.get(name, {})
        approved = (
            previous.get("review") == "approved"
            and bool(previous.get("reviewer"))
            and bool(previous.get("reviewed_at"))
            and previous.get("source_sha256") == source_hash
            and previous.get("translation_sha256") == translation_hash
            and previous.get("qa_checks", []) == checks
            and status == "current"
        )
        row = {
            "path": name,
            "source_sha256": source_hash,
            "translation_sha256": translation_hash,
            "translation": status,
            "qa_checks": checks,
            "priority": priority,
            "review": "approved" if approved else "pending",
            "reviewer": previous.get("reviewer", "") if approved else "",
            "reviewed_at": previous.get("reviewed_at", "") if approved else "",
            "review_note": previous.get("review_note", "") if approved else "",
        }
        rows.append(row)
        totals[status] += 1
        totals[row["review"]] += 1
        if row["qa_checks"]:
            totals["flagged"] += 1
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    temporary.replace(output)
    return totals


def approve(output: Path, paths: list[str], reviewer: str, note: str) -> None:
    if not reviewer.strip() or not note.strip():
        raise ValueError("an approval requires a reviewer and a review note")
    rows = previous_reviews(output)
    for path in paths:
        row = rows.get(path)
        if row is None:
            raise ValueError(f"{path}: no review row")
        if row["translation"] != "current":
            raise ValueError(f"{path}: translation is {row['translation']}")
    today = datetime.now(timezone.utc).date().isoformat()
    for path in paths:
        rows[path].update(review="approved", reviewer=reviewer.strip(), reviewed_at=today, review_note=note.strip())
    temporary = output.with_suffix(output.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        for path in sorted(rows):
            stream.write(json.dumps(rows[path], ensure_ascii=False, separators=(",", ":")) + "\n")
    temporary.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("reports/translation-review.jsonl"))
    parser.add_argument("--qa", type=Path)
    parser.add_argument("--approve", action="append", default=[], metavar="RELATIVE_PATH")
    parser.add_argument("--reviewer", default="")
    parser.add_argument("--note", default="")
    args = parser.parse_args()
    if args.approve and (not args.qa or not args.qa.is_file()):
        parser.error("--approve requires a current --qa report")
    totals = build(args.corpus, args.out, args.qa)
    if args.approve:
        approve(args.out, args.approve, args.reviewer, args.note)
        totals["approved"] += len(args.approve)
        totals["pending"] -= len(args.approve)
    print(", ".join(f"{key}={value}" for key, value in sorted(totals.items())))
