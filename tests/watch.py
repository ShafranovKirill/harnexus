"""Test CBM's own watcher with a disposable Git repository and a live MCP session."""

import json
import subprocess as sp
import tempfile
import time
from pathlib import Path


def cbm(*args):
    return sp.check_output(["codebase-memory-mcp", "cli", *args], text=True)


with tempfile.TemporaryDirectory(prefix="nexus-watch-") as directory:
    root = Path(directory)
    name = root.name
    sp.run(["git", "init", "-q", directory], check=True)
    file = root / "demo.py"
    file.write_text(
        "def alpha(): return 1\ndef beta(): return 2\ndef entry(): return alpha()\n"
    )
    sp.run(["git", "add", "demo.py"], cwd=root, check=True)
    sp.run(
        [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "test",
        ],
        cwd=root,
        check=True,
    )
    assert name not in cbm("list_projects", "--limit", "100")
    name = json.loads(cbm("index_repository", "--repo-path", directory))["project"]
    try:
        with sp.Popen(
            ["codebase-memory-mcp"], cwd=root, stdin=sp.PIPE, stdout=sp.PIPE, text=True
        ) as server:
            try:
                init = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "clientInfo": {"name": "nexus-check", "version": "1"},
                    },
                }
                print(json.dumps(init), file=server.stdin, flush=True)
                reply = json.loads(server.stdout.readline())
                assert "result" in reply, reply.get("error")
                print(
                    '{"jsonrpc":"2.0","method":"notifications/initialized"}',
                    file=server.stdin,
                    flush=True,
                )

                def call(tool, **params):
                    request = {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": tool,
                            "arguments": {"project": name, **params},
                        },
                    }
                    print(json.dumps(request), file=server.stdin, flush=True)
                    for line in server.stdout:
                        response = json.loads(line)
                        if response.get("id") == 2:
                            return response["result"]["content"][0]["text"]
                    raise RuntimeError("CBM disconnected")

                def trace():
                    return call(
                        "trace_path", function_name="entry", direction="outbound"
                    )

                assert "demo.alpha " in trace()
                for _ in range(10):
                    status = call("index_status")
                    if "watched: true" in status:
                        break
                    time.sleep(1)
                print(status.split("watch:")[-1], flush=True)
                assert "watched: true" in status
                file.write_text(
                    file.read_text().replace("return alpha()", "return beta()")
                )
                for _ in range(30):
                    time.sleep(2)
                    if "demo.beta " in trace():
                        print("OK entry → alpha → beta")
                        break
                else:
                    raise RuntimeError("CBM: граф не обновился за 60 секунд")
            finally:
                server.stdin.close()
                server.wait(timeout=10)
    finally:
        if directory in cbm("index_status", "--project", name):
            print(cbm("delete_project", "--project", name))
