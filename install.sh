#!/usr/bin/env bash
# Установка отдельного пользовательского профиля. Не меняет основной ~/.codex.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
source ./activate.sh
root=${CODEX_HOME%/*}
case ${1:-install} in
  check)
    [[ -s $SKILLSHARE_CONFIG ]] || { echo "Сначала запустите ./install.sh"; exit 1; }
    if [[ -f $CODEX_HOME/config.toml ]]; then python3 tests/profile.py; fi
    exec python3 tests/clients.py ;;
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
clients=()
for client in codex opencode; do
  if command -v "$client" >/dev/null; then clients+=("$client"); fi
done
(( ${#clients[@]} )) || { echo 'Нужен Codex CLI или OpenCode 2.x' >&2; exit 1; }
for cmd in rtk codebase-memory-mcp npm python3 git tar curl sha256sum; do
  command -v "$cmd" >/dev/null || { echo "Не установлен $cmd" >&2; exit 1; }
done
python3 -c 'import tomllib'
mkdir -p "$root/bin"
case $(uname -sm) in
  "Linux x86_64") arch=amd64; digest=b3b9b918166ea2b5eb6e4565bf0cf1b6d00499be3cf9d020a924c981d38d734c ;;
  "Linux aarch64") arch=arm64; digest=922e2920ea5db10227d6cd2da04b52fbab369e1dbd792cb5d4df35065f7c8bcc ;;
  *) echo "Поддерживается Linux x86_64 или arm64"; exit 1 ;;
esac
if [[ ! -x $root/bin/skillshare ]] || [[ $("$root/bin/skillshare" --version) != *v0.38.6* ]]; then
  tmp=$(mktemp -d "$root/download.XXXXXXXX")
  curl --retry 2 -fsSL "https://github.com/runkids/skillshare/releases/download/v0.38.6/skillshare_0.38.6_linux_${arch}.tar.gz" -o "$tmp/release"
  echo "$digest  $tmp/release" | sha256sum -c -
  tar -xzf "$tmp/release" -C "$tmp" skillshare
  install -m755 "$tmp/skillshare" "$root/bin/skillshare"
  rm "$tmp/release" "$tmp/skillshare"
  rmdir "$tmp"
fi
if [[ ! -x $root/runtime/node_modules/.bin/node ]]; then
  npm install --prefix "$root/runtime" --no-fund --no-audit --save-exact node@24.24.0
  hash -r
fi
node -v
if command -v opencode >/dev/null; then
  [[ $(opencode --version)  =~ (^|[[:space:]])v?2\. ]] || { echo 'Нужен OpenCode 2.x'; exit 1; }
  if [[ ! -f $root/runtime/node_modules/context-mode/opencode/plugin.js ]]; then
    npm_cmd=(npm)
    # Fedora ships npm with a version-specific Node shebang.
    if head -n1 "$(command -v npm)" | grep -q '^#!/usr/bin/node-'; then
      npm_cmd=(node "$(readlink -f "$(command -v npm)")")
    fi
    "${npm_cmd[@]}" install --prefix "$root/runtime" --no-fund --no-audit --save-exact context-mode@2.2.17
  fi
fi
if command -v codex >/dev/null; then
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
rule = """<!-- harnexus -->
For large logs, send the complete output once to ctx_execute with intent, without RTK or grep before indexing. Use ctx_search for follow-ups. Never rerun side effects to recover output. Use rtk bypass for exact diffs.
Use CBM for code relationships, Context7 for specific public API questions and Yaak for API requests. Check the Yaak environment before sending. Ask before production changes, destructive actions or external messages.
"""
if "<!-- harnexus -->" not in guide.read_text():
    with guide.open("a") as out:
        out.write("\n"+rule)
PY
  python3 tests/profile.py
fi
python3 integrations.py "${clients[@]}"
./skills.sh sync
echo 'Готово. source ./activate.sh подключит Harnexus в этой оболочке. В Codex проверьте /hooks.'
