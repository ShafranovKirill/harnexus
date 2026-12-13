#!/usr/bin/env bash
# Установка отдельного пользовательского профиля. Не меняет основной ~/.codex.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
source ./activate.sh
root=$HARNEXUS_HOME
context_version=2.2.17
case ${1:-install} in
  check)
    [[ -s $SKILLSHARE_CONFIG ]] || { echo "Сначала запустите ./install.sh"; exit 1; }
    python3 -m installer.servers check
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
for cmd in rtk npm python3 git tar curl sha256sum; do
  command -v "$cmd" >/dev/null || { echo "Не установлен $cmd" >&2; exit 1; }
done
python3 -c 'import tomllib'
python3 -m installer.servers validate
source installer/runtime.sh
for client in "${clients[@]}"; do
  source "installer/$client.sh"
done
python3 installer/skills.py "${clients[@]}"
./skills.sh sync
echo 'Готово. source ./activate.sh подключит Harnexus в этой оболочке. В Codex проверьте /hooks.'
