"""Generate native configuration files only in Harnexus's own data directory."""

import json
import os
import subprocess as sp
import sys
from pathlib import Path

root = Path(os.environ["HARNEXUS_HOME"])
clients = sys.argv[1:]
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
    known = {item["name"] for item in targets["targets"]}
    for client in clients:
        if client not in known:
            sp.run(
                ["skillshare", "target", "add", client, root / client / "skills", "-g"],
                check=True,
            )
else:
    # JSON string quoting is valid YAML, including paths containing spaces.
    lines = [
        "source: " + json.dumps(str(source), ensure_ascii=False),
        "mode: merge",
        "target_naming: standard",
        "targets:",
    ]
    for client in clients:
        target = root / client / "skills"
        lines += [
            f"  {client}:",
            "    path: " + json.dumps(str(target), ensure_ascii=False),
        ]
    config.write_text("\n".join(lines) + "\n")
