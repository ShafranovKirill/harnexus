#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./activate.sh
[[ -x $HARNEXUS_HOME/bin/skillshare && -f $SKILLSHARE_CONFIG ]] || { echo 'Сначала запустите ./install.sh' >&2; exit 1; }
case ${1:-ui} in
  ui) exec skillshare ui -g --host 127.0.0.1 --port 19420 --no-open ;;
  sync|analyze|list) exec skillshare "$1" -g ;;
  *) echo 'skills.sh [ui|sync|analyze|list]' >&2; exit 2 ;;
esac
