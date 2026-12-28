#!/usr/bin/env python3
"""Does the robots.txt of each URL's host allow it to the user-triggered agents of Anthropic and OpenAI?

Writes robots_status.json. `allowed` is null when robots.txt could not be got (then crawlers commonly assume yes)."""

from __future__ import annotations

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from urllib.parse import urlsplit

from protego import Protego

from matrix import HERE, Row, load

AGENTS = ("Claude-User", "ChatGPT-User", "*")


def probe(row: Row) -> dict[str, object]:
    u = urlsplit(row["url"])
    p = subprocess.run(["curl", "-sSL", "--max-time", "12", "--retry", "3", "--retry-all-errors", "-A",
                        "Mozilla/5.0", "-w", "\n%{http_code}",
                        f"{u.scheme}://{u.netloc}/robots.txt"], capture_output=True, text=True, check=False,
                       errors="replace")
    body, _, code = p.stdout.rpartition("\n")
    rec: dict[str, object] = {"platform": row["platform"], "link": row["link"], "url": row["url"], "http": code}
    is_robots = code == "200" and "user-agent" in body.lower() and "<html" not in body.lower()
    # Protego follows RFC 9309 (longest match, wildcards); the standard library's robotparser does not.
    rules = Protego.parse(body)
    rec["allowed"] = {a: rules.can_fetch(row["url"], a) for a in AGENTS} if is_robots else None
    return rec


def main() -> None:
    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(probe, load()))
    (HERE / "robots_status.json").write_text(json.dumps(
        {"at": datetime.now(UTC).isoformat(timespec="seconds"), "results": results}, indent=1) + "\n")


if __name__ == "__main__":
    main()
