# source ./activate.sh [codex|opencode]
export HARNEXUS_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/harnexus"
export HARNEXUS_CLIENT="${1:-codex}"
case "$HARNEXUS_CLIENT" in
  codex)
    export CODEX_HOME="$HOME/.codex"
    if [[ ${OPENCODE_CONFIG:-} == "$HARNEXUS_HOME/opencode/opencode.json" ]]; then unset OPENCODE_CONFIG; fi ;;
  opencode) export OPENCODE_CONFIG="$HARNEXUS_HOME/opencode/opencode.json" ;;
  *) echo 'Укажите codex или opencode' >&2; return 2 ;;
esac
export SKILLSHARE_CONFIG="$HARNEXUS_HOME/skillshare/$HARNEXUS_CLIENT.yaml"
case ":$PATH:" in
  *":$HARNEXUS_HOME/bin:"*) ;;
  *) export PATH="$HARNEXUS_HOME/bin:$HARNEXUS_HOME/runtime/node_modules/.bin:$HOME/.local/bin:$PATH" ;;
esac
