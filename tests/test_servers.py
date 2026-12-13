import tempfile
import tomllib
import unittest
from pathlib import Path

from installer.servers import add_codex, load_servers, opencode_servers


class ServerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "mcp"
        self.folder.mkdir()

    def test_new_servers_both_clients(self):
        (self.folder / "docs.toml").write_text(
            'url="https://example.org/mcp"\nstartup_timeout_sec=10'
        )
        (self.folder / "tools.toml").write_text(
            'command="my-tools"\nargs=["a b","тест"]'
        )
        servers = load_servers(self.folder)
        cfg = self.root / "config.toml"
        before = (
            '# local\n[features]\ncustom=true\n[mcp_servers.extra]\ncommand="extra"'
        )
        cfg.write_text(before)
        add_codex(cfg, servers)
        first = cfg.read_text()
        self.assertTrue(first.startswith(before))
        add_codex(cfg, servers)
        self.assertEqual(cfg.read_text(), first)
        actual = tomllib.loads(first)["mcp_servers"]
        for name, spec in servers.items():
            self.assertEqual(actual[name], spec)
        self.assertEqual(
            opencode_servers(servers),
            {
                "docs": {"type": "remote", "url": "https://example.org/mcp"},
                "tools": {"type": "local", "command": ["my-tools", "a b", "тест"]},
            },
        )

    def test_catalog_in_both_clients(self):
        servers = load_servers()
        cfg = self.root / "config.toml"
        cfg.touch()
        add_codex(cfg, servers)
        codex = tomllib.loads(cfg.read_text())["mcp_servers"]
        opencode = opencode_servers(servers)
        for name in ("playwright", "shadcn", "chrome-devtools", "figma"):
            self.assertTrue(codex[name].get("enabled", True))
            self.assertFalse(opencode[name].get("disabled", False))
        for name in ("postgres", "grafana", "github"):
            self.assertFalse(codex[name]["enabled"])
            self.assertTrue(opencode[name]["disabled"])
        self.assertIn("--access-mode=restricted", opencode["postgres"]["command"])
        self.assertEqual(codex["postgres"]["env_vars"], ["DATABASE_URI"])
        self.assertEqual(opencode["postgres"]["timeout"]["startup"], 120000)
        self.assertIn("--disable-write", codex["grafana"]["args"])
        self.assertEqual(
            opencode["github"]["headers"]["Authorization"],
            "Bearer {env:GITHUB_PAT_TOKEN}",
        )
        self.assertTrue(codex["github"]["url"].endswith("/readonly"))

    def test_preserve_override(self):
        cfg = self.root / "config.toml"
        before = '[mcp_servers.docs]\nurl="https://local.example"\nenabled=false'
        cfg.write_text(before)
        add_codex(cfg, {"docs": {"url": "https://example.org/mcp"}})
        self.assertEqual(cfg.read_text(), before)

    def test_invalid_module(self):
        file = self.folder / "example.toml"
        for text in [
            'url="file:///tmp/test"',
            'command="tool"\nargs="bad"',
            'command="tool"\nurl="https://example.org"',
            'command="x"\nunknown=1',
            'command="x"\nenabled="false"',
            'command="x"\nenv_vars=["TOKEN=secret"]',
            'command="x"\nenv_vars="TOKEN"',
            'url="https://example.org"\nbearer_token_env_var="bad value"',
            'url="https://example.org"\nenv_vars=["TOKEN"]',
            "url=",
        ]:
            file.write_text(text)
            with self.subTest(text=text), self.assertRaises(ValueError):
                load_servers(self.folder)
        file.unlink()
        (self.folder / "context-mode.toml").write_text('command="tool"')
        with self.assertRaises(ValueError):
            load_servers(self.folder)
