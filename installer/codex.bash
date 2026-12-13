# Harnexus: use its Node runtime only for interactive Codex and its children.
if [[ $- == *i* && -x ${XDG_DATA_HOME:-$HOME/.local/share}/harnexus/runtime/node_modules/.bin/node ]] && ! alias codex &>/dev/null && ! declare -F codex &>/dev/null; then
  alias codex='PATH="${XDG_DATA_HOME:-$HOME/.local/share}/harnexus/runtime/node_modules/.bin:$PATH" codex'
fi
