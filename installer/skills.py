"""Opt-in links to local skills. Never replace existing client files."""

import os
from pathlib import Path


def connect(source, target):
    links = {}
    for doc in sorted(source.rglob("SKILL.md")):
        folder = doc.parent
        if folder == source or doc.resolve() != doc or not doc.is_file():
            raise ValueError(f"Проверьте путь к навыку {doc}")
        link = target / folder.name
        if link in links:
            raise ValueError(f"Повтор имени навыка {folder.name}")
        if os.path.lexists(link) and not (
            link.is_symlink() and link.resolve() == folder
        ):
            raise ValueError(f"Уже существует {link}. Файлы сохранены.")
        links[link] = folder
    if links:
        target.mkdir(parents=True, exist_ok=True)
        for link, folder in links.items():
            if not link.is_symlink():
                link.symlink_to(folder, target_is_directory=True)
    return len(links)


if __name__ == "__main__":
    client = os.environ["HARNEXUS_CLIENT"]
    home = (
        Path.home() / ".codex"
        if client == "codex"
        else Path(os.environ["HARNEXUS_HOME"]) / client
    )
    try:
        count = connect(Path("skills").resolve(), home / "skills")
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from exc
    print(client, "· подключено навыков Harnexus", count)
