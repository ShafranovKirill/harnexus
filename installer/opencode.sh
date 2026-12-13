# Загружается из install.sh
[[ $(opencode --version)  =~ (^|[[:space:]])v?2\. ]] || { echo 'Нужен OpenCode 2.x'; exit 1; }
if [[ ! -f $root/runtime/node_modules/context-mode/opencode/plugin.js ]]; then
  npm_cmd=(npm)
  # Fedora ships npm with a version-specific Node shebang.
  if head -n1 "$(command -v npm)" | grep -q '^#!/usr/bin/node-'; then
    npm_cmd=(node "$(readlink -f "$(command -v npm)")")
  fi
  "${npm_cmd[@]}" install --prefix "$root/runtime" --no-fund --no-audit --save-exact "context-mode@$context_version"
fi
python3 -m installer.opencode
