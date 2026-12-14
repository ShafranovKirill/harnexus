#!/usr/bin/env bash
# Один клиент на запуск. Существующие настройки сохраняются.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
action=${1:-install}
case "$action" in
  codex|opencode) client=$action; action=install ;;
  *) client=${2:-codex} ;;
esac
source ./activate.sh "$client"
root=$HARNEXUS_HOME
context_version=2.2.17
case "$action" in
  check)
    ./skills.sh check "$client"
    python3 -m installer.servers check
    if [[ $client == codex ]]; then python3 tests/profile.py; fi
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
  *) echo 'install.sh [install|check] [codex|opencode] или install.sh auto-index' >&2; exit 2 ;;
esac
for cmd in "$client" rtk npm python3 git; do
  command -v "$cmd" >/dev/null || { echo "Не установлен $cmd" >&2; exit 1; }
done
python3 -c 'import tomllib'
HARNEXUS_MCP_SELECTION=$(python3 -m installer.servers select)
export HARNEXUS_MCP_SELECTION
source installer/runtime.sh
source "installer/$client.sh"
./skills.sh sync "$client"
echo "Готово. Для этой оболочки выполните source ./activate.sh $client"
if [[ $client == codex ]]; then echo "Проверьте доверие в /hooks."; fi
