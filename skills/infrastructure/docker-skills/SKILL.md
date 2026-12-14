---
name: docker-skills
description: "Docker Skills — Dockerfile и Compose, docker-build-strategies и docker-compose-patterns. Только по прямому запросу."
---

Определи абсолютный путь к файлу `catalog` рядом с этим SKILL.md и сохрани его в переменной `catalog`. Из рабочего каталога проекта выполни `"$catalog" info docker-skills`. Выбери один подходящий модуль, при неоднозначности уточни выбор. Прочитай только его через `"$catalog" read docker-skills ИМЯ_МОДУЛЯ`. Ищи ресурсы рядом с оригиналом по пути из первой строки вывода.

Для Dockerfile и кеширования слоёв выбирай docker-build-strategies, для Compose — docker-compose-patterns. Начни со статического анализа. Скрипт verify-build.sh собирает образ, поэтому не запускай его без разрешения. Не запускай контейнеры и не меняй серверы без явного запроса.

Соблюдай правила проекта. Не подключай другие навыки, плагины или сервисы без запроса.
