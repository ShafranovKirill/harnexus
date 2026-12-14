# Harnexus

Harnexus настраивает инструменты для уже установленного Codex CLI или OpenCode на Linux. По умолчанию `./install.sh` обновляет только Codex. Для OpenCode запустите `./install.sh opencode`. Можно установить оба профиля по очереди.

[Быстрый старт](#быстрый-старт-на-linux) · [Авторизация](#авторизация-и-доступ) · [Проверка и обновление](#проверка-и-обновление) · [Настройка каталога](mcp/README.md)

## Какие MCP подключаются

При чистой установке в базовый набор входят **Codebase Memory, RTK, Context Mode, Yaak и Context7**. RTK работает как утилита командной строки, Context Mode подключается плагином. Остальные три компонента настраиваются как MCP-серверы.

Установщик отдельно спрашивает о каждом дополнительном MCP. Ответьте `да` или `y`, чтобы добавить и включить сервер. Enter пропускает его. Без интерактивного терминала дополнительные серверы не добавляются. При повторной установке вопросы появляются только для отсутствующих серверов. Уже настроенные записи сохраняются, включая отключённые. Выбор делается отдельно для Codex и OpenCode.

Codex может запускать отдельные процессы локальных MCP в разных чатах и у субагентов. Чтобы снизить расход памяти в уже настроенном профиле, выполните из корня Harnexus:

```bash
python3 -m installer.servers disable-heavy codex
```

Команда выставляет `enabled = false` для существующих локальных Chrome DevTools, Playwright, Shadcn и Pencil в `~/.codex/config.toml`. Остальные настройки и записи с URL сохраняются. Команда ожидает отдельные таблицы вида `[mcp_servers.playwright]` и оставляет файл как есть, если правку нельзя внести безопасно. После сохранения работы полностью перезапустите Codex, чтобы применить настройки к сессиям. Чтобы вернуть конкретный инструмент, установите для него `enabled = true`.

| Включены по умолчанию | Для чего | Версия или адрес | Что требуется |
|---|---|---|---|
| [RTK](https://github.com/rtk-ai/rtk) | Сокращение вывода команд | Проверено с 1.2.1 | Установленный `rtk` в PATH |
| [Context Mode](https://github.com/mksglu/context-mode) | Индексация полных логов, поиск по выводу команд и восстановление контекста сессии | `2.2.17` | Настраивается автоматически, отдельный вход не нужен |
| [Codebase Memory](mcp/codebase-memory-mcp.toml) | Граф кода, поиск символов и связей | Проверено с 0.12.1 | Установленный `codebase-memory-mcp` в PATH, ресурсы Lens. Локально, без входа |
| [Context7](mcp/context7.toml) | Документация библиотек | `https://mcp.context7.com/mcp` | Интернет. В сборке ключ не задан |
| [Yaak](mcp/yaak.toml) | Коллекции API, окружения и запросы | `http://127.0.0.1:64343/mcp` | Запущенный Yaak Desktop с включённым MCP. Для запросов выберите окружение и настройте доступ к API в Yaak |

| По выбору | Для чего | Версия или адрес | Что требуется |
|---|---|---|---|
| [Chrome DevTools](mcp/chrome-devtools.toml) | Отладка страниц, сети и производительности | `chrome-devtools-mcp@1.16.0` | Chrome и `npx`. Изолированный профиль без окна |
| [Playwright](mcp/playwright.toml) | Проверка пользовательских сценариев | `@playwright/mcp@0.0.87` | Chrome и `npx`. Отдельный профиль без окна |
| [shadcn](mcp/shadcn.toml) | Поиск компонентов в реестрах проекта | `shadcn@4.24.1` | `npx` и настройки реестров проекта. Для закрытых реестров нужен свой доступ |
| [Figma](mcp/figma.toml) | Работа с макетами | `https://mcp.figma.com/mcp` | Интернет, OAuth в каждом клиенте и доступ к файлу |

| По выбору с учётными данными | Версия или источник | Что требуется для включения |
|---|---|---|
| [GitHub](mcp/github.toml) | Удалённый endpoint `api.githubcopilot.com/mcp/x/all/readonly` | `GITHUB_PAT_TOKEN` с правами чтения нужных репозиториев |
| [Grafana](mcp/grafana.toml) | `mcp-grafana@2.7.0` через `uvx` | `GRAFANA_URL` и `GRAFANA_SERVICE_ACCOUNT_TOKEN` для просмотра. Запись отключена флагом `--disable-write` |
| [Postgres MCP Pro](mcp/postgres.toml) | [Ревизия 03c9b31](https://github.com/crystaldba/postgres-mcp/commit/03c9b31684c178dff0a4139811626411083cebf6) через `uvx`, Python 3.12 | `DATABASE_URI` для отдельной роли только на чтение. Включён `--access-mode=restricted` |

Версии npm-пакетов, Grafana и ревизия Postgres закреплены в каталоге. Версии удалённых сервисов и Yaak определяет поставщик или локальная установка. Установщик не обновляет сами клиенты, Chrome, RTK, CBM и Yaak.

## Авторизация и доступ

Вход в сам клиент и доступ к MCP настраиваются отдельно. Для Figma выполните команды только для нужного клиента и завершите вход в браузере.

```bash
# Codex
source ./activate.sh codex
codex mcp login figma

# OpenCode
source ./activate.sh opencode
opencode mcp auth figma --standalone
```

Браузерные MCP запускают собственные профили. Авторизация на сайтах из вашего обычного Chrome в них не переносится.

Для GitHub, Grafana или PostgreSQL передайте нужные переменные через защищённое окружение процесса клиента. Если сервер уже добавлен, но выключен, измените `enabled` в секции Codex или `disabled` в профиле OpenCode. [Подробности настройки](mcp/README.md#доступ). Не сохраняйте токены и строки подключения в репозитории. Для GUI проверьте, что переменные доступны процессу приложения.

## Быстрый старт на Linux

Проверено на Fedora x86_64 с Codex CLI 0.177.4 и OpenCode 2.2.5. Для Linux arm64 предусмотрена загрузка, запуск на этой архитектуре не проверяли.

Нужны Bash, Git, Python 3.11+, npm и хотя бы один клиент [Codex CLI](https://github.com/openai/codex/releases/tag/rust-v0.177.4) или [OpenCode 2.x](https://opencode.ai/). Также нужны [RTK](https://github.com/rtk-ai/rtk/releases/tag/v1.2.1), [CBM с ресурсами Lens](https://github.com/DeusData/codebase-memory-mcp/releases/tag/v0.12.1), [Yaak Desktop](https://yaak.app/). Используйте подходящую сборку для архитектуры машины. Для свежего CBM используйте штатный установщик с `--skip-config`, чтобы не добавлять обработчики других клиентов. В Yaak включите локальный MCP на 127.0.0.1:64343 и откройте нужное рабочее пространство. Отдельный Yaak CLI не нужен.

Для браузерных инструментов нужен Google Chrome. Для запуска новых локальных серверов через npm нужен npx, для Grafana и Postgres MCP Pro — uvx из [uv](https://docs.astral.sh/uv/). При первом запуске эти команды загружают пакеты. Для PostgreSQL uvx использует Python 3.12 и при необходимости скачивает его отдельно.

Выполните из корня репозитория в Bash. При первой установке Harnexus загружает Node 24.24.0 и Context Mode 2.2.17. Проверьте доступ к npm и GitHub. Для работы плагина и проверки MCP отдельный ключ модели не нужен.

```bash
./install.sh
source ./activate.sh
./install.sh check
```

В уже авторизованном Codex повторный вход не нужен. Откройте доверенный проект, запустите `codex` и проверьте команды в `/hooks`. Подтвердите только те обработчики, которым доверяете. Установщик не выдаёт доверие. Перезапустите CLI после проверки.

Для Context Mode нужен Node 24.15+ в окружении клиента. `source ./activate.sh codex` добавляет локальный Node в текущую оболочку. Для запуска одной командой в интерактивном Bash можно подключить `source /полный/путь/к/harnexus/installer/codex.bash` в ~/.bashrc. Это псевдоним только для команды codex. Скрипт установки не меняет ~/.bashrc. Графические приложения и программы, запущенные вне Bash, псевдоним не получают.

### OpenCode по запросу

```bash
./install.sh opencode
source ./activate.sh opencode
./install.sh check opencode
opencode --standalone
```

Эта установка не настраивает Codex. Если используете сервер OpenCode, перезапустите его после активации. Когда нужны оба клиента, выполните установку отдельно для каждого.

### Где хранятся настройки

- Codex использует `~/.codex/config.toml`, `hooks.json` и `AGENTS.md`. Повторная установка добавляет недостающие серверы. Для перехода со старого Playwright или Chrome DevTools [обновите существующие секции](mcp/README.md#браузеры).
- OpenCode получает дополнительный файл `$HARNEXUS_HOME/opencode/opencode.json`. Установщик пересоздаёт его, а `source ./activate.sh opencode` задаёт `OPENCODE_CONFIG` в текущей оболочке.
- По умолчанию `HARNEXUS_HOME` равен `~/.local/share/harnexus`. Если задан `XDG_DATA_HOME`, используется `$XDG_DATA_HOME/harnexus`.
- Если GUI уже открыт, после обновления перезапустите его и проверьте список MCP. Убедитесь, что приложение использует тот же профиль и видит Node, `npx` и локальные команды в PATH. Проверка CLI запускает отдельный процесс.

## Навыки по запросу

Обычная установка скачивает закреплённые версии 21 внешнего источника и подключает их вместе со встроенным Production Release к выбранному клиенту. В Git Harnexus хранятся [адреса подмодулей](.gitmodules), указатели на коммиты и небольшие точки входа. Исходники остаются в отдельных репозиториях под `vendor/`. Usage Rules скачивается отдельно как инструмент. Запуск клиента не обновляет подмодули.

Если нужен только один источник, клонируйте Harnexus без `--recurse-submodules` и выполните `./skills.sh enable impeccable codex` вместо полной установки. Для OpenCode нужен подключённый профиль Harnexus. Отключение сохраняет файлы подмодуля на диске для повторного использования.

Клиенты видят [справочник](skills/harnexus-catalog/SKILL.md) и краткие описания подключённых точек входа. Для поиска спросите «Какие навыки есть для PostgreSQL?» или «Покажи доступные frontend-скиллы». Для работы укажите «Используй строго Interface Design» или «Используй UI UX Pro Max и Taste Skill». Самый надёжный явный вызов в Codex — `$interface-design`. В Codex у внешних навыков стоит `allow_implicit_invocation: false`. OpenCode получает правило `ask` для каждого внешнего ID при установке профиля. Подтверждение регулирует вызов инструмента skill. Оно не ограничивает прямое чтение файлов агентом.

### Каталог

[Метаданные](skills/catalog.toml) задают категории, лицензии, зависимости и пути. `info` читает имена и описания из заголовков оригиналов. Полный текст выбранного модуля выдаёт `read`. Имена модулей уникальны внутри источника. Например, `matt-pocock code-review` и `sentry code-review` выбираются независимо. UI UX Pro Max имеет одну точку входа и [ссылку из UX](skills/front/ux/ui-ux-pro-max).

| Категория | Источники |
| --- | --- |
| front/ui | Impeccable, Taste Skill, UI UX Pro Max, Anthropic Frontend Design |
| front/ux | Interface Design, UI UX Pro Max |
| front/engineering | Vercel Agent Skills |
| engineering/architecture | Matt Pocock Skills, Addy Osmani Agent Skills |
| engineering/workflow | Superpowers, Karpathy Guidelines |
| backend/elixir | Elixir Phoenix Skills, [Usage Rules](skills/backend/elixir/usage-rules/README.md) как библиотека Mix |
| database/postgresql | Supabase Agent Skills, Timescale PostgreSQL AI Guide |
| security | Trail of Bits Skills, OpenAI Codex Security |
| quality/code-review | Sentry Skills |
| quality/browser-testing | OpenAI Playwright Interactive, Chrome DevTools Skills |
| infrastructure | Cloudflare Skills, Docker Skills |
| [cicd](skills/cicd/) | Diagnose CI Gate, GitHub Actions Efficiency, OpenAI GH Fix CI, Harnexus Production Release |

В Docker Skills доступны только `docker-build-strategies` и `docker-compose-patterns`. Поле `include` в каталоге ограничивает список модулей, даже если в исходном репозитории появились новые. Инструкции Timescale для PostgreSQL можно читать без установки TimescaleDB. Chrome DevTools Skills закреплены на теге MCP 1.16.0. Для `inspect-in-devtools` нужен Chrome с окном, для `chrome-devtools-cli` — отдельная утилита. Установка навыков не запускает сборки, браузеры или сервисы.

### CI/CD

Посмотреть четыре навыка можно через `./skills.sh list cicd` или `./skills.sh list CI/CD`. Вызывайте их по отдельности.

| Навык | Когда выбирать |
| --- | --- |
| [diagnose-ci-gate](skills/cicd/diagnose-ci-gate/SKILL.md) | Установить причину падения проверки и отличить регрессию от нестабильного теста или сбоя окружения |
| [github-actions-efficiency](skills/cicd/github-actions-efficiency/SKILL.md) | Найти лишние запуски, потери кеша и возможности сократить время CI без потери покрытия |
| [gh-fix-ci](skills/cicd/gh-fix-ci/SKILL.md) | Разобрать логи упавших GitHub Actions в PR и согласовать исправление. Нужен авторизованный `gh` |
| [production-release](skills/cicd/production-release/SKILL.md) | Проверить прямой выпуск без staging. Сопоставить тесты до E2E, SHA, проверенный образ GHCR, миграции, health check и возможность отката |

Пример запроса — «Используй Production Release из Harnexus и проверь готовность выпуска по этому run без деплоя». Навык не запускает деплой автоматически.

Первые два навыка используют один подмодуль GitHub. GH Fix CI использует существующий подмодуль OpenAI вместе с Playwright Interactive. Включение и отключение индивидуальны. Обновление меняет ревизию всего общего источника. Production Release обновляется с Harnexus и не участвует в `update all`.

### Управление

По умолчанию выбран Codex. Последним аргументом можно передать `opencode`. После изменения ссылок откройте новую сессию клиента.

```bash
./skills.sh list
./skills.sh list front/ux opencode
./skills.sh list PostgreSQL
./skills.sh info matt-pocock
./skills.sh read matt-pocock improve-codebase-architecture
./skills.sh read interface-design
./skills.sh read timescale-pg-aiguide postgres-database-migration
./skills.sh read chrome-devtools debug-optimize-lcp
./skills.sh read docker-skills docker-compose-patterns
./skills.sh versions
./skills.sh fetch usage-rules
./skills.sh fetch all
./skills.sh enable impeccable codex
./skills.sh disable impeccable codex
./skills.sh sync codex
./skills.sh sync opencode
./skills.sh front codex
./skills.sh check codex
./skills.sh check impeccable codex
./skills.sh update impeccable
./skills.sh update all
./skills.sh uninstall opencode
```

- `fetch` загружает закреплённую версию без подключения. `front` синхронизирует только frontend. `sync` учитывает отключения в `$HARNEXUS_HOME/disabled-skills/<клиент>` и подключает также локальные `skills/<имя>/SKILL.md`. Занятые пользовательские пути сохраняются.
- `update` получает HEAD исходного репозитория и переключает чистый подмодуль на новую ревизию. Локальные изменения, включая неотслеживаемые и игнорируемые файлы, либо расхождение с индексом останавливают операцию. Обновляйте вне активных сессий. Проверьте `git diff --submodule=diff -- vendor/front/impeccable`, лицензию, инструкции и скрипты. Закрепите проверенную версию через `git add vendor/front/impeccable`, выполните `./skills.sh check codex` и закоммитьте указатель. До закрепления новой версии проверка сообщает о расхождении. При смене версии Harnexus сверяйте `versions` и локальные правки до переключения подмодулей.
- `uninstall` удаляет только ссылки Harnexus на навыки выбранного клиента. Исходники, настройки отключений, личные навыки и MCP остаются. Для проверки обнаружения после активации профиля используйте `python3 tests/clients.py --skills-only`. Для тестов каталога — `python3 -m unittest discover -s tests -p test_skills.py`.
- Плагины, глобальные методологии, хуки и скрипты внешних источников не устанавливаются и не запускаются менеджером. Проверка структуры и статический поиск рискованных действий не гарантируют безопасность кода. Перед запуском проверяйте конкретные команды, доступ к сети, секретам и файлам. Некоторые модули требуют дополнительных инструментов или сервиса. В частности, Playwright Interactive требует `js_repl`, а часть Codex Security использует инфраструктуру плагина. Установка обеспечивает доступ к инструкциям, без автоматической настройки этих зависимостей.

## Структура

| Каталог | Что менять |
|---|---|
| [mcp/](mcp/) | Один TOML на сервер для обоих клиентов |
| [installer/](installer/) | Установка зависимостей, конфигурации Codex и OpenCode, хуки |
| [skills/](skills/) | Каталог и точки входа навыков |
| [tests/](tests/) | Проверки установки |
| [lab/](lab/) | Отдельные эксперименты Codex, в обычной установке не участвуют |

Для добавления сервера создайте файл в `mcp/`, выполните `./install.sh` и `./install.sh check`, затем перезапустите клиенты. [Формат файлов и правила обновления](mcp/README.md). Настройки Context Mode и RTK применяются при установке клиента.

## Как работают инструменты

**OpenCode** получает [MCP-серверы](https://opencode.ai/docs/mcp-servers/) через дополнительный OPENCODE_CONFIG. Установщик заново создаёт этот файл при каждом запуске. Пользовательский opencode.json сохраняется. [Context Mode](https://github.com/mksglu/context-mode/blob/v2.2.17/docs/install/opencode.md) загружается как нативный плагин. Инструкция рекомендует агенту RTK для кратких сводок. Автоматической подмены команд RTK здесь нет.

**Codex** использует ~/.codex. Старый каталог ~/.local/share/harnexus/codex остаётся на диске и больше не активируется. Повторная установка предлагает добавить отсутствующие дополнительные MCP. Если имя уже занято, существующая запись остаётся на месте. UserPromptSubmit может сохранять запросы в общей для пользователя базе ~/.context-mode. Учитывайте это при работе с закрытыми проектами.

| Событие | Источник и маска | Режим |
|---|---|---|
| PreToolUse | User, Bash, rtk hook codex | Вкл. |
| PreToolUse | User, apply_patch и mcp__context_mode__ctx_.*, штатный hook.mjs | Вкл. |
| PreToolUse | Plugin, исходная маска с Bash | Выкл. |
| PostToolUse, SessionStart, UserPromptSubmit | Plugin | Все три вкл. |

**Граница разделения.** У Codex 0.177.4 маска выбирает инструмент. Она не различает конкретные строки команд Bash. Поэтому для Bash отключаются все предварительные проверки Context Mode, в том числе перенаправление большого cat и собственные правила запрета плагина для shell. Нативные разрешения Codex остаются. Для остальных инструментов, которые обрабатывал оригинальный PreToolUse 2.2.17, применяется тот же файл hook.mjs с более узкой маской из пользовательского hooks.json. Установка не правит сам плагин. Если нужны его обязательные ограничения именно для shell, не применяйте такое разделение.

**Правило экономии.** Точный патч запрашивайте через `rtk bypass git diff`. Для потенциально большого вывода сразу просите `ctx_execute` с полным потоком и intent, затем `ctx_search`. Вход через grep или RTK уже лишён части строк. Этот совет установлен в блоке Harnexus в ~/.codex/AGENTS.md. У Yaak сначала проверьте окружение. Для пользовательских данных не используйте внешние сервисы документации.

## Проверка и обновление

- `./install.sh check` проверяет навыки, хуки, порты Lens и Yaak и наличие инструментов или ресурсов MCP через Codex. `./install.sh check opencode` запускает временный сервер OpenCode и проверяет навыки, плагин и подключения MCP. Проверки обращаются к настроенным серверам без запроса к модели. Отсутствие входа Figma выводится как предупреждение.
- Для включённых локальных Chrome DevTools и Playwright проверка отдельно запускает команды из конфигурации и вызывает `list_pages` и `browser_tabs`. Это может потребовать загрузки пакетов через npx. Сбой вызова или недоступность включённого сервера из каталога приводит к ненулевому коду выхода. Профиль уже запущенного клиента может отличаться от окружения проверки. [Как обновить настройки браузеров](mcp/README.md#браузеры).
- Для уже проиндексированного Git-проекта CBM следит за изменениями, пока открыта его MCP-сессия. Открывайте CLI в корне проекта. Для новой папки сначала используйте index_repository без переопределения имени. Существующие именованные индексы сохраняйте. Сверяйте root_path и watch.watched в index_status. При false обновляйте исходный индекс явно. Lens доступен по [локальному адресу](http://127.0.0.1:9749/) при активном сервере с ресурсами интерфейса.
- `./install.sh auto-index` по отдельному выбору включает auto_index, auto_watch и watcher_enabled **для всех клиентов CBM учётной записи**. Учитывайте лимит auto_index_limit, обычно 50 000 файлов. Ранее выключенный watcher_enabled требует перезапуска daemon после закрытия сессий. Для возврата используйте `codebase-memory-mcp config set ИМЯ ПРЕЖНЕЕ_ЗНАЧЕНИЕ`. Сам установщик эти настройки не меняет.
- Проверки Codex без модели после активации — `timeout 30 python3 tests/smoke.py` и `python3 tests/watch.py`. Первая проверяет сохранение и изоляцию меток. Вторая открывает временный репозиторий и проверяет смену вызова через настоящий watcher, затем удаляет свой индекс.
- Перед изменениями Codex создаётся приватный снимок существующих config.toml, hooks.json, AGENTS.md и RTK.md в `~/.local/share/harnexus/backup.*` или соответствующем XDG_DATA_HOME. Сохраните путь из терминала. Снимок может содержать личные настройки. Не отправляйте его в Git.
- Для отката завершите клиент и сравните файлы со снимком до установки. Верните прежние настройки с учётом последующих правок. Выполните `./skills.sh uninstall codex` и уберите подключение codex.bash, если его добавляли. Каталог данных Harnexus сам по себе не содержит всех изменений. Общие базы CBM, Context Mode и Yaak остаются.

[Первоначальные замеры Codex](REPORT.md) и [лаборатория](lab/README.md) сохранены отдельно. Уменьшение вывода команды не гарантирует уменьшения расхода токенов за задачу. Сравнение стоимости двух клиентов не проводилось.
