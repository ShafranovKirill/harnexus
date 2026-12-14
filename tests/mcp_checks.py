"""Read-only checks for Harnexus servers. Never print tool payloads or credentials."""

import asyncio
import json
import os
import signal
import tomllib
from pathlib import Path

PROBES = {
    "chrome-devtools": ("list_pages", {}),
    "playwright": ("browser_tabs", {"action": "list"}),
}


def configured(client):
    if client == "codex":
        path = Path(os.environ["CODEX_HOME"]) / "config.toml"
        servers = tomllib.loads(path.read_text())["mcp_servers"]
        return {
            p.stem: servers[p.stem]
            for p in Path("mcp").glob("*.toml")
            if p.stem in servers and servers[p.stem].get("enabled", True)
        }
    servers = json.loads(Path(os.environ["OPENCODE_CONFIG"]).read_text())["mcp"][
        "servers"
    ]
    return {k: v for k, v in servers.items() if not v.get("disabled")}


def check_opencode(status, servers):
    rows = {}
    for line in status.splitlines():
        fields = line.split(maxsplit=2)
        if len(fields) == 3:
            rows[fields[1]] = fields[2].strip()
    return [
        name
        for name in servers
        if rows.get(name) != "connected"
        and not (name == "figma" and rows.get(name) == "needs authentication")
    ]


def check_codex(rows, servers):
    available = {
        row["name"] for row in rows if row.get("tools") or row.get("resources")
    }
    missing = (set(servers) | {"context-mode"}) - available
    if "figma" in missing and any(
        row["name"] == "figma" and row.get("authStatus") == "notLoggedIn"
        for row in rows
    ):
        print("Figma · нет инструментов, проверьте codex mcp login figma и подключение")
        missing.remove("figma")
    return sorted(missing)


async def rpc(proc, number, method, params):
    msg = {"jsonrpc": "2.0", "method": method, "params": params}
    if number:
        msg["id"] = number
    proc.stdin.write(json.dumps(msg).encode() + b"\n")
    await proc.stdin.drain()
    if not number:
        return
    while line := await proc.stdout.readline():
        response = json.loads(line)
        if response.get("id") != number:
            continue
        if "error" in response:
            raise RuntimeError("ошибка JSON-RPC")
        return response["result"]
    raise RuntimeError("сервер закрыл соединение")


async def probe(name, spec):
    command = spec["command"]
    if isinstance(command, str):
        command = [command, *spec.get("args", [])]
    proc = await asyncio.create_subprocess_exec(
        *command,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        start_new_session=True,
        cwd=spec.get("cwd"),
        env={**os.environ, **spec.get("env", {})},
    )
    try:
        async with asyncio.timeout(90):
            await rpc(
                proc,
                1,
                "initialize",
                {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "harnexus-check", "version": "1"},
                },
            )
            await rpc(proc, 0, "notifications/initialized", {})
            tool, args = PROBES[name]
            result = await rpc(proc, 2, "tools/call", {"name": tool, "arguments": args})
            if result.get("isError") or not result.get("content"):
                raise RuntimeError(f"{tool} не выполнен, проверьте Chrome и --headless")
            print(f"{name} · {tool} OK")
    finally:
        proc.stdin.close()
        try:
            await asyncio.wait_for(proc.wait(), 3)
        except TimeoutError:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await proc.wait()


async def browsers(servers):
    names = [name for name in PROBES if name in servers and "command" in servers[name]]
    results = await asyncio.gather(
        *(probe(name, servers[name]) for name in names), return_exceptions=True
    )
    failed = []
    for name, result in zip(names, results):
        if isinstance(result, BaseException):
            print(
                name,
                str(result)
                if isinstance(result, RuntimeError)
                else type(result).__name__,
            )
            failed.append(name)
    return failed
