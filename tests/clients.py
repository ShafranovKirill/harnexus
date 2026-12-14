"""Check skills and MCP availability in both clients without sending any model prompts."""

import asyncio
import json
import os
import secrets
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

from mcp_checks import browsers, check_codex, check_opencode, configured

skills_only = sys.argv[1:] == ["--skills-only"]
servers = {} if skills_only else configured(os.environ["HARNEXUS_CLIENT"])
root = Path(os.environ["HARNEXUS_HOME"])


def expected(client):
    return {
        p.parent.name
        for p in (
            (Path.home() / ".codex" if client == "codex" else root / client) / "skills"
        ).glob("*/SKILL.md")
        if p.parent.is_symlink()
        and p.resolve().is_relative_to(Path("skills").resolve())
    }


def verify(client, names):
    wanted = expected(client)
    if not wanted and any(Path("skills").rglob("SKILL.md")):
        print(client, "нет подключённых навыков из каталога")
    missing = wanted - set(names)
    if missing:
        raise RuntimeError(f"{client}: не обнаружены {sorted(missing)}")
    print(client, "· навыков Harnexus обнаружено", len(wanted))


if os.environ["HARNEXUS_CLIENT"] == "codex":
    with sp.Popen(
        ["codex", "app-server"], stdin=sp.PIPE, stdout=sp.PIPE, text=True
    ) as p:

        def request(number, method, params):
            msg = {"method": method, "params": params}
            if number:
                msg["id"] = number
            print(json.dumps(msg), file=p.stdin, flush=True)
            if not number:
                return
            for line in p.stdout:
                reply = json.loads(line)
                if reply.get("id") == number:
                    if "error" in reply:
                        raise RuntimeError(f"Codex · ошибка {method}")
                    return reply["result"]
            raise RuntimeError(f"Codex · нет ответа на {method}")

        request(
            1,
            "initialize",
            {
                "clientInfo": {"name": "harnexus", "version": "1"},
                "capabilities": {"experimentalApi": True},
            },
        )
        request(0, "initialized", {})
        skills = request(2, "skills/list", {"cwds": [os.getcwd()], "forceReload": True})
        skills = skills["data"][0]["skills"]
        rows = []
        cursor = None
        number = 3
        while not skills_only:
            page = request(number, "mcpServerStatus/list", {"cursor": cursor})
            rows.extend(page["data"])
            cursor = page.get("nextCursor")
            if not cursor:
                break
            number += 1
        failed = [] if skills_only else check_codex(rows, servers)
        p.stdin.close()
        p.wait(timeout=10)
        verify(
            "codex",
            [s["name"] for s in skills if s["enabled"]],
        )

if os.environ["HARNEXUS_CLIENT"] == "opencode":
    env = dict(os.environ, OPENCODE_PASSWORD=secrets.token_urlsafe(32))
    with sp.Popen(
        ["opencode", "serve", "--hostname", "127.0.0.1", "--port", "0"],
        stdout=sp.PIPE,
        stderr=sp.STDOUT,
        text=True,
        env=env,
    ) as server:
        try:
            url = next(
                line.split()[-1]
                for line in server.stdout
                if "server listening on http://127.0.0.1:" in line
            )

            def api(path):
                with tempfile.TemporaryFile() as output:
                    sp.run(
                        ["opencode", "api", "--server", url, "GET", "/api/" + path],
                        env=env,
                        stdout=output,
                        check=True,
                        timeout=20,
                    )
                    output.seek(0)
                    return json.load(output)["data"]

            for _ in range(20):
                skills = api("skill")
                if skills and expected("opencode").issubset(
                    {s["name"] for s in skills}
                ):
                    break
                time.sleep(0.5)
            verify("opencode", [s["name"] for s in skills])
            if skills_only:
                raise SystemExit(0)
            # Skills can be ready before third-party plugins finish loading.
            for _ in range(30):
                plugins = {p["id"]: p["state"]["status"] for p in api("plugin")}
                if plugins.get("context-mode") == "active":
                    break
                time.sleep(0.5)
            if plugins.get("context-mode") != "active":
                raise RuntimeError("OpenCode не активировал Context Mode")
            print("OpenCode Context Mode active")
            for _ in range(15):
                status = sp.check_output(
                    ["opencode", "mcp", "list", "--server", url],
                    env=env,
                    text=True,
                    timeout=15,
                )
                if "pending" not in status.lower() and "codebase-memory-mcp" in status:
                    break
                time.sleep(1)
            print(status.strip())
            failed = check_opencode(status, servers)
        finally:
            server.terminate()
            server.wait(timeout=10)


if not skills_only:
    failed.extend(asyncio.run(browsers(servers)))
if failed:
    raise SystemExit("Ошибка MCP · " + ", ".join(sorted(set(failed))))
