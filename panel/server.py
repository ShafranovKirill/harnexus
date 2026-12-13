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
from urllib.parse import urlsplit

UI = Path(__file__).resolve().parent
SKILLS = UI.parent / "skills"
HOME = Path.home()
ROOT = Path(os.environ["HARNEXUS_HOME"])
CODEX = ROOT / "codex"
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


def codex_hooks(warnings):
    try:
        return json.loads(
            sp.check_output(
                [sys.executable, UI / "hooks.py"], timeout=12, stderr=sp.DEVNULL
            )
        )
    except (OSError, sp.SubprocessError, ValueError):
        pass
    warnings.append("Codex не вернул данные о хуках. Проверьте /hooks в CLI.")
    return []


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
            if (ROOT / client / "skills" / name).resolve() == path.parent
        ]
        yield {
            "name": name,
            "path": str(path.parent.relative_to(SKILLS)),
            "description": match[1].strip().strip('"') if match else "",
            "body": body.strip() or raw,
            "targets": links,
        }


def state(hooks=False):
    warnings = []
    if hooks:
        return {
            "hooks": codex_hooks(warnings) if (CODEX / "config.toml").exists() else [],
            "warnings": warnings,
        }
    codex = read(CODEX / "config.toml", warnings)
    personal = read(HOME / ".codex/config.toml", warnings)
    user = read(CONFIG / "opencode/opencode.json", warnings)
    overlay = read(ROOT / "opencode/opencode.json", warnings)
    servers = {}

    def add(client, entries):
        for name, cfg in entries.items():
            if isinstance(cfg, dict):
                # Never expose credentials, command arguments, headers, paths or query strings.
                servers.setdefault(name, {})[client] = (
                    "off"
                    if cfg.get("enabled") is False
                    else "http"
                    if cfg.get("url")
                    else "stdio"
                )

    add("codex", codex.get("mcp_servers", {}))
    add("personal", personal.get("mcp_servers", {}))
    plugin = (
        CODEX / "plugins/cache/context-mode/context-mode/2.2.17/.codex-plugin/mcp.json"
    )
    if codex.get("plugins", {}).get("context-mode@context-mode", {}).get("enabled"):
        add("codex", read(plugin, warnings).get("mcpServers", {}))
    for config in [user, overlay]:
        mcp = config.get("mcp", {})
        add("opencode", mcp.get("servers", mcp))
    if any("context-mode" in str(p) for p in overlay.get("plugins", [])):
        servers.setdefault("context-mode", {})["opencode"] = "plugin"
    return {"servers": servers, "warnings": warnings}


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
        os.path.lexists(ROOT / c / "skills" / name) for c in ("codex", "opencode")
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
        if path == "/api/skills":
            return self.send(200, {"skills": list(catalog()), "warnings": []})
        if path in ("/api/state", "/api/hooks"):
            return self.send(200, state(path.endswith("hooks")))
        self.send(404, {})

    def do_POST(self):
        if (
            self.headers.get("Host") != HOST
            or self.headers.get("Origin") != "http://" + HOST
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.send(403, {})
        if self.path not in ("/api/create", "/api/sync"):
            return self.send(404, {})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                return self.send(413, {"error": "Допустимо до 64 КБ."})
            data = json.loads(self.rfile.read(size))
            with LOCK:
                if self.path == "/api/create":
                    create(data)
                else:
                    sp.run(
                        [ROOT / "bin/skillshare", "sync", "-g"],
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
