# Загружается из install.sh
mkdir -p "$root/bin"
case $(uname -sm) in
  "Linux x86_64") arch=amd64; digest=b3b9b918166ea2b5eb6e4565bf0cf1b6d00499be3cf9d020a924c981d38d734c ;;
  "Linux aarch64") arch=arm64; digest=922e2920ea5db10227d6cd2da04b52fbab369e1dbd792cb5d4df35065f7c8bcc ;;
  *) echo "Поддерживается Linux x86_64 или arm64"; exit 1 ;;
esac
if [[ ! -x $root/bin/skillshare ]] || [[ $("$root/bin/skillshare" --version) != *v0.38.6* ]]; then
  tmp=$(mktemp -d "$root/download.XXXXXXXX")
  curl --retry 2 -fsSL "https://github.com/runkids/skillshare/releases/download/v0.38.6/skillshare_0.38.6_linux_${arch}.tar.gz" -o "$tmp/release"
  echo "$digest  $tmp/release" | sha256sum -c -
  tar -xzf "$tmp/release" -C "$tmp" skillshare
  install -m755 "$tmp/skillshare" "$root/bin/skillshare"
  rm "$tmp/release" "$tmp/skillshare"
  rmdir "$tmp"
fi
if [[ ! -x $root/runtime/node_modules/.bin/node ]]; then
  npm install --prefix "$root/runtime" --no-fund --no-audit --save-exact node@24.24.0
  hash -r
fi
node -v
