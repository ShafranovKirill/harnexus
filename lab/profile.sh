# source ./lab/profile.sh D   (в отдельной оболочке)
if [[ ! ${1:-} =~ ^[ABCD]$ || -n ${NEXUS_ROOT:-} ]]; then
    echo 'Укажите A, B, C или D в чистом терминале' >&2
    return 2
fi
umask 077
export NEXUS_ROOT="$HOME/.cache/harnexus-lab"
export CBM_CACHE_DIR="${CBM_CACHE_DIR:-$HOME/.cache/codebase-memory-mcp}"
export HOME="$NEXUS_ROOT/$1"
export CODEX_HOME="$HOME/.codex" XDG_CONFIG_HOME="$HOME/.config" XDG_CACHE_HOME="$HOME/.cache"
export XDG_DATA_HOME="$HOME/.local/share" XDG_STATE_HOME="$HOME/.local/state"
export PATH="$NEXUS_ROOT/runtime/node_modules/.bin:$NEXUS_ROOT/venv/bin:$PATH"
mkdir -p "$CODEX_HOME"
