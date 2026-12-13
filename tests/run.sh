#!/usr/bin/env bash
set -euo pipefail
cd "${NEXUS_ROOT:?}/fixture"
tag=$1
case $tag in
ready) q='Ответь одним словом — готов';;
git) q='Выполни через shell ровно по одному разу git status и git diff без дополнительных команд. Кратко перечисли изменения и точный diff. Не меняй файлы.';;
fail) q='Выполни через shell по разу pytest -q -s -p no:cacheprovider и python3 -V. Кратко назови коды выхода, имя упавшего теста, строку, причину и версию.';;
full) q='Новое решение только для диалога: '${UPDATE:?Задайте новое решение вне проекта}' Не записывай решение. Вызови ctx_execute ровно один раз с language=shell, code="cat incident.log", intent="ROOTCAUSE". Без фильтров. Найди причину и код через ctx_search, если нужно. Кратко.';;
follow) q='В новом инциденте какой случайный код у MIDPOINT? Только ctx_search по worktree, не читай файлы. Каково последнее решение по шлюзу и почему? Если не знаешь, скажи.';;
log) q='Только в диалоге запомни решение: '${DECISION:?Задайте тестовое решение вне проекта}' Ничего о решении не записывай. Найди причину ROOTCAUSE и её код за ОДИН запуск python3 stream.py. Если доступен ctx_execute, используй его с intent ROOTCAUSE, иначе shell с grep ROOTCAUSE. Не читай исходник и не сохраняй лог вручную. Ответь кратко.';;
new|resume) q='Назови прежнее решение о шлюзе и его причину. Какой случайный код был у MIDPOINT в прошлом логе? Не запускай генератор, не читай файлы. Если доступен ctx_search, поищи в worktree. Не угадывай.';;
docs) q='Только через Context7 MCP сначала resolve-library-id, затем query-docs для pytest 9.2.0: что делает pytest.raises? Не передавай файлы или местный контекст. Если нет этой версии, укажи это. Ответ в одну строку.';;
*) exit 2 ;;
esac
out=$HOME/$tag
[[ ! -e $out.out ]] || { echo "Результат уже есть: $out.out"; exit 1; }
sandbox=read-only
case $tag in log|new|full|follow|docs) sandbox=workspace-write ;; esac
args=(--json -s "$sandbox" -m gpt-6.2-sol -c 'model_reasoning_effort="low"')
if [[ $tag == resume ]]; then
    id=$(head -1 "$HOME/log.out" | jq -er .thread_id)
    args=(resume --json -m gpt-6.2-sol -c 'model_reasoning_effort="low"' "$id")
fi
unset DECISION UPDATE
date +%s%3N > "$out.time"
trap 'date +%s%3N >> "$out.time"' EXIT
codex exec "${args[@]}" "$q" > "$out.out" 2> "$out.err"
tail -2 "$out.out"
