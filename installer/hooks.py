import json
import os
import shlex
import sys
import tomllib
from pathlib import Path

home = Path(os.environ["CODEX_HOME"])
plugin = Path(sys.argv[1])
cfg = tomllib.loads((home / "config.toml").read_text())
key = "context-mode@context-mode:.codex-plugin/hooks.json:pre_tool_use:0:0"
if cfg["hooks"]["state"][key].get("enabled") is not False:
    sys.exit("Сначала отключите PreToolUse плагина в /hooks")
path = home / "hooks.json"
data = json.loads(path.read_text())
groups = data["hooks"]["PreToolUse"]
matcher = "^(apply_patch|mcp__context_mode__ctx_.*)$"
cmd = "node " + shlex.quote(str(plugin / "hook.mjs")) + " --agent codex"
entry = {
    "matcher": matcher,
    "hooks": [{"type": "command", "command": cmd, "timeout": 5}],
}
if entry not in groups:
    if any("hook.mjs" in h.get("command", "") for g in groups for h in g["hooks"]):
        sys.exit(
            "Уже есть пользовательский hook.mjs. Проверьте /hooks перед обновлением."
        )
    groups.append(entry)
    tmp = path.with_suffix(".nexus.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)
guide = home / "AGENTS.md"
rule = """<!-- harnexus -->
For large logs, send the complete output once to ctx_execute with intent, without RTK or grep before indexing. Use ctx_search for follow-ups. Never rerun side effects to recover output. Use rtk bypass for exact diffs.
Use CBM for code relationships, Context7 for specific public API questions and Yaak for API requests. Check the Yaak environment before sending. Ask before production changes, destructive actions or external messages.
"""
if not guide.exists() or "<!-- harnexus -->" not in guide.read_text():
    with guide.open("a") as out:
        out.write("\n" + rule)
