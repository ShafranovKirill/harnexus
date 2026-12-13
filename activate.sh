# Bash: source ./activate.sh
export CODEX_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/codex-nexus/codex"
case ":$PATH:" in
  *":${CODEX_HOME%/*}/runtime/node_modules/.bin:"*) ;;
  *) export PATH="${CODEX_HOME%/*}/runtime/node_modules/.bin:$HOME/.local/bin:$PATH" ;;
esac
