"""Run from the repository root after sourcing activate.sh."""

import json
import os
import subprocess as sp
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from panel import server


class TestPanel(unittest.TestCase):
    def test_isolated_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skills = root / "skills"
            config = root / "config.yaml"
            env = {
                "HOME": tmp,
                "XDG_DATA_HOME": tmp,
                "XDG_CONFIG_HOME": tmp,
                "SKILLSHARE_CONFIG": str(config),
            }
            config.write_text(
                f"source: {skills}\nmode: merge\ntarget_naming: standard\ntargets:\n  codex:\n    path: {root}/codex/skills\n  opencode:\n    path: {root}/opencode/skills\n"
            )
            with patch.multiple(server, SKILLS=skills, ROOT=root, CODEX=root / "codex"):
                data = {
                    "name": "check-panel",
                    "folder": "dev/api",
                    "description": "Проверка",
                    "body": "Тест",
                }
                for invalid in ("../escape", "/absolute"):
                    with self.assertRaises(ValueError):
                        server.create({**data, "folder": invalid})
                skills.mkdir()
                (skills / "redirect").symlink_to(root)
                with self.assertRaises(ValueError):
                    server.create({**data, "folder": "redirect"})
                (skills / "redirect").unlink()
                server.create(data)
                with self.assertRaises(ValueError):
                    server.create(data)
                sp.run(
                    ["skillshare", "sync", "-g"],
                    env={**os.environ, **env},
                    check=True,
                    stdout=sp.DEVNULL,
                )
                self.assertEqual(
                    next(server.catalog())["targets"], ["codex", "opencode"]
                )

    def test_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config.toml").write_text(
                '[mcp_servers.example]\nurl="https://example.test/SECRET"\n'
            )
            (root / "opencode.json").write_text(
                '{"mcp":{"servers":{"example":{"command":["SECRET"],"enabled":false}}}}'
            )
            with patch.multiple(server, CODEX=root, HOME=root, ROOT=root, CONFIG=root):
                (root / "opencode").mkdir()
                (root / "opencode.json").rename(root / "opencode/opencode.json")
                with patch.object(
                    server,
                    "plugins",
                    return_value=[
                        {"pluginId": "figma@a", "name": "figma", "enabled": True}
                    ],
                ):
                    state = server.state()
                self.assertNotIn("SECRET", json.dumps(state))
                self.assertEqual(
                    [x["name"] for x in state["items"]], ["example", "figma"]
                )
                self.assertTrue(state["items"][0]["enabled"])
                self.assertFalse(state["items"][0]["managed"])
                other = server.state("opencode")
                self.assertNotIn("SECRET", json.dumps(other))
                self.assertEqual(len(other["items"]), 1)
                self.assertFalse(other["items"][0]["enabled"])

    def test_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config.toml").write_text(
                '[mcp_servers.context7]\nurl="https://example.test"'
            )
            (root / "codex-added.json").write_text('["context7","context-mode"]')
            with (
                patch.multiple(server, CODEX=root, ROOT=root),
                patch.object(
                    server,
                    "plugins",
                    return_value=[
                        {
                            "pluginId": "context-mode@context-mode",
                            "name": "context-mode",
                            "enabled": True,
                        },
                        {
                            "pluginId": "example@user",
                            "name": "example",
                            "enabled": False,
                        },
                    ],
                ),
            ):
                items = server.state()["items"]
                self.assertEqual([i["managed"] for i in items], [True, True, False])
                self.assertFalse(items[-1]["enabled"])


if __name__ == "__main__":
    unittest.main()
