"""Generate native configuration files only in Harnexus's own data directory."""

import json
import os
import subprocess as sp
import sys
import tomllib
from pathlib import Path

root = Path(os.environ["HARNEXUS_HOME"])
clients = sys.argv[1:]
source = Path("skills").resolve(strict=True)
config = Path(os.environ["SKILLSHARE_CONFIG"])
config.parent.mkdir(parents=True, exist_ok=True)
if config.exists():
    # Keep user filters and settings from the dashboard across installs.
    lines = config.read_text().splitlines()
    for i, line in enumerate(lines):
        if line.startswith("source:"):
            lines[i] = "source: " + json.dumps(str(source), ensure_ascii=False)
            break
    else:
        sys.exit(f"Проверьте source в {config}")
    config.write_text("\n".join(lines) + "\n")
    targets = json.loads(
        sp.check_output(["skillshare", "target", "list", "-g", "--json"])
    )
    known = {item["name"] for item in targets["targets"]}
    for client in clients:
        if client not in known:
            sp.run(
                ["skillshare", "target", "add", client, root / client / "skills", "-g"],
                check=True,
            )
else:
    # JSON string quoting is valid YAML, including paths containing spaces.
    lines = [
        "source: " + json.dumps(str(source), ensure_ascii=False),
        "mode: merge",
        "target_naming: standard",
        "targets:",
    ]
    for client in clients:
        target = root / client / "skills"
        lines += [
            f"  {client}:",
            "    path: " + json.dumps(str(target), ensure_ascii=False),
        ]
    config.write_text("\n".join(lines) + "\n")

if "opencode" in clients:
    file = Path(os.environ["OPENCODE_CONFIG"])
    file.parent.mkdir(parents=True, exist_ok=True)
    spec = tomllib.loads(Path("nexus.toml").read_text())
    servers = {}
    for name, item in spec["mcp_servers"].items():
        if "url" in item:
            servers[name] = {"type": "remote", "url": item["url"]}
        else:
            servers[name] = {
                "type": "local",
                "command": [item["command"], *item.get("args", [])],
            }
    guide = file.parent / "AGENTS.md"
    guide.write_text(
        "Use rtk git status and rtk git diff for compact summaries, rtk bypass for exact output. For large logs, send the full stream once to ctx_execute with intent, without grep or RTK. Use ctx_search for follow-ups. Never rerun side effects to recover output. Check the Yaak environment before sending requests. Ask before production changes, destructive actions or external messages.\n"
    )
    data = {
        "$schema": "https://opencode.ai/config.json",
        "mcp": {"servers": servers},
        "plugins": [str(root / "runtime/node_modules/context-mode")],
        "skills": [str(file.parent / "skills")],
        "instructions": [str(guide)],
    }
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
