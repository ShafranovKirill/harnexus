"""Read-only skill catalogue and explicit invocation settings."""

import tempfile
import unittest
from pathlib import Path

from panel import server


class TestPanel(unittest.TestCase):
    def test_bundled_skills(self):
        groups = server.catalog(server.SKILLS)
        page = server.page(server.SKILLS).decode()
        self.assertEqual(page.count("<details>"), len(groups))
        names = set()
        for files in groups.values():
            for skill in files:
                command = skill["command"]
                self.assertNotIn(command, names)
                names.add(command)
                self.assertTrue(skill["description"])
                self.assertTrue(skill["example"].startswith(command + " "))
                self.assertIn("<code>" + command + "</code>", page)
        for file in server.SKILLS.rglob("SKILL.md"):
            info = (file.parent / "agents/openai.yaml").read_text()
            self.assertEqual(server.field(info, "allow_implicit_invocation"), "false")
            self.assertEqual(
                server.field(file.read_text(), "opencode/autoinvoke"), "false"
            )

    def test_only_catalog_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            item = root / "custom" / "check"
            item.mkdir(parents=True)
            (item / "SKILL.md").write_text(
                "---\nname: check\ndescription: <b>тест</b>\n---\nPRIVATE"
            )
            external = Path(tmp) / "personal"
            external.write_text("display_name: PRIVATE")
            (item / "agents").mkdir()
            (item / "agents/openai.yaml").symlink_to(external)
            (root / "SKILL.md").symlink_to(external)
            page = server.page(root).decode()
            self.assertIn("&lt;b&gt;тест&lt;/b&gt;", page)
            self.assertNotIn("PRIVATE", page)
            self.assertEqual(page.count("<article>"), 1)
            self.assertFalse(hasattr(server.Handler, "do_POST"))
