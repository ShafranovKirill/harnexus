"""Read one declarative MCP definition per file. Never run files from mcp/."""

import json
import os
import re
import shutil
import stat
import sys
import tempfile
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

BASE = {"codebase-memory-mcp", "context7", "yaak"}
HEAVY_CODEX_SERVERS = ("chrome-devtools", "playwright", "shadcn", "pencil")
CATALOG = Path(__file__).resolve().parents[1] / "mcp"


def load_servers(folder=CATALOG):
    servers = {}
    for file in sorted(folder.glob("*.toml")):
        name = file.stem
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name) or name == "context-mode":
            raise ValueError(f"{file.name}: недопустимое или зарезервированное имя")
        try:
            item = tomllib.loads(file.read_text())
        except tomllib.TOMLDecodeError as exc:
            raise ValueError(f"{file.name}: неверный TOML") from exc
        timeout = item.get("startup_timeout_sec", 10)
        if type(timeout) is not int or timeout <= 0:
            raise ValueError(
                f"{file.name}: startup_timeout_sec должен быть положительным целым"
            )
        if type(item.get("enabled", True)) is not bool:
            raise ValueError(f"{file.name}: enabled должен быть логическим")
        common = {"startup_timeout_sec", "enabled"}
        variables = (
            [item["bearer_token_env_var"]]
            if "bearer_token_env_var" in item
            else item.get("env_vars", [])
        )
        if not isinstance(variables, list) or not all(
            isinstance(v, str) and re.fullmatch(r"[A-Z_][A-Z_0-9]*", v)
            for v in variables
        ):
            raise ValueError(f"{file.name}: ожидаются имена переменных окружения")
        if "url" in item:
            url = item["url"]
            parsed = urlsplit(url) if isinstance(url, str) else None
            if (
                not parsed
                or parsed.scheme not in ("http", "https")
                or not parsed.hostname
                or parsed.username is not None
                or item.keys() - common - {"url", "bearer_token_env_var"}
            ):
                raise ValueError(
                    f"{file.name}: укажите HTTP(S) url без учётных данных, допустимы bearer_token_env_var, enabled, startup_timeout_sec"
                )
        else:
            command = item.get("command")
            args = item.get("args", [])
            if (
                not isinstance(command, str)
                or not command.strip()
                or not isinstance(args, list)
                or not all(isinstance(a, str) for a in args)
                or item.keys() - common - {"command", "args", "env_vars"}
            ):
                raise ValueError(
                    f"{file.name}: ожидаются command и необязательные args, env_vars, enabled, startup_timeout_sec"
                )
        servers[name] = item
    if not servers:
        raise ValueError("Каталог mcp/ пуст")
    return servers


def opencode_servers(servers):
    result = {}
    for name, item in servers.items():
        if "url" in item:
            result[name] = {"type": "remote", "url": item["url"]}
            if token := item.get("bearer_token_env_var"):
                result[name]["headers"] = {"Authorization": f"Bearer {{env:{token}}}"}
        else:
            # OpenCode inherits the environment. Never serialize secret values.
            result[name] = {
                "type": "local",
                "command": [item["command"], *item.get("args", [])],
            }
            if "startup_timeout_sec" in item:
                result[name]["timeout"] = {
                    "startup": item["startup_timeout_sec"] * 1000
                }
        if "enabled" in item:
            result[name]["disabled"] = not item["enabled"]
    return result


def add_codex(path, servers):
    # Codex owns this TOML too. Append missing sections without serializing user settings.
    text = path.read_text()
    existing = tomllib.loads(text).get("mcp_servers", {})
    additions = []
    for name, item in servers.items():
        if name in existing:
            if any(existing[name].get(k) != v for k, v in item.items()):
                print(
                    f"Codex · {name} уже настроен иначе, сохранены ваши значения",
                    file=sys.stderr,
                )
            continue
        additions.append(f"\n[mcp_servers.{name}]\n")
        for key, value in item.items():
            additions.append(f"{key} = {json.dumps(value, ensure_ascii=False)}\n")
    if additions:
        updated = text + "".join(additions)
        tomllib.loads(updated)
        tmp = path.with_suffix(".toml.tmp")
        with tmp.open("x") as out:
            out.write(updated)
        tmp.replace(path)


def existing_servers(client):
    if client == "codex":
        path = Path.home() / ".codex/config.toml"
        return tomllib.loads(path.read_text()).get("mcp_servers", {}) if path.exists() else {}
    path = Path(os.environ["OPENCODE_CONFIG"])
    return json.loads(path.read_text()).get("mcp", {}).get("servers", {}) if path.exists() else {}


def enabled_heavy_codex_servers(servers):
    return [
        name for name in HEAVY_CODEX_SERVERS
        if isinstance(item := servers.get(name), dict)
        and isinstance(item.get("command"), str)
        and "url" not in item
        and item.get("enabled") is not False
    ]


def disable_heavy_codex(path):
    path = path.resolve(strict=True)
    original = path.read_bytes()
    text = original.decode()
    expected = tomllib.loads(text)
    servers = expected.get("mcp_servers", {})
    if not isinstance(servers, dict):
        raise ValueError("Ожидается таблица mcp_servers")
    names = enabled_heavy_codex_servers(servers)
    if not names:
        return names
    updated = text
    for name in names:
        header = rf"(?m)^[ \t]*\[mcp_servers\.{re.escape(name)}\][ \t]*(?:#[^\r\n]*)?(\r?\n)"
        matches = list(re.finditer(header, updated))
        if len(matches) != 1:
            raise ValueError(f"{name}: ожидается отдельная секция [mcp_servers.{name}]")
        match = matches[0]
        start = match.end()
        next_table = re.search(r"(?m)^[ \t]*\[", updated[start:])
        end = start + next_table.start() if next_table else len(updated)
        section = updated[start:end]
        if "enabled" in servers[name]:
            section, count = re.subn(
                r"""(?m)^([ \t]*(?:enabled|"enabled"|'enabled')[ \t]*=[ \t]*)true(?=[ \t]*(?:#|\r?$))""",
                r"\g<1>false",
                section,
            )
            if count != 1:
                raise ValueError(f"{name}: ожидается отдельная строка enabled = true")
        else:
            section = "enabled = false" + match[1] + section
        updated = updated[:start] + section + updated[end:]
        servers[name]["enabled"] = False

    if tomllib.loads(updated) != expected:
        raise ValueError("Отключение MCP изменило бы другие настройки Codex")

    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        temporary = Path(folder) / path.name
        temporary.write_bytes(updated.encode())
        if path.read_bytes() != original:
            raise ValueError("Конфигурация Codex изменилась во время редактирования")
        temporary.chmod(stat.S_IMODE(path.stat().st_mode))
        temporary.replace(path)
    return names


def choose_optional(servers, existing, client=None):
    chosen = []
    print("Базовые инструменты · Codebase Memory, RTK, Context Mode, Yaak, Context7",
          file=sys.stderr)
    if client == "codex" and (heavy := enabled_heavy_codex_servers(existing)):
        print(f"Codex · включены локальные MCP: {', '.join(heavy)}. "
              "Чтобы отключить их: python3 -m installer.servers disable-heavy codex",
              file=sys.stderr)
    for name, item in servers.items():
        if name in BASE or name in existing or not sys.stdin.isatty():
            continue
        needs = [item.get("command"), item.get("bearer_token_env_var"), *item.get("env_vars", [])]
        hint = ", ".join(filter(None, needs))
        label = f"{name} ({hint})" if hint else name
        if client == "codex" and "command" in item:
            print(f"Codex может запускать отдельный процесс {name} для каждой сессии, "
                  "включая субагентов. Это увеличивает расход памяти.",
                  file=sys.stderr)
        while True:
            print(f"Подключить MCP {label}? [д/Н] ", end="", file=sys.stderr, flush=True)
            answer = sys.stdin.readline().strip().casefold()
            if answer in {"д", "да", "y", "yes"}:
                chosen.append(name)
                break
            if answer in {"", "н", "нет", "n", "no"}:
                break
            print("Введите да или нет.", file=sys.stderr)
    return chosen


def installation_servers(selection=None):
    catalog = load_servers()
    if selection is None:
        selection = os.environ.get("HARNEXUS_MCP_SELECTION", "").split()
    unknown = (BASE | set(selection)) - catalog.keys()
    if unknown:
        raise ValueError(f"Нет определений MCP: {sorted(unknown)}")
    return {
        name: dict(item, enabled=True) if item.get("enabled") is False else item
        for name, item in catalog.items() if name in BASE or name in selection
    }


def validate_commands(servers):
    for name, item in servers.items():
        if (
            item.get("enabled", True)
            and "command" in item
            and not shutil.which(item["command"])
        ):
            raise ValueError(
                f"mcp/{name}.toml: команда {item['command']} не установлена"
            )


def main(action=None, *args):
    if action == "disable-heavy":
        if args != ("codex",):
            raise ValueError("Использование: python3 -m installer.servers disable-heavy codex")
        disabled = disable_heavy_codex(Path.home() / ".codex/config.toml")
        if disabled:
            print(f"Codex · отключены {', '.join(disabled)}. Перезапустите Codex.")
        else:
            print("Codex · подходящих включённых MCP нет")
        return
    if action == "select":
        client = os.environ["HARNEXUS_CLIENT"]
        existing = existing_servers(client)
        chosen = choose_optional(load_servers(), existing, client)
        servers = installation_servers(chosen)
        validate_commands({k: v for k, v in servers.items() if k not in existing})
        print(" ".join(chosen))
        return
    if action == "validate":
        servers = installation_servers()
        validate_commands(servers)
        print("MCP ·", ", ".join(servers))
        return
    if action == "codex":
        add_codex(Path.home() / ".codex/config.toml", installation_servers())
        return
    if action != "check":
        raise ValueError("Ожидается select, validate, codex, check или disable-heavy codex")
    client = os.environ["HARNEXUS_CLIENT"]
    actual = existing_servers(client)
    missing = BASE - actual.keys()
    if missing:
        raise ValueError(f"{client} · отсутствуют базовые MCP {sorted(missing)}")
    servers = load_servers()
    if client == "codex":
        for name, item in servers.items():
            if name not in actual:
                continue
            changed = [
                key for key, value in item.items() if key != "enabled" and actual[name].get(key) != value
            ]
            if changed:
                print(
                    f"Codex · {name} · отличаются поля {', '.join(changed)} от mcp/{name}.toml"
                )
            if name in {"chrome-devtools", "playwright"} and actual[name].get(
                "enabled", True
            ):
                args = actual[name].get("args", [])
                for flag in ("--isolated", "--headless"):
                    if flag not in args and flag in item.get("args", []):
                        print(f"Codex · {name} · в локальных args отсутствует {flag}")
    else:
        for name, item in opencode_servers(servers).items():
            if name in actual and any(
                k != "disabled" and actual[name].get(k) != v for k, v in item.items()
            ):
                print(f"OpenCode · {name} · настройки отличаются от каталога")


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (OSError, ValueError) as error:
        sys.exit(str(error))
