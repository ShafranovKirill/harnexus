# Один набор инструментов для всей оболочки.
export HARNEXUS_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/harnexus"
export CODEX_HOME="$HARNEXUS_HOME/codex"
export OPENCODE_CONFIG="$HARNEXUS_HOME/opencode/opencode.json"
export SKILLSHARE_CONFIG="$HARNEXUS_HOME/skillshare/config.yaml"
case ":$PATH:" in
  *":$HARNEXUS_HOME/bin:"*) ;;
  *) export PATH="$HARNEXUS_HOME/bin:$HARNEXUS_HOME/runtime/node_modules/.bin:$HOME/.local/bin:$PATH" ;;
esac
