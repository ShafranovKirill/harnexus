#!/usr/bin/env bash
# Установка отдельного пользовательского профиля. Не меняет основной ~/.codex.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
source ./activate.sh
root=${CODEX_HOME%/*}
case ${1:-install} in
  check) exec python3 tests/profile.py ;;
  auto-index)
    # Настройки общего daemon, только по отдельной команде.
    for key in auto_index auto_watch watcher_enabled; do
      printf '%s было ' "$key"
      codebase-memory-mcp config get "$key"
      codebase-memory-mcp config set "$key" true
    done
    exit ;;
  install) ;;
  *) echo 'install.sh [install|check|auto-index]' >&2; exit 2 ;;
esac
for cmd in codex rtk codebase-memory-mcp npm python3 git; do
  command -v "$cmd" >/dev/null || { echo "Не установлен $cmd" >&2; exit 1; }
done
python3 -c 'import tomllib'
mkdir -p "$CODEX_HOME"
if [[ ! -e $root/.nexus ]]; then
  [[ -z $(ls -A "$CODEX_HOME") ]] || { echo "Профиль занят: $CODEX_HOME" >&2; exit 1; }
  cp nexus.toml "$CODEX_HOME/config.toml"
  touch "$root/.nexus"
fi
backup=$(mktemp -d "$root/backup.XXXXXXXX")
for f in config.toml hooks.json AGENTS.md RTK.md; do
  if [[ -f $CODEX_HOME/$f ]]; then cp -p "$CODEX_HOME/$f" "$backup/"; fi
done
echo "Снимок $backup"
if [[ ! -x $root/runtime/node_modules/.bin/node ]]; then
  npm install --prefix "$root/runtime" --no-fund --no-audit node@24.24.0
  hash -r
fi
node -v
plugin=$CODEX_HOME/plugins/cache/context-mode/context-mode/2.2.17
if [[ ! -f $plugin/hook.mjs ]]; then
  if ! grep -Fq '[marketplaces.context-mode]' "$CODEX_HOME/config.toml"; then
    codex plugin marketplace add mksglu/context-mode --ref v2.2.17
  fi
  codex plugin add context-mode@context-mode
fi
test -f "$plugin/hook.mjs"
rtk init -g --codex
python3 - "$plugin" <<'PY'
import json, os, shlex, sys, tomllib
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
entry = {"matcher":matcher, "hooks":[{"type":"command","command":cmd,"timeout":5}]}
if entry not in groups:
    if any("hook.mjs" in h.get("command","") for g in groups for h in g["hooks"]):
        sys.exit("Уже есть пользовательский hook.mjs. Проверьте /hooks перед обновлением.")
    groups.append(entry)
    tmp = path.with_suffix(".nexus.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n")
    tmp.replace(path)
guide = home / "AGENTS.md"
rule = """<!-- codex-nexus -->
For large logs, send the complete output once to ctx_execute with intent, without RTK or grep before indexing. Use ctx_search for follow-ups. Never rerun side effects to recover output. Use rtk bypass for exact diffs.
Use CBM for code relationships, Context7 for specific public API questions and Yaak for API requests. Check the Yaak environment before sending. Ask before production changes, destructive actions or external messages.
"""
if "<!-- codex-nexus -->" not in guide.read_text():
    with guide.open("a") as out:
        out.write("\n"+rule)
PY
python3 tests/profile.py
echo 'В новой оболочке выполните source ./activate.sh и проверьте /hooks в Codex.'
