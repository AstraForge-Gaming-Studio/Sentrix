"""The 4 GB options helper must not rewrite unrelated settings."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import apply_profile


class ProfileTests(unittest.TestCase):
    def test_updates_only_known_present_keys(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "options.txt"
            path.write_text("version:1\nrenderDistance:12\ncustom:keep\nparticles:0\n", encoding="utf-8")
            original = path.read_bytes()
            apply_profile.apply(path)
            self.assertEqual(path.read_text(), "version:1\nrenderDistance:6\ncustom:keep\nparticles:2\n")
            self.assertEqual(path.with_name("options.txt.sentrix-backup").read_bytes(), original)
            apply_profile.apply(path)
            self.assertEqual(path.with_name("options.txt.sentrix-backup").read_bytes(), original)

    def test_does_not_introduce_unknown_version_keys(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "options.txt"
            path.write_text("renderDistance:8\n", encoding="utf-8")
            apply_profile.apply(path)
            self.assertEqual(path.read_text(), "renderDistance:6\n")

    def test_rejects_missing_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(SystemExit):
                apply_profile.apply(Path(temporary) / "missing.txt")


if __name__ == "__main__":
    unittest.main()
