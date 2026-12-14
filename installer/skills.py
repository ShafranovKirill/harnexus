"""Manage pinned upstreams and explicit, client-local skill entry points."""

import argparse
import configparser
import os
from pathlib import Path
import re
import subprocess as sp
import tomllib

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def catalog():
    with (SKILLS / "catalog.toml").open("rb") as stream:
        return tomllib.load(stream)


def git(*args, cwd=None):
    return sp.check_output(["git", "-c", "core.hooksPath=/dev/null", *args],
                           cwd=cwd or ROOT, text=True).strip()


def entry(key, item):
    return SKILLS / item["categories"][0] / key


def revision(repo):
    if repo.is_symlink() or repo.resolve() != repo:
        raise ValueError(f"Недопустимый путь {repo}")
    if (repo / ".git").exists():
        return git("rev-parse", "HEAD", cwd=repo)
    return ""


def pins():
    result = {}
    for line in git("ls-files", "-s", "vendor").splitlines():
        mode, sha, stage, path = line.split(maxsplit=3)
        if mode == "160000" and stage == "0":
            result[path] = sha
    return result


def metadata(doc):
    # Only the two display fields of upstream front matter, never executable YAML.
    with doc.open() as stream:
        if stream.readline().strip() != "---":
            raise ValueError(f"Нет заголовка {doc}")
        header = []
        for line in stream:
            if line.strip() == "---":
                break
            header.append(line)
    fields = dict(re.findall(r"^(name|description):[ \t]*(.*)", "".join(header), re.M))
    name = fields.get("name", "").strip(" '\"")
    if not name:
        raise ValueError(f"Нет имени {doc}")
    desc = fields.get("description", "").strip(" '\"")
    if not desc or desc.startswith((">", "|")):
        desc = next((s.strip() for s in header if s.startswith(" ") and s.strip()), "")
    return name, desc


def modules(item):
    repo = ROOT / item["repo"]
    if not item["modules"]:
        return {}
    result = {}
    include = item.get("include")
    for doc in sorted(repo.glob(item["modules"] + "/SKILL.md")):
        if include is not None and doc.parent.name not in include:
            continue
        if doc.resolve() != doc or not doc.is_file():
            raise ValueError(f"Недопустимый путь {doc}")
        name, desc = metadata(doc)
        if name in result:
            raise ValueError(f"Повтор имени {name} в {repo}")
        result[name] = (doc, desc)
    if include is not None and set(include) != result.keys():
        raise ValueError(f"Проверьте выбранные модули в {repo}: {include}")
    if not result:
        raise ValueError(f"Нет SKILL.md в {repo}")
    return result


def validate(key, item, pin):
    repo = ROOT / item["repo"]
    head = revision(repo)
    if not head:
        raise ValueError(f"{key}: выполните ./skills.sh fetch {key}")
    if repo != ROOT and head != pin:
        raise ValueError(f"{key}: ревизия отличается от индекса, проверьте git diff {repo}")
    docs = modules(item)
    folder = entry(key, item)
    if not docs:
        if not (repo / "README.md").is_file():
            raise ValueError(f"Нет документации {repo}")
        return
    if metadata(folder / "SKILL.md")[0] != key or "allow_implicit_invocation: false" not in (
        folder / "agents/openai.yaml"
    ).read_text():
        raise ValueError(f"Проверьте имя и политику {key}")
    for category in item["categories"]:
        if (SKILLS / category / key).resolve() != folder:
            raise ValueError(f"Неверная категория {category}/{key}")
    if repo == ROOT:
        if set(docs) != {key} or docs[key][0] != folder / "SKILL.md":
            raise ValueError(f"Неверный путь встроенного навыка {key}")
    elif "*" in item["modules"]:
        if (folder / "catalog").resolve() != ROOT / "skills.sh":
            raise ValueError(f"Неверная ссылка на каталог {key}")
    elif (folder / "source.md").resolve() != next(iter(docs.values()))[0]:
        raise ValueError(f"Неверная ссылка на оригинал {key}")
    return docs


def download(items, locked, update=False):
    # Several skills can share one gitlink. Never update Harnexus itself here.
    sources = {item["repo"]: key for key, item in items.items() if item["repo"] != "."}
    missing = []
    for path, key in sources.items():
        repo = ROOT / path
        head = revision(repo)
        if path not in locked:
            raise ValueError(f"Нет закреплённой версии {path}")
        if not head:
            missing.append(path)
        # Sync only reads existing checkouts. Ignored caches matter before checkout.
        elif head != locked[path] or git(
            "status", "--porcelain", *(["--ignored"] if update else []), cwd=repo
        ):
            raise ValueError(f"{key}: локальные изменения или другая ревизия, сохранены")
    if missing:
        git("submodule", "update", "--init", "--checkout", "--depth", "1",
            "--jobs", "4", "--", *missing)
    if update:
        for path, key in sources.items():
            repo = ROOT / path
            git("fetch", "--no-recurse-submodules", "--depth=1", "origin", "HEAD", cwd=repo)
            new = git("rev-parse", "FETCH_HEAD", cwd=repo)
            if new != locked[path]:
                git("checkout", "--detach", "--no-recurse-submodules", new, cwd=repo)
                print(key, new, "· проверьте diff и закрепите через git add", path)
            else:
                print(key, "· актуально")


def folders(source):
    result = {}
    for doc in sorted(source.rglob("SKILL.md")):
        folder = doc.parent
        if folder == source or doc.resolve() != doc or not doc.is_file():
            raise ValueError(f"Проверьте путь к навыку {doc}")
        if folder.name in result:
            raise ValueError(f"Повтор имени навыка {folder.name}")
        result[folder.name] = folder
    return result


def owned(link, folder):
    return link.is_symlink() and link.readlink() == folder


def link_all(selected, target, remove=False):
    for name, folder in selected.items():
        link = target / name
        if os.path.lexists(link) and not owned(link, folder) and not remove:
            raise ValueError(f"Уже существует {link}. Файлы сохранены.")
    for name, folder in selected.items():
        link = target / name
        if remove:
            if owned(link, folder):
                link.unlink()
        elif not link.is_symlink():
            target.mkdir(parents=True, exist_ok=True)
            link.symlink_to(folder, target_is_directory=True)
    return len(selected)


def connect(source, target):
    return link_all(folders(source), target)


def main():
    parser = argparse.ArgumentParser(usage="./skills.sh COMMAND [ID|CATEGORY|all] [MODULE] [codex|opencode]")
    parser.add_argument("command", choices="list info read versions fetch update enable disable sync front check uninstall".split())
    parser.add_argument("args", nargs="*")
    parsed = parser.parse_args()
    cmd, args = parsed.command, parsed.args
    items = catalog()
    client = os.environ["HARNEXUS_CLIENT"]
    home = Path(os.environ["HARNEXUS_HOME"])
    target = (Path(os.environ["CODEX_HOME"]) if client == "codex" else home / client) / "skills"
    disabled = home / "disabled-skills" / client
    locked = pins()
    key = args[0] if args else ""
    if cmd in ("info", "read", "fetch", "update", "enable", "disable"):
        if key not in items and not (key == "all" and cmd in ("fetch", "update")):
            parser.error("Укажите ID источника")
        if len(args) > (2 if cmd == "read" else 1):
            parser.error("Лишний аргумент")
    elif cmd == "check" and args:
        if len(args) != 1 or key not in items or not items[key]["modules"]:
            parser.error("Укажите ID навыка")
    elif len(args) > int(cmd == "list"):
        parser.error("Лишний аргумент")
    if cmd in ("list", "versions"):
        query = {"frontend": "front", "ci/cd": "cicd", "all": ""}.get(key.casefold(), key.casefold())
        for name, item in items.items():
            description = "правила зависимостей Mix"
            if item["modules"]:
                _, summary = metadata(entry(name, item) / "SKILL.md")
                description = summary.split(" — ")[-1].split(". Только")[0]
            fields = [name, item["title"], description, *item["categories"]]
            if query and not any(query in field.casefold() for field in fields):
                continue
            head = revision(ROOT / item["repo"])
            state = "подключён" if owned(target / name, entry(name, item)) else "отключён"
            if not item["modules"]:
                state = "инструмент"
            if item["modules"] and (disabled / name).exists():
                state = "отключён"
            if item["repo"] != "." and (not head or head != locked.get(item["repo"])):
                state = "нет источника" if not head else "другая ревизия"
            if cmd == "versions":
                if item["repo"] == ".":
                    print(name, head, "Harnexus")
                else:
                    print(name, head or "—", "gitlink", locked.get(item["repo"], "—"))
            else:
                print(name, ",".join(item["categories"]), state, "·", item["title"],
                      "—", description)
        return
    if cmd in ("fetch", "update"):
        if key != "all" and items[key]["repo"] == ".":
            print(key, "· встроен в Harnexus, обновляется вместе с проектом")
            return
        download(items if key == "all" else {key: items[key]}, locked, cmd == "update")
        return
    if cmd in ("info", "read"):
        item = items[key]
        repo = ROOT / item["repo"]
        head = revision(repo)
        if cmd == "info":
            config = configparser.ConfigParser()
            config.read(ROOT / ".gitmodules")
            print(item["title"], "·", *item["categories"])
            source = "Harnexus" if repo == ROOT else config[f'submodule "{item["repo"]}"']["url"]
            print(source, head or "не загружен")
            print(item["license"], "· зависимости", item["dependencies"])
            print("·", "подключён" if owned(target / key, entry(key, item)) else "не подключён")
            if not head or not item["modules"]:
                print(repo / (item["modules"] + "/SKILL.md" if item["modules"] else "README.md"))
                return
            for name, (doc, desc) in modules(item).items():
                print(name, "·", desc[:140], "·", doc.relative_to(ROOT))
            return
        docs = validate(key, item, locked.get(item["repo"])) or {}
        module = args[1] if len(args) == 2 else ""
        if not module and len(docs) == 1:
            module = next(iter(docs))
        if module not in docs:
            parser.error("Выберите модуль из ./skills.sh info " + key)
        doc = docs[module][0]
        print(doc)
        print(doc.read_text(), end="")
        return
    all_folders = folders(SKILLS)
    available = all_folders
    if cmd == "uninstall":
        link_all(available, target, remove=True)
        return
    if key and not items[key]["modules"]:
        parser.error("Это отдельный инструмент")
    if key and key not in available:
        parser.error("Нет точки входа для этого источника")
    if cmd in ("disable", "enable"):
        if cmd == "disable":
            link_all({key: available[key]}, target, remove=True)
            disabled.mkdir(parents=True, exist_ok=True)
            (disabled / key).touch()
            return
        available = {key: available[key], "harnexus-catalog": available["harnexus-catalog"]}
    elif cmd == "check" and key:
        available = {key: available[key], "harnexus-catalog": available["harnexus-catalog"]}
    elif cmd == "front":
        available = folders(SKILLS / "front")
        available["harnexus-catalog"] = SKILLS / "harnexus-catalog"
    if cmd != "enable":
        available = {k: v for k, v in available.items() if not (disabled / k).exists()}
    selected = {k: v for k, v in items.items() if k in available}
    if cmd == "check":
        for name, item in items.items():
            if key and name != key:
                continue
            repo = ROOT / item["repo"]
            if item["modules"] and name not in all_folders:
                raise ValueError(f"Нет точки входа {name}")
            if revision(repo):
                selected[name] = item
                if repo != ROOT and git("status", "--porcelain", cwd=repo):
                    raise ValueError(f"Локальные изменения {repo}")
    else:
        download(selected, locked)
    for name, item in selected.items():
        validate(name, item, locked.get(item["repo"]))
    if cmd == "check":
        if (SKILLS / "harnexus-catalog/catalog").resolve() != ROOT / "skills.sh":
            raise ValueError("Неверная ссылка на skills.sh")
        for name, folder in all_folders.items():
            if (disabled / name).exists() and owned(target / name, folder):
                raise ValueError(f"Отключённый навык остался подключён {name}")
        for name, folder in available.items():
            if not owned(target / name, folder):
                raise ValueError(f"Нет ссылки {target / name}")
        print(client, "· проверено", len(available))
        return
    print(client, "· подключено навыков Harnexus", link_all(available, target))
    if cmd == "enable":
        (disabled / key).unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sp.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
