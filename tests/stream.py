"""One generator invocation, one counter line. No marker file."""

import secrets
from pathlib import Path

tags = {
    0: "FIRSTPOINT",
    8000: "MIDPOINT",
    15999: "LASTPOINT",
    11925: "ROOTCAUSE certificate expired",
}
with Path(__file__).with_name("count").open("a") as count:
    count.write("1\n")
for i in range(16000):
    msg = (
        f"{tags[i]} {secrets.token_hex(8)}"
        if i in tags
        else f"healthy worker progress {i % 29}"
    )
    print(f"{i:05} {msg} " + "." * 64)
