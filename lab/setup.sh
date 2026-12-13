#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ ${CODEX_HOME:-} == "${NEXUS_ROOT:?source ./lab/profile.sh A}/"[ABCD]/.codex && $CODEX_HOME == "$HOME/.codex" ]]
# Только для отдельного профиля. Снимок не включает авторизацию и сеансы.
snapshot() {
    dest=$(mktemp -d "$HOME/backup.XXXXXXXX")
    for f in config.toml hooks.json AGENTS.md RTK.md; do
        if [[ -f $CODEX_HOME/$f ]]; then cp -p "$CODEX_HOME/$f" "$dest/"; fi
    done
    touch "$dest/.nexus-backup"
    echo "Backup $dest"
}
case ${1:-install} in
  restore)
    [[ $2 == "$HOME"/backup.* && -f $2/.nexus-backup && ! -L $2 && ${2%/*} == "$HOME" ]]
    snapshot
    for f in config.toml hooks.json AGENTS.md RTK.md; do
        if [[ -f $2/$f ]]; then cp -p "$2/$f" "$CODEX_HOME/"; else rm -f "$CODEX_HOME/$f"; fi
    done
    exit ;;
  install) snapshot ;;
  *) exit 2 ;;
esac
for cmd in codex rtk codebase-memory-mcp; do "$cmd" --version; done
if [[ ! -e $CODEX_HOME/config.toml ]]; then
    cp base.toml "$CODEX_HOME/config.toml"
    if [[ ${HOME##*/} == D ]]; then cat split.toml >> "$CODEX_HOME/config.toml"; fi
fi
python3 - "$CODEX_HOME/config.toml" <<'PY'
import sys,tomllib
cfg=tomllib.load(open(sys.argv[1],'rb'))
for k in ('use_memories','generate_memories'):
    if cfg.get('memories',{}).get(k) is not False:
        sys.exit('Проверьте [memories] в тестовом профиле')
PY
case ${HOME##*/} in
  B|D) rtk init -g --codex ;;
esac
case ${HOME##*/} in
  C|D)
    if [[ ! -x $NEXUS_ROOT/runtime/node_modules/.bin/node ]]; then
        npm install --prefix "$NEXUS_ROOT/runtime" --no-fund --no-audit node@24.24.0
    fi
    hash -r
    node -v
    if [[ ! -d $CODEX_HOME/plugins/cache/context-mode/context-mode/2.2.17 ]]; then
        codex plugin marketplace add mksglu/context-mode --ref v2.2.17
        codex plugin add context-mode@context-mode
    fi
    echo 'Проверьте /hooks по README перед запуском тестов.' ;;
esac
codex mcp list
