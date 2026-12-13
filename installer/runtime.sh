# Загружается из install.sh
mkdir -p "$root"
if [[ ! -x $root/runtime/node_modules/.bin/node ]]; then
  npm install --prefix "$root/runtime" --no-fund --no-audit --save-exact node@24.24.0
  hash -r
fi
node -v
