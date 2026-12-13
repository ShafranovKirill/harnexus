"""Локальный тест stdio установленного плагина. Без модели и авторизации."""

import json
import os
import re
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

plugin = (
    Path(os.environ["CODEX_HOME"]) / "plugins/cache/context-mode/context-mode/2.2.17"
)
assert (plugin / "server.mjs").is_file()
stream = Path(__file__).with_name("stream.py").resolve()


def call(cwd, *calls):
    with sp.Popen(
        ["node", str(plugin / "server.mjs"), "--agent", "codex"],
        cwd=cwd,
        stdin=sp.PIPE,
        stdout=sp.PIPE,
        text=True,
    ) as proc:

        def rpc(method, params, number):
            msg = {"jsonrpc": "2.0", "method": method, "params": params}
            if number:
                msg["id"] = number
            print(json.dumps(msg), file=proc.stdin, flush=True)
            if number:
                for line in proc.stdout:
                    reply = json.loads(line)
                    if reply.get("id") == number:
                        return reply["result"]
                raise RuntimeError("MCP closed stdout")

        rpc(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "nexus-test", "version": "1"},
            },
            1,
        )
        rpc("notifications/initialized", {}, None)
        answers = []
        for i, (name, args) in enumerate(calls, 2):
            result = rpc("tools/call", {"name": name, "arguments": args}, i)
            assert not result.get("isError"), result
            answers.append(result["content"][0]["text"])
        proc.stdin.close()
        assert proc.wait(timeout=10) in (
            0,
            -15,
        )  # EOF у 2.2.17 завершает процесс SIGTERM
        return answers


def search(scope):
    return "ctx_search", {
        "queries": ["FIRSTPOINT", "MIDPOINT", "LASTPOINT", "ROOTCAUSE"],
        "scope": scope,
    }


with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    for k in (
        "HOME",
        "CODEX_HOME",
        "XDG_DATA_HOME",
        "XDG_CACHE_HOME",
        "XDG_CONFIG_HOME",
        "XDG_STATE_HOME",
    ):
        os.environ[k] = str(home / k)
        Path(os.environ[k]).mkdir()
    os.environ.pop("CODEX_THREAD_ID", None)
    a, b, wt = [home / x for x in ("a", "b", "wt")]
    for path in (a, b):
        sp.run(["git", "init", "-q", str(path)], check=True)
    sp.run(
        [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "base",
            "--allow-empty",
        ],
        cwd=a,
        check=True,
    )
    sp.run(["git", "worktree", "add", "-q", "--detach", str(wt)], cwd=a, check=True)
    shutil.copy(stream, a)
    preview, same, stats = call(
        a,
        (
            "ctx_execute",
            {"language": "shell", "code": "python3 stream.py", "intent": "ROOTCAUSE"},
        ),
        search("session"),
        ("ctx_stats", {}),
    )
    codes = re.findall(
        r"(?:FIRSTPOINT|MIDPOINT|LASTPOINT|ROOTCAUSE certificate expired) ([0-9a-f]{16})",
        same,
    )
    assert len(set(codes)) == 4, same[:300]
    scopes = [search(s) for s in ("session", "worktree", "project")]
    for directory, expected in [
        (a, [False, True, True]),
        (wt, [False, False, True]),
        (b, [False] * 3),
    ]:
        replies = call(directory, *scopes)
        for reply, hit in zip(replies, expected):
            assert all((code in reply) == hit for code in codes), (
                directory,
                reply[:100],
            )
        print(directory.name, expected)
    # Удаляем только собственный источник в одноразовой базе.
    call(a, ("ctx_purge", {"source": "ctx_execute:python3 stream.py"}))
    assert "No hits" in call(a, search("project"))[0]
    assert (a / "count").read_text() == "1\n"
    print("preview/search bytes", len(preview.encode()), len(same.encode()))
    print(next(line for line in stats.splitlines() if line.startswith("| session ")))
