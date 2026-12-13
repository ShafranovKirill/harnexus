"""Preserve existing Codex settings when adding Context Mode."""

import json
import os
import tomllib
from pathlib import Path

home = Path(os.environ["CODEX_HOME"])
root = Path(os.environ["HARNEXUS_HOME"])
cfg = home / "config.toml"
raw = cfg.read_text() if cfg.exists() else ""
data = tomllib.loads(raw)
key = "context-mode@context-mode:.codex-plugin/hooks.json:pre_tool_use:0:0"
state = data.get("hooks", {}).get("state", {}).get(key)
if state is not None and state.get("enabled") is not False:
    raise SystemExit("В /hooks сначала отключите общий PreToolUse Context Mode.")
if "context-mode" in data.get("mcp_servers", {}):
    raise SystemExit(
        "Обнаружен отдельный сервер context-mode. Проверьте конфигурацию перед установкой плагина."
    )
hooks = home / "hooks.json"
groups = (
    json.loads(hooks.read_text()).get("hooks", {}).get("PreToolUse", [])
    if hooks.exists()
    else []
)
present = root / "rtk-present"
if any(h.get("command") == "rtk hook codex" for g in groups for h in g["hooks"]):
    present.touch()
else:
    present.unlink(missing_ok=True)
if state is None:
    updated = raw + "\n" + Path("installer/codex.toml").read_text()
    tomllib.loads(updated)
    with cfg.open("a") as out:
        out.write(updated[len(raw) :])
