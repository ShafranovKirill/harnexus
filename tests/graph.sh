#!/usr/bin/env bash
# Работает только с новым временным проектом. Удаляется его собственный индекс.
set -euo pipefail
dir=$(mktemp -d "${NEXUS_ROOT:?}/graph.XXXXXXXX")
cd "$dir"
git init -q
name=nexus_${dir##*.}
cbm=codebase-memory-mcp
projects=$("$cbm" cli list_projects --limit 100)
if grep -Fq "$name" <<< "$projects"; then exit 1; fi
printf 'def alpha(): return 1\ndef beta(): return 2\ndef entry(): return alpha()\n' > demo.py
for target in alpha beta; do
    "$cbm" cli index_repository --name "$name" --repo-path "$dir" >/dev/null
    "$cbm" cli index_status --project "$name" | grep -E 'root_path|watched|status: ready'
    "$cbm" cli trace_path --project "$name" --function-name entry --direction outbound | grep -F "demo.$target "
    if [[ $target == alpha ]]; then sed -i 's/return alpha()/return beta()/' demo.py; fi
done
"$cbm" cli delete_project --project "$name"
