"""What the agent harnesses share: options, parallel runs, and the JSON file with one record per URL and run."""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from grading import grade
from matrix import Row, load

Record = dict[str, Any]


def key(r: Record) -> tuple[str, str, int]:
    return r["platform"], r["link"], r["run"]


def main(doc: str, out: Path, meta: Record, fetch: Callable[[Row], Record], workers: int) -> int:
    """`fetch` returns at least claim, answer, note. Records of rows not run now are kept."""
    ap = argparse.ArgumentParser(description=doc)
    ap.add_argument("--match", help="only rows whose platform, link or URL contains this")
    ap.add_argument("--runs", type=int, default=2, help="runs per URL (default 2)")
    ap.add_argument("--workers", type=int, default=workers, help=f"parallel fetches (default {workers})")
    args = ap.parse_args()
    rows = load(args.match)
    if not rows:
        raise SystemExit("no row matches")

    def one(job: tuple[Row, int]) -> Record:
        row, run = job
        got = fetch(row)
        rec = {"platform": row["platform"], "link": row["link"], "url": row["url"], "run": run,
               "status": grade(got["claim"], got["answer"], row["expected"]), **got,
               "at": datetime.now(UTC).isoformat(timespec="seconds")}
        print(f"{row['platform']:26}{row['link']:8}{run}  {rec['status']:13}{rec['note'][:90]}", flush=True)
        return rec

    jobs = [(row, n) for n in range(1, args.runs + 1) for row in rows]  # run 2 of a URL is far from its run 1
    with ThreadPoolExecutor(args.workers) as ex:
        new = list(ex.map(one, jobs))
    old = json.loads(out.read_text())["results"] if out.exists() else []
    merged = {key(r): r for r in old} | {key(r): r for r in new}
    order = {(r["platform"], r["link"]): i for i, r in enumerate(load())}
    results = sorted((r for r in merged.values() if key(r)[:2] in order), key=lambda r: (order[key(r)[:2]], r["run"]))
    out.write_text(json.dumps({**meta, "results": results}, indent=1, ensure_ascii=False) + "\n")
    return 0
