"""Read-only inventory of Codex hooks and configured local services."""

import json
import os
import re
import socket
import subprocess as sp
import tomllib
from pathlib import Path

home = Path(os.environ["CODEX_HOME"])
cfg = tomllib.loads((home / "config.toml").read_text())
servers = cfg["mcp_servers"]
assert servers["yaak"]["url"] == "http://127.0.0.1:64343/mcp"
assert servers["context7"]["url"] == "https://mcp.context7.com/mcp"
assert servers["codebase-memory-mcp"]["command"] == "codebase-memory-mcp"
assert "context-mode" not in servers
assert cfg["plugins"]["context-mode@context-mode"]["enabled"]

with sp.Popen(
    ["codex", "app-server"], stdin=sp.PIPE, stdout=sp.PIPE, text=True
) as proc:
    for number, method, params in [
        (
            1,
            "initialize",
            {
                "clientInfo": {"name": "nexus-check", "version": "1"},
                "capabilities": {"experimentalApi": True},
            },
        ),
        (0, "initialized", {}),
        (2, "hooks/list", {"cwds": [os.getcwd()]}),
    ]:
        message = {"method": method, "params": params}
        if number:
            message["id"] = number
        print(json.dumps(message), file=proc.stdin, flush=True)
        if number:
            for line in proc.stdout:
                response = json.loads(line)
                if response.get("id") == number:
                    break
            else:
                raise RuntimeError("Нет ответа от Codex")
            if "error" in response:
                raise RuntimeError(response["error"])
    proc.stdin.close()
    proc.wait(timeout=10)

hooks = response["result"]["data"][0]["hooks"]
for hook in hooks:
    print(
        hook["source"],
        hook["eventName"],
        hook["matcher"] or "*",
        "on" if hook["enabled"] else "off",
        hook["trustStatus"],
    )
active = [h for h in hooks if h["enabled"]]
for tool, expected in [
    ("Bash", "rtk hook codex"),
    ("apply_patch", "hook.mjs"),
    ("mcp__context_mode__ctx_execute", "hook.mjs"),
]:
    matched = [
        h
        for h in active
        if h["eventName"] == "preToolUse" and re.search(h["matcher"] or ".*", tool)
    ]
    assert len(matched) == 1 and expected in matched[0]["command"], tool
for event in ["postToolUse", "sessionStart", "userPromptSubmit"]:
    assert (
        len(
            [
                h
                for h in active
                if h["eventName"] == event
                and h["pluginId"] == "context-mode@context-mode"
            ]
        )
        == 1
    ), event
if any(h["trustStatus"] != "trusted" for h in active):
    print("Требуется проверка доверия в /hooks. Настройки ещё не означают исполнение.")
for key in ["auto_index", "auto_watch", "watcher_enabled", "ui_enabled", "ui_port"]:
    value = sp.check_output(
        ["codebase-memory-mcp", "config", "get", key], text=True
    ).strip()
    print("CBM", key, value)
for name, port in [("Lens", int(value)), ("Yaak", 64343)]:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            print(name, port, "TCP доступен")
    except OSError:
        print(name, port, "не отвечает, проверьте запуск приложения")
