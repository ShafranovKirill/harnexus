"""Read the Codex app-server hook inventory without running a model."""

import json
import os
import subprocess as sp
import sys

kind = sys.argv[1]
operation, options = {
    "hooks": ("hooks/list", {"cwds": [os.getcwd()]}),
    "skills": ("skills/list", {"cwds": [os.getcwd()], "forceReload": True}),
    "check": (
        "mcpServerStatus/list",
        {
            "serverName": sys.argv[2] if len(sys.argv) > 2 else "",
            "detail": "toolsAndAuthOnly",
        },
    ),
}[kind]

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
        (2, operation, options),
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

data = response["result"]["data"]
if kind == "skills":
    print(
        json.dumps(
            [
                {
                    k: s.get(k)
                    for k in (
                        "name",
                        "description",
                        "enabled",
                        "pluginId",
                        "scope",
                        "path",
                    )
                }
                for s in data[0]["skills"]
            ]
        )
    )
    sys.exit()
if kind == "check":
    row = next((x for x in data if x["name"] == sys.argv[2]), {})
    status = row.get("runtimeStatus")
    if row.get("toolsError"):
        status = "failed"
    elif row.get("tools"):
        status = "connected"
    print(
        json.dumps({"status": status or "unknown", "count": len(row.get("tools", {}))})
    )
    sys.exit()
hooks = data[0]["hooks"]
for h in hooks:
    cmd = h.get("command", "")
    h["name"] = (
        "RTK"
        if cmd.startswith("rtk hook")
        else "Context Mode"
        if "hook.mjs" in cmd
        else "Другой хук"
    )
print(
    json.dumps(
        [
            {
                k: h.get(k)
                for k in ("name", "eventName", "matcher", "enabled", "trustStatus")
            }
            for h in hooks
        ]
    )
)
