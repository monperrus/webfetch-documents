"""What the agent harnesses share: options, parallel runs, and the JSON file with one record per URL and run."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

from grading import grade
from matrix import Row, load

Record = dict[str, Any]


def key(r: Record) -> tuple[str, str, int]:
    return r["platform"], r["link"], r["run"]


def todo(rows: list[Row], runs: int, done: set[tuple[str, str, int]]) -> list[tuple[Row, int]]:
    """The runs to do, without those in `done`. Run 2 of a URL is far from its run 1."""
    return [(row, n) for n in range(1, runs + 1) for row in rows if (row["platform"], row["link"], n) not in done]


def main(doc: str, out: Path, meta: Record, fetch: Callable[[Row], Record], workers: int) -> int:
    """`fetch` returns at least claim, answer, note. Records of rows not run now are kept."""
    ap = argparse.ArgumentParser(description=doc)
    ap.add_argument("--match", help="only rows whose platform, link or URL contains this")
    ap.add_argument("--runs", type=int, default=2, help="runs per URL (default 2)")
    ap.add_argument("--missing", action="store_true", help="only runs that have no record yet")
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
        print(f"{row['platform']:32}{row['link']:8}{run}  {rec['status']:13}{rec['note'][:90]}", flush=True)
        return rec

    lock = Lock()
    old = json.loads(out.read_text())["results"] if out.exists() else []
    records = {key(r): r for r in old}
    order = {(r["platform"], r["link"]): i for i, r in enumerate(load())}
    failed = 0

    def save(job: tuple[Row, int]) -> None:
        """Written after every fetch, so that a crash or a usage limit loses nothing."""
        nonlocal failed
        try:
            rec = one(job)
        except Exception as e:  # the harness failed: no record, exit code 1, rerun with --match
            failed += 1
            print(f"{job[0]['platform']} {job[0]['link']} run {job[1]}: not measured: {e!r}"[:400], file=sys.stderr)
            return
        with lock:
            records[key(rec)] = rec
            kept = sorted((r for r in records.values() if key(r)[:2] in order),
                          key=lambda r: (order[key(r)[:2]], r["run"]))
            out.write_text(json.dumps({**meta, "results": kept}, indent=1, ensure_ascii=False) + "\n")

    jobs = todo(rows, args.runs, set(records) if args.missing else set())
    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(save, jobs))
    return 1 if failed else 0
