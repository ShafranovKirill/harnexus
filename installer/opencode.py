"""Generate only the Harnexus overlay. OpenCode merges personal settings."""

import json
import os
from pathlib import Path

from installer.skills import catalog
from installer.servers import existing_servers, installation_servers, opencode_servers

root = Path(os.environ["HARNEXUS_HOME"])
file = Path(os.environ["OPENCODE_CONFIG"])
file.parent.mkdir(parents=True, exist_ok=True)
servers = opencode_servers(installation_servers())
servers.update(existing_servers("opencode"))
guide = file.parent / "AGENTS.md"
rule = (
    "Use rtk git status and rtk git diff for compact summaries, rtk bypass for exact output. For large logs, send the full stream once to ctx_execute with intent, without grep or RTK. Use ctx_search for follow-ups. Never rerun side effects to recover output. Check the Yaak environment before sending requests. Ask before production changes, destructive actions or external messages.\n"
)
if not guide.exists() or rule.strip() not in guide.read_text():
    with guide.open("a") as out:
        out.write(("\n" if out.tell() else "") + rule)
data = {
    "$schema": "https://opencode.ai/config.json",
    "mcp": {"servers": servers},
    "plugins": [str(root / "runtime/node_modules/context-mode")],
    "permissions": [
        {"action": "skill", "resource": name, "effect": "ask"}
        for name, item in catalog().items() if item["modules"]
    ],
    "skills": [str(file.parent / "skills")],
    "instructions": [str(guide)],
}
file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
