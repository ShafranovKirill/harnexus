import io
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from installer import servers as mcp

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

    def test_disable_heavy_codex_existing_profile(self):
        codex = self.root / ".codex/config.toml"
        codex.parent.mkdir()
        original = (
            '[mcp_servers.chrome-devtools] # local\r\n'
            'command = "npx"\r\n'
            'enabled = true # keep this comment\r\n'
            '\r\n[mcp_servers.playwright]\r\n'
            'url = "https://playwright.example"\r\n'
            '\r\n[mcp_servers.shadcn]\r\n'
            'command = "npx"\r\n'
            '[mcp_servers.shadcn.env]\r\n'
            'KEEP = "old"\r\n'
            '\r\n[mcp_servers.codebase-memory-mcp]\r\n'
            'command = "keep"\r\n'
        ).encode()
        codex.write_bytes(original)
        codex.chmod(0o640)
        expected = original.replace(b'enabled = true', b'enabled = false').replace(
            b'[mcp_servers.shadcn]\r\n',
            b'[mcp_servers.shadcn]\r\nenabled = false\r\n',
        )
        command = [sys.executable, "-m", "installer.servers", "disable-heavy", "codex"]
        env = dict(os.environ, HOME=str(self.root))
        subprocess.run(command, env=env, cwd=mcp.CATALOG.parent,
                       check=True, capture_output=True)
        self.assertEqual(codex.read_bytes(), expected)
        self.assertEqual(codex.stat().st_mode & 0o777, 0o640)
        inode = codex.stat().st_ino
        self.assertEqual(mcp.disable_heavy_codex(codex), [])
        self.assertEqual(codex.stat().st_ino, inode)

    def test_disable_heavy_codex_unsupported_toml_leaves_file_untouched(self):
        codex = self.root / "config.toml"
        for prefix, suffix in (
            ("", '[mcp_servers.playwright]\ncommand =\n'),
            ("", '["mcp_servers"."playwright"]\ncommand = "npx"\n'),
            # A header inside a multiline value must never be treated as a table.
            ('note = """\n[mcp_servers.playwright]\n"""\n',
             '[mcp_servers.playwright]\ncommand = "npx"\n'),
        ):
            original = prefix + '[mcp_servers.chrome-devtools]\ncommand = "npx"\n' + suffix
            with self.subTest(prefix=prefix, suffix=suffix):
                codex.write_text(original)
                with self.assertRaises(ValueError):
                    mcp.disable_heavy_codex(codex)
                self.assertEqual(codex.read_text(), original)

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

    def test_select_only_new_optional_servers(self):
        catalog = load_servers()
        existing = {"figma": {}, "postgres": {"enabled": False}}
        optional = sorted(catalog.keys() - existing.keys() - mcp.BASE)
        answers = ["да" if name == "github" else "" for name in optional]
        stream = io.StringIO("invalid\n" + "\n".join(answers) + "\n")
        stream.isatty = lambda: True
        with patch("sys.stdin", stream), patch("sys.stderr", new_callable=io.StringIO) as out:
            chosen = mcp.choose_optional(catalog, existing)
        self.assertEqual(chosen, ["github"])
        self.assertNotIn("figma", out.getvalue())
        self.assertNotIn("postgres", out.getvalue())
        self.assertIn("Введите да или нет", out.getvalue())
        selected = mcp.installation_servers(chosen)
        self.assertEqual(selected.keys(), mcp.BASE | {"github"})
        self.assertTrue(selected["github"]["enabled"])
        self.assertFalse(opencode_servers(selected)["github"]["disabled"])

    def test_no_terminal_selects_only_base(self):
        with patch("sys.stdin", io.StringIO("yes\n" * 7)), patch("sys.stderr", io.StringIO()):
            chosen = mcp.choose_optional(load_servers(), {})
        selected = mcp.installation_servers(chosen)
        self.assertEqual(set(selected), {"codebase-memory-mcp", "context7", "yaak"})
        with patch("shutil.which", side_effect=lambda name: name == "codebase-memory-mcp"):
            mcp.validate_commands(selected)
            with self.assertRaisesRegex(ValueError, "uvx"):
                mcp.validate_commands(mcp.installation_servers(["postgres"]))

    def test_codex_selection_warns_about_local_mcp(self):
        existing = {
            "playwright": {"command": "npx"},
            "pencil": {"url": "https://pencil.example"},
            "shadcn": {"command": "npx", "enabled": False},
        }
        stream = io.StringIO("\n")
        stream.isatty = lambda: True
        with patch("sys.stdin", stream), patch("sys.stderr", new_callable=io.StringIO) as out:
            chosen = mcp.choose_optional({"chrome-devtools": {"command": "npx"}},
                                         existing, "codex")
        self.assertEqual(chosen, [])
        self.assertIn("включены локальные MCP: playwright.", out.getvalue())
        self.assertIn("disable-heavy codex", out.getvalue())
        self.assertIn("отдельный процесс chrome-devtools", out.getvalue())

    def test_install_and_recheck_profiles(self):
        codex = self.root / ".codex/config.toml"
        codex.parent.mkdir()
        codex.write_text('[mcp_servers.github]\nenabled=false\nurl="https://custom.example"\n')
        overlay = self.root / "opencode/opencode.json"
        overlay.parent.mkdir()
        old = {"type": "remote", "url": "https://custom.example", "disabled": True}
        overlay.write_text(json.dumps({"mcp": {"servers": {"github": old}}}))
        for client in ("codex", "opencode"):
            env = dict(os.environ, HOME=str(self.root), HARNEXUS_HOME=str(self.root),
                       HARNEXUS_CLIENT=client, OPENCODE_CONFIG=str(overlay))
            command = ["installer.servers", "codex"] if client == "codex" else ["installer.opencode"]
            for selection in ("figma", ""):
                env["HARNEXUS_MCP_SELECTION"] = selection
                for args in (command, ["installer.servers", "check"]):
                    subprocess.run([sys.executable, "-m", *args], env=env, check=True,
                                   cwd=mcp.CATALOG.parent, capture_output=True)
            with patch.dict(os.environ, env):
                actual = mcp.existing_servers(client)
            self.assertEqual(set(actual), mcp.BASE | {"github", "figma"})
            self.assertEqual(actual["github"]["url"], old["url"])
            if client == "codex":
                self.assertFalse(actual["github"]["enabled"])
            else:
                self.assertEqual(actual["github"], old)
