#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ ${1:-} == sync ]] || { echo 'skills.sh sync [codex|opencode]' >&2; exit 2; }
source ./activate.sh "${2:-codex}"
exec python3 installer/skills.py
