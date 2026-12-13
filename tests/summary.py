"""Read only test results under isolated profiles, never print conversations."""

import json
import os
from pathlib import Path


def model(path, turn=0):
    id = json.loads(path.open().readline())["thread_id"]
    file = next((path.parent / ".codex/sessions").rglob("*" + id + ".jsonl"))
    n = -1
    size = 0
    count = 0
    for line in file.open():
        row = json.loads(line)
        item = row["payload"]
        if item.get("type") == "task_started":
            n += 1
        if (
            n == turn
            and row["type"] == "response_item"
            and item.get("type", "").endswith("_call_output")
        ):
            count += 1
            output = item["output"]
            size += (
                len(output.encode())
                if isinstance(output, str)
                else sum(len(c.get("text", "").encode()) for c in output)
            )
    return size, count


print(
    "profile,test,input,cached,output,seconds,commands_and_mcp,body_bytes,model_bytes,outer_calls"
)
for variant in "ABCD":
    for path in sorted((Path(os.environ["NEXUS_ROOT"]) / variant).glob("*.out")):
        rows = [
            json.loads(line)
            for line in path.read_text().splitlines()
            if line.startswith("{")
        ]
        if not rows or rows[-1]["type"] != "turn.completed":
            print(variant, path.stem, "incomplete", sep=",")
            continue
        usage = rows[-1]["usage"]
        if path.stem == "resume":
            previous = json.loads(
                path.with_name("log.out").read_text().splitlines()[-1]
            )["usage"]
            usage = {
                k: v - previous.get(k, 0)
                for k, v in usage.items()
                if isinstance(v, int)
            }
        times = path.with_suffix(".time").read_text().split()
        seconds = (
            round((int(times[1]) - int(times[0])) / 1000, 1) if len(times) == 2 else "-"
        )
        calls = [
            r["item"]
            for r in rows
            if r["type"] == "item.completed"
            and r["item"]["type"] in ("command_execution", "mcp_tool_call")
        ]
        size = 0
        for item in calls:
            body = item.get("aggregated_output") or "".join(
                c.get("text", "") for c in (item.get("result") or {}).get("content", [])
            )
            size += len(body.encode())
        print(
            variant,
            path.stem,
            usage["input_tokens"],
            usage["cached_input_tokens"],
            usage["output_tokens"],
            seconds,
            len(calls),
            size,
            *model(path, int(path.stem == "resume")),
            sep=",",
        )
