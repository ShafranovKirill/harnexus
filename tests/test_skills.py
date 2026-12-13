import tempfile
import unittest
from pathlib import Path

from installer.skills import connect


class OptionalSkills(unittest.TestCase):
    def test_empty_and_repeated_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, target = root / "skills", root / "client"
            source.mkdir()
            self.assertEqual(connect(source, target), 0)
            self.assertFalse(target.exists())
            folder = source / "example"
            folder.mkdir()
            (folder / "SKILL.md").touch()
            for _ in range(2):
                self.assertEqual(connect(source, target), 1)
                self.assertEqual((target / "example").resolve(), folder)

    def test_existing_skill_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("skills", "client"):
                folder = root / name / "example"
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text(name)
            with self.assertRaises(ValueError):
                connect(root / "skills", root / "client")
            self.assertEqual((root / "client/example/SKILL.md").read_text(), "client")
