# Загружается из install.sh
mkdir -p "$CODEX_HOME"
backup=$(mktemp -d "$root/backup.XXXXXXXX")
for f in config.toml hooks.json AGENTS.md RTK.md; do
  if [[ -f $CODEX_HOME/$f ]]; then cp -p "$CODEX_HOME/$f" "$backup/"; fi
done
echo "Снимок $backup"
python3 installer/prepare.py
python3 -m installer.servers codex
plugin=$CODEX_HOME/plugins/cache/context-mode/context-mode/$context_version
if [[ ! -f $plugin/hook.mjs ]]; then
  if ! grep -Fq '[marketplaces.context-mode]' "$CODEX_HOME/config.toml"; then
    codex plugin marketplace add mksglu/context-mode --ref "v$context_version"
  fi
  codex plugin add context-mode@context-mode
fi
test -f "$plugin/hook.mjs"
if [[ ! -e $root/rtk-present ]]; then rtk init -g --codex; fi
python3 installer/hooks.py "$plugin"
python3 tests/profile.py
