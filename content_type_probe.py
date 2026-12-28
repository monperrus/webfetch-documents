#!/usr/bin/env python3
"""Is it the content type that stops Claude on GitHub raw? The same PDF bytes, from hosts that label them differently.

Exploratory: not in the pre-registration. Writes content_type_status.json."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import UTC, datetime

import run_claude
from grading import grade
from matrix import HERE, load

HOSTS = ("https://raw.githubusercontent.com/tpn/pdfs/master/", "https://raw.githack.com/tpn/pdfs/master/",
         "https://cdn.jsdelivr.net/gh/tpn/pdfs@master/")


def main() -> None:
    run_claude.API = run_claude.client()
    row = next(r for r in load() if (r["platform"], r["link"]) == ("GitHub", "direct"))
    results = []
    for host in HOSTS:
        url = row["url"].replace(HOSTS[0], host)
        p = subprocess.run(["curl", "-sSL", "--fail", "-m", "30", "-w", "%{stderr}%{content_type}", url],
                           capture_output=True, check=True)
        for run in (1, 2, 3):
            got = run_claude.fetch({**row, "url": url})
            results.append({"url": url, "run": run, "content_type": p.stderr.decode(),
                            "sha256": hashlib.sha256(p.stdout).hexdigest(),
                            "status": grade(got["claim"], got["answer"], row["expected"]), **got})
            print(host, p.stderr.decode(), run, results[-1]["status"], flush=True)
    (HERE / "content_type_status.json").write_text(json.dumps(
        {"at": datetime.now(UTC).isoformat(timespec="seconds"), "model": run_claude.MODEL, "results": results},
        indent=1) + "\n")


if __name__ == "__main__":
    main()
