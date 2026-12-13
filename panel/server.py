"""Local Harnexus UI. Only skill creation and sync can write to disk."""

import json
import os
import re
import subprocess as sp
import sys
import threading
import tomllib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

UI = Path(__file__).resolve().parent
SKILLS = UI.parent / "skills"
HOME = Path.home()
ROOT = Path(os.environ["HARNEXUS_HOME"])
CODEX = HOME / ".codex"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
LOCK = threading.Lock()
HOST = "127.0.0.1:19420"
ASSETS = {
    "/": "index.html",
    "/skills": "index.html",
    "/hooks": "index.html",
    "/app.js": "app.js",
    "/style.css": "style.css",
    "/logo.svg": "logo.svg",
}


def read(path, warnings):
    if not path.is_file():
        return {}
    try:
        raw = path.read_text()
        data = tomllib.loads(raw) if path.suffix == ".toml" else json.loads(raw)
        if isinstance(data, dict):
            return data
    except (ValueError, OSError):
        pass
    warnings.append("Не удалось прочитать " + path.name)
    return {}


def catalog():
    for path in sorted(SKILLS.rglob("SKILL.md")):
        if (
            path.is_symlink()
            or not path.resolve().is_relative_to(SKILLS)
            or path.stat().st_size > 512000
        ):
            continue
        raw = path.read_text(errors="replace").lstrip("\ufeff")
        header, _, body = raw.removeprefix("---\n").partition("\n---")
        match = re.search(r"^description:[ \t]*(.*)", header, re.MULTILINE)
        name = path.parent.name
        links = [
            client
            for client in ("codex", "opencode")
            if (
                (CODEX if client == "codex" else ROOT / client) / "skills" / name
            ).resolve()
            == path.parent
        ]
        yield {
            "name": name,
            "path": str(path.parent.relative_to(SKILLS)),
            "description": match[1].strip().strip('"') if match else "",
            "body": body.strip() or raw,
            "targets": links,
        }


def codex_query(kind, *args):
    return json.loads(
        sp.check_output(
            [sys.executable, UI / "codex.py", kind, *args],
            env={**os.environ, "CODEX_HOME": str(CODEX)},
            timeout=20,
            stderr=sp.DEVNULL,
        )
    )


def plugins(cfg, warnings):
    try:
        return json.loads(
            sp.check_output(
                ["codex", "plugin", "list", "--json"],
                env={**os.environ, "CODEX_HOME": str(CODEX)},
                stderr=sp.DEVNULL,
                timeout=18,
            )
        )["installed"]
    except (OSError, sp.SubprocessError, ValueError, KeyError):
        warnings.append(
            "Не удалось получить список плагинов Codex. Показаны записи config.toml."
        )
        return [
            {
                "pluginId": key,
                "name": key.split("@")[0],
                "enabled": v.get("enabled", True),
            }
            for key, v in cfg.get("plugins", {}).items()
        ]


def state(client="codex", hooks=False):
    warnings = []
    if hooks:
        rows = []
        if client == "codex":
            try:
                rows = codex_query("hooks")
            except (OSError, sp.SubprocessError, ValueError):
                warnings.append("Проверьте /hooks в Codex.")
        return {"hooks": rows, "warnings": warnings}
    items = []

    def add(entries, added):
        for name, cfg in entries.items():
            if isinstance(cfg, dict):
                items.append(
                    {
                        "id": name,
                        "name": name,
                        "kind": "MCP",
                        "managed": name in added,
                        "enabled": cfg.get("enabled", True),
                        "detail": "HTTP" if cfg.get("url") else "stdio",
                    }
                )

    if client == "codex":
        cfg = read(CODEX / "config.toml", warnings)
        receipt = ROOT / "codex-added.json"
        added = json.loads(receipt.read_text()) if receipt.is_file() else []
        add(cfg.get("mcp_servers", {}), added)
        for plug in plugins(cfg, warnings):
            key = plug["pluginId"]
            cm = key == "context-mode@context-mode"
            items.append(
                {
                    "id": key,
                    "kind": "Плагин",
                    "name": plug["name"],
                    "detail": " · ".join(
                        filter(None, [plug.get("marketplaceName"), plug.get("version")])
                    ),
                    "managed": cm and "context-mode" in added,
                    "enabled": plug.get("enabled", False),
                    "mcp": cm,
                }
            )
    else:
        user = read(CONFIG / "opencode/opencode.json", warnings)
        overlay = read(ROOT / "opencode/opencode.json", warnings)

        def entries(d):
            mcp = d.get("mcp", {})
            return mcp.get("servers", mcp)

        add({**entries(user), **entries(overlay)}, entries(overlay))
        for source in (user, overlay):
            for value in source.get("plugins", source.get("plugin", [])):
                if isinstance(value, list) and value:
                    value = value[0]
                if isinstance(value, str):
                    name = Path(urlsplit(value).path).name
                    items.append(
                        {
                            "id": name,
                            "kind": "Плагин",
                            "name": name,
                            "detail": "",
                            "managed": source is overlay,
                            "enabled": True,
                        }
                    )
    return {"items": items, "warnings": warnings}


def skill_list(client):
    warnings = []
    rows = list(catalog())
    for s in rows:
        s["linked"] = client in s.pop("targets")
    if client == "codex":
        try:
            for i, s in enumerate(codex_query("skills")):
                if Path(s["path"]).resolve().is_relative_to(SKILLS):
                    continue
                source = s.get("pluginId") or {
                    "system": "Системные",
                    "user": "Личные",
                    "repo": "Проект",
                }.get(s["scope"], "Codex")
                rows.append(
                    {
                        "name": s["name"],
                        "path": f"{source}/{s['name']}-{i}",
                        "description": s["description"],
                        "body": "",
                        "external": True,
                        "linked": s["enabled"],
                    }
                )
        except (OSError, sp.SubprocessError, ValueError):
            warnings.append("Codex не вернул свои навыки. Показан каталог Harnexus.")
    return {"skills": rows, "warnings": warnings}


def create(data):
    name, folder, desc, body = [
        data[k].strip() for k in ("name", "folder", "description", "body")
    ]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
        raise ValueError(
            "Для имени используйте латинские строчные буквы, цифры и дефисы."
        )
    if (
        not re.fullmatch(r"[\w-]{1,60}(?:/[\w-]{1,60}){0,4}", folder)
        or not desc
        or not body
    ):
        raise ValueError(
            "Заполните все поля. Для папок используйте буквы, цифры, дефис или подчёркивание."
        )
    if any(s["name"] == name for s in catalog()) or any(
        os.path.lexists((CODEX if c == "codex" else ROOT / c) / "skills" / name)
        for c in ("codex", "opencode")
    ):
        raise ValueError("Навык с таким именем уже есть.")
    dest = SKILLS / folder / name
    if SKILLS.is_symlink() or dest.resolve() != dest:
        raise ValueError("Ссылки в пути не допускаются.")
    dest.mkdir(parents=True, exist_ok=False)
    with (dest / "SKILL.md").open("x") as f:
        f.write(
            f"---\nname: {name}\ndescription: {json.dumps(desc, ensure_ascii=False)}\n---\n\n{body}\n"
        )


class Handler(BaseHTTPRequestHandler):
    def send(self, code, payload, mime="application/json"):
        if isinstance(payload, dict):
            payload = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        path = urlsplit(self.path).path
        if self.headers.get("Host") != HOST:
            return self.send(403, {})
        if path in ASSETS:
            file = UI / ASSETS[path]
            return self.send(
                200,
                file.read_bytes(),
                {
                    ".html": "text/html",
                    ".css": "text/css",
                    ".js": "text/javascript",
                    ".svg": "image/svg+xml",
                }[file.suffix],
            )
        client = parse_qs(urlsplit(self.path).query).get("client", ["codex"])[0]
        if client not in ("codex", "opencode"):
            return self.send(400, {})
        if path == "/api/skills":
            return self.send(200, skill_list(client))
        if path in ("/api/state", "/api/hooks"):
            return self.send(200, state(client, path.endswith("hooks")))
        self.send(404, {})

    def do_POST(self):
        if (
            self.headers.get("Host") != HOST
            or self.headers.get("Origin") != "http://" + HOST
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.send(403, {})
        if self.path not in ("/api/create", "/api/sync", "/api/check"):
            return self.send(404, {})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                return self.send(413, {"error": "Допустимо до 64 КБ."})
            data = json.loads(self.rfile.read(size))
            client = data.get("client", "codex")
            if client not in ("codex", "opencode"):
                return self.send(400, {})
            if self.path == "/api/check":
                name = data["name"]
                cfg = read(CODEX / "config.toml", [])
                if client != "codex" or (
                    name not in cfg.get("mcp_servers", {}) and name != "context-mode"
                ):
                    return self.send(400, {})
                try:
                    return self.send(200, codex_query("check", name))
                except (OSError, sp.SubprocessError, ValueError):
                    return self.send(200, {"status": "unknown", "count": 0})
            with LOCK:
                if self.path == "/api/create":
                    create(data)
                else:
                    if not (ROOT / "skillshare" / (client + ".yaml")).is_file():
                        return self.send(
                            409,
                            {
                                "error": f"Сначала установите выбранный клиент через ./install.sh {client}"
                            },
                        )
                    sp.run(
                        [UI.parent / "skills.sh", "sync", client],
                        check=True,
                        timeout=60,
                        stdout=sp.DEVNULL,
                    )
            self.send(200, {"ok": True})
        except (KeyError, AttributeError, TypeError, json.JSONDecodeError):
            self.send(400, {"error": "Проверьте поля формы."})
        except ValueError as e:
            self.send(400, {"error": str(e)})
        except (OSError, sp.SubprocessError):
            self.send(
                409,
                {
                    "error": "Операция не выполнена. Проверьте каталог и вывод терминала."
                },
            )


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 19420), Handler) as server:
        print("Harnexus · http://" + HOST, flush=True)
        server.serve_forever()
