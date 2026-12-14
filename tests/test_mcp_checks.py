import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp_checks import check_codex, check_opencode, configured, probe

from installer.servers import load_servers, opencode_servers


class CheckTests(unittest.TestCase):
    def test_missing_and_disabled_optional_servers_are_skipped(self):
        with tempfile.TemporaryDirectory() as home, patch.dict("os.environ", CODEX_HOME=home):
            Path(home, "config.toml").write_text(
                '[mcp_servers.context7]\nurl="https://example.org"\n'
                '[mcp_servers.github]\nenabled=false\n'
            )
            self.assertEqual(set(configured("codex")), {"context7"})

    def test_browser_defaults(self):
        codex = load_servers()
        opencode = opencode_servers(codex)
        for name in ("chrome-devtools", "playwright"):
            for args in (codex[name]["args"], opencode[name]["command"]):
                self.assertIn("--isolated", args)
                self.assertIn("--headless", args)
                self.assertNotIn("@latest", " ".join(args))

    def test_opencode_status(self):
        status = """✓ yaak connected
⚠ figma needs authentication
✗ broken failed
○ other disabled
✓ slow pending"""
        servers = ["yaak", "figma", "broken", "missing", "other", "slow"]
        self.assertEqual(check_opencode(status, servers), servers[2:])

    def test_codex_status(self):
        rows = [
            {"name": "context-mode", "tools": {"ctx_execute": {}}},
            {"name": "yaak", "tools": {}},
            {"name": "figma", "authStatus": "notLoggedIn"},
        ]
        self.assertEqual(check_codex(rows, ["yaak", "figma"]), ["yaak"])
        self.assertEqual(check_codex([], ["figma"]), ["context-mode", "figma"])


class BrowserTests(unittest.IsolatedAsyncioTestCase):
    async def test_connected_but_browser_failed(self):
        server = """
import json, sys
for line in sys.stdin:
    msg = json.loads(line)
    if "id" in msg:
        result = {"isError": True, "content": [{"text": "private"}]} if msg["method"] == "tools/call" else {}
        print(json.dumps({"id": msg["id"], "result": result}), flush=True)
"""
        with self.assertRaisesRegex(
            RuntimeError, "^list_pages не выполнен, проверьте Chrome и --headless$"
        ):
            await probe("chrome-devtools", {"command": [sys.executable, "-c", server]})
