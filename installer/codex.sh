# Загружается из install.sh
mkdir -p "$CODEX_HOME"
if [[ ! -e $root/.nexus ]]; then
  [[ -z $(ls -A "$CODEX_HOME") ]] || { echo "Профиль занят: $CODEX_HOME" >&2; exit 1; }
  cp installer/codex.toml "$CODEX_HOME/config.toml"
  touch "$root/.nexus"
fi
backup=$(mktemp -d "$root/backup.XXXXXXXX")
for f in config.toml hooks.json AGENTS.md RTK.md; do
  if [[ -f $CODEX_HOME/$f ]]; then cp -p "$CODEX_HOME/$f" "$backup/"; fi
done
echo "Снимок $backup"
python3 -m installer.servers codex
plugin=$CODEX_HOME/plugins/cache/context-mode/context-mode/$context_version
if [[ ! -f $plugin/hook.mjs ]]; then
  if ! grep -Fq '[marketplaces.context-mode]' "$CODEX_HOME/config.toml"; then
    codex plugin marketplace add mksglu/context-mode --ref "v$context_version"
  fi
  codex plugin add context-mode@context-mode
fi
test -f "$plugin/hook.mjs"
rtk init -g --codex
python3 installer/hooks.py "$plugin"
python3 tests/profile.py
