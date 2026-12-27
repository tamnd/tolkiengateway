import runpy
import tempfile
import unittest
from pathlib import Path


apply = runpy.run_path(str(Path(__file__).with_name("apply_translations.py")))["apply"]


class ApplyTranslationsTest(unittest.TestCase):
    def test_current_translation_wins_and_stale_files_are_removed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            staging, english, vietnamese = (root / name for name in ("staging", "en", "vi"))

            def write(base, name, revision, body, description=None):
                path = base / "main" / "B" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                extra = f'short_description: "{description}"\n' if description else ""
                path.write_text(f"---\nrevision_id: {revision}\n{extra}---\n\n{body}\n")

            write(english, "Bilbo.md", 2, "English", "English description")
            write(staging, "Bilbo.md", 2, "Tiếng Việt mới", "Mô tả tiếng Việt")
            write(vietnamese, "Bilbo.md", 1, "Tiếng Việt cũ")
            write(english, "Stale.md", 3, "English")
            write(staging, "Stale.md", 2, "Bản dịch cũ")
            write(vietnamese, "Stale.md", 2, "Bản dịch cũ")
            write(vietnamese, "Gone.md", 1, "Trang đã xóa")

            self.assertEqual(apply(staging, english, vietnamese), (1, 1, 2))
            self.assertIn("Tiếng Việt mới", (vietnamese / "main/B/Bilbo.md").read_text())
            self.assertFalse((vietnamese / "main/B/Stale.md").exists())
            self.assertFalse((vietnamese / "main/B/Gone.md").exists())


if __name__ == "__main__":
    unittest.main()
