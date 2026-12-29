#!/usr/bin/env python3
"""Does Codex start to read a URL once it is publicly linked? Append one measurement to index_followup.json.

Three variants of two pages that Codex reads: the original URL; the URL with the query string that was published on
2026-12-28 in github.com/openai/codex/issues/49516; and the URL with a random query string, new at each measurement.
If Codex checks an index of crawled URLs, the published variant can become readable; the new one stays refused."""

from __future__ import annotations

import json
import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any

import run_codex
from grading import grade
from matrix import CONTROLS, HERE, Row

# Not the model of codex_status.json: Codex stopped serving gpt-5.6-terra to ChatGPT accounts by 2026-12-29. Compare
# only measurements made with the same model.
MODEL = "gpt-5.6-luna"
OUT = HERE / "index_followup.json"
PAGES = {"control: ACL Anthology": "?", "control: PLOS ONE": "&"}
PUBLISHED = "v=8c1f4be27d"
RUNS = 2


def variants() -> list[tuple[str, Row]]:
    out: list[tuple[str, Row]] = []
    for row in CONTROLS:
        if sep := PAGES.get(row["platform"]):
            out.append(("original", row))
            for name, query in (("published", PUBLISHED), ("new", f"v={secrets.token_hex(5)}")):
                changed = row.copy()
                changed["url"] = f"{row['url']}{sep}{query}"
                out.append((name, changed))
    return out


def measure(job: tuple[str, Row, int]) -> dict[str, Any]:
    name, row, run = job
    got = run_codex.fetch(row)
    return {"variant": name, "url": row["url"], "run": run,
            "status": grade(got["claim"], got["answer"], row["expected"]), **got}


def main() -> int:
    run_codex.MODEL = MODEL
    jobs = [(name, row, n) for name, row in variants() for n in range(1, RUNS + 1)]
    at = datetime.now(UTC).isoformat(timespec="seconds")
    with ThreadPoolExecutor(4) as ex:  # a harness failure raises: nothing is recorded
        results = list(ex.map(measure, jobs))
    old = json.loads(OUT.read_text()) if OUT.exists() else []
    history = [*old, {"at": at, "model": MODEL, "results": results}]
    OUT.write_text(json.dumps(history, indent=1, ensure_ascii=False) + "\n")
    for r in results:
        print(f"{r['variant']:10}{r['run']}  {r['status']:13}{r['url']}")
    if any(r["status"] != "FULL_TEXT" for r in results if r["variant"] == "original"):
        print("invalid: an original URL was not read", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
