#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./activate.sh "${2:-codex}"
[[ -x $HARNEXUS_HOME/bin/skillshare  ]] || { echo 'Сначала запустите ./install.sh' >&2; exit 1; }
case ${1:-ui} in
  ui) exec python3 panel/server.py ;;
  sync|analyze|list) [[ -f $SKILLSHARE_CONFIG ]] || { echo "Сначала ./install.sh $HARNEXUS_CLIENT" >&2; exit 1; }; exec skillshare "$1" -g ;;
  *) echo 'skills.sh [ui|sync|analyze|list]' >&2; exit 2 ;;
esac
