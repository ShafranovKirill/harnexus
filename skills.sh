#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
client=codex
if (( $# > 1 )) && [[ ${!#} == codex || ${!#} == opencode ]]; then
  client=${!#}
  set -- "${@:1:$#-1}"
fi
source ./activate.sh "$client"
exec python3 -m installer.skills "$@"
