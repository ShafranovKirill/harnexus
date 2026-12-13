"""Read-only local catalogue. No client processes, profile access or writes."""

import html
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

UI = Path(__file__).resolve().parent
SKILLS = UI.parent / "skills"
HOST = "127.0.0.1:19420"
CATEGORIES = {
    "development": "Анализ кода",
    "diagnostics": "Диагностика",
    "testing": "Проверка изменений",
}
ASSETS = {
    "/logo.svg": "image/svg+xml",
    "/style.css": "text/css",
    "/app.js": "text/javascript",
}


def field(text, key):
    """The repository uses simple, single-line skill metadata."""
    match = re.search(rf"^[ \t]*{key}:[ \t]*(.+)$", text, re.MULTILINE)
    return match[1].strip().strip("\"'") if match else ""


def catalog(root):
    groups = {}
    for file in sorted(root.rglob("SKILL.md")):
        if file.resolve() != file or file.stat().st_size > 512000:
            continue
        header = (
            file.read_text(errors="replace")
            .lstrip("\ufeff")
            .removeprefix("---\n")
            .partition("\n---")[0]
        )
        name = field(header, "name") or file.parent.name
        meta = file.parent / "agents/openai.yaml"
        info = meta.read_text() if meta.is_file() and meta.resolve() == meta else ""
        category = (
            file.relative_to(root).parts[0] if file.parent.parent != root else "Другие"
        )
        groups.setdefault(category, []).append(
            {
                "title": field(info, "display_name") or name,
                "description": field(header, "description"),
                "command": "$" + name,
                "example": field(info, "default_prompt"),
            }
        )
    return groups


def page(root):
    groups = catalog(root)
    sections = []
    for category in sorted(
        groups,
        key=lambda k: list(CATEGORIES).index(k) if k in CATEGORIES else len(CATEGORIES),
    ):
        name = html.escape(CATEGORIES.get(category, category))
        rows = []
        for item in groups[category]:
            title, desc, cmd, example = (
                html.escape(item[k])
                for k in ("title", "description", "command", "example")
            )
            sample = f'<p class="example">{example}</p>' if example else ""
            rows.append(f"""<article>
              <div><h2>{title}</h2><button title="Скопировать команду" aria-label="Скопировать {cmd}"><code>{cmd}</code><span aria-hidden="true"></span></button></div>
              <p>{desc}</p>{sample}
            </article>""")
        sections.append(
            f"<details><summary>{name}<small>{len(rows)}</small></summary>{''.join(rows)}</details>"
        )
    return (
        (UI / "index.html")
        .read_text()
        .replace("<!-- skills -->", "".join(sections))
        .encode()
    )


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path in ("/", "/skills", "/skills/"):
            content, mime = page(SKILLS), "text/html"
        elif path in ASSETS:
            content, mime = (UI / path[1:]).read_bytes(), ASSETS[path]
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 19420), Handler) as server:
        print("Harnexus · http://" + HOST + "/skills", flush=True)
        server.serve_forever()
