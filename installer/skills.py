"""Generate native configuration files only in Harnexus's own data directory."""

import json
import os
import subprocess as sp
import sys
from pathlib import Path

root = Path(os.environ["HARNEXUS_HOME"])
client = sys.argv[1]
target = (Path.home() / ".codex" if client == "codex" else root / client) / "skills"
source = Path("skills").resolve(strict=True)
config = Path(os.environ["SKILLSHARE_CONFIG"])
config.parent.mkdir(parents=True, exist_ok=True)
if config.exists():
    # Keep user filters and settings from the dashboard across installs.
    lines = config.read_text().splitlines()
    for i, line in enumerate(lines):
        if line.startswith("source:"):
            lines[i] = "source: " + json.dumps(str(source), ensure_ascii=False)
            break
    else:
        sys.exit(f"Проверьте source в {config}")
    config.write_text("\n".join(lines) + "\n")
    targets = json.loads(
        sp.check_output(["skillshare", "target", "list", "-g", "--json"])
    )
    if (
        len(targets["targets"]) != 1
        or targets["targets"][0]["name"] != client
        or Path(targets["targets"][0]["path"]) != target
    ):
        sys.exit(f"Проверьте единственную цель {client} в {config}")
else:
    lines = [
        "source: " + json.dumps(str(source), ensure_ascii=False),
        "mode: merge",
        "target_naming: standard",
        "targets:",
        f"  {client}:",
        "    path: " + json.dumps(str(target), ensure_ascii=False),
    ]
    config.write_text("\n".join(lines) + "\n")
