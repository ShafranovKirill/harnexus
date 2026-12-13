"""Read one declarative MCP definition per file. Never run files from mcp/."""

import json
import os
import re
import shutil
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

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
        if "url" in item:
            url = item["url"]
            parsed = urlsplit(url) if isinstance(url, str) else None
            if (
                not parsed
                or parsed.scheme not in ("http", "https")
                or not parsed.hostname
                or parsed.username is not None
                or item.keys() - {"url", "startup_timeout_sec"}
            ):
                raise ValueError(
                    f"{file.name}: укажите только HTTP(S) url без учётных данных и при необходимости startup_timeout_sec"
                )
        else:
            command = item.get("command")
            args = item.get("args", [])
            if (
                not isinstance(command, str)
                or not command.strip()
                or not isinstance(args, list)
                or not all(isinstance(a, str) for a in args)
                or item.keys() - {"command", "args", "startup_timeout_sec"}
            ):
                raise ValueError(
                    f"{file.name}: ожидаются command и необязательные args, startup_timeout_sec"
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
        else:
            result[name] = {
                "type": "local",
                "command": [item["command"], *item.get("args", [])],
            }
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


def main(action):
    servers = load_servers()
    for name, item in servers.items():
        if "command" in item and not shutil.which(item["command"]):
            raise ValueError(
                f"mcp/{name}.toml: команда {item['command']} не установлена"
            )
    if action == "validate":
        print("MCP ·", ", ".join(servers))
        return
    codex = Path.home() / ".codex/config.toml"
    if action == "codex":
        add_codex(codex, servers)
        return
    if action != "check":
        raise ValueError("Ожидается validate, codex или check")
    if os.environ["HARNEXUS_CLIENT"] == "codex":
        actual = tomllib.loads(codex.read_text()).get("mcp_servers", {})
        for name, item in servers.items():
            if name not in actual:
                raise ValueError(f"Codex · отсутствует {name}")
            if any(actual[name].get(k) != v for k, v in item.items()):
                print(f"Codex · {name} использует локальные настройки")
    else:
        actual = (
            json.loads(Path(os.environ["OPENCODE_CONFIG"]).read_text())
            .get("mcp", {})
            .get("servers")
        )
        if actual != opencode_servers(servers):
            raise ValueError("OpenCode · обновите серверы через ./install.sh opencode")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (OSError, ValueError) as error:
        sys.exit(str(error))
