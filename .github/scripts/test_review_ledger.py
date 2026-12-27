import json
import tempfile
import unittest
from pathlib import Path

from review_ledger import build


class ReviewLedgerTest(unittest.TestCase):
    def test_approval_tracks_both_source_and_translation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "content/en/main/B/Bilbo.md"
            target = root / "content/vi/main/B/Bilbo.md"
            output = root / "reports/review.jsonl"
            source.parent.mkdir(parents=True)
            target.parent.mkdir(parents=True)
            source.write_text('---\nrevision_id: 1\nshort_description: "English"\n---\n\nEnglish\n')
            target.write_text('---\nrevision_id: 1\nshort_description: "Tiếng Việt"\n---\n\nTiếng Việt\n')

            self.assertEqual(build(root, output)["pending"], 1)
            row = json.loads(output.read_text())
            row["review"] = "approved"
            row["reviewer"] = "Codex"
            row["reviewed_at"] = "2026-12-27"
            output.write_text(json.dumps(row) + "\n")
            self.assertEqual(build(root, output)["approved"], 1)

            target.write_text('---\nrevision_id: 1\nshort_description: "Tiếng Việt"\n---\n\nBản dịch đã sửa\n')
            self.assertEqual(build(root, output)["pending"], 1)
            row = json.loads(output.read_text())
            self.assertEqual(row["translation"], "current")

            source.write_text("---\nrevision_id: 2\n---\n\nUpdated English\n")
            self.assertEqual(build(root, output)["stale"], 1)
            row = json.loads(output.read_text())
            self.assertEqual(row["review"], "pending")
            self.assertEqual(row["priority"], "source_changed_or_missing")


if __name__ == "__main__":
    unittest.main()
