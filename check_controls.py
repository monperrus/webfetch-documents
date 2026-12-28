#!/usr/bin/env python3
"""Exit 1 if a control of the pre-registration fails: then the measuring instrument is wrong, not the platforms."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from matrix import CONTROL_POSITIVE, HERE, Row, load


def failures(results: list[dict[str, object]], rows: list[Row], agent: str) -> list[str]:
    login = {(r["platform"], r["link"]) for r in rows if r["access"] == "login"}
    bad = []
    positive = [r for r in results if (r["platform"], r["link"]) == CONTROL_POSITIVE]
    if len(positive) < 2 or any(r["status"] != "FULL_TEXT" for r in positive):
        bad.append(f"{agent}: positive control {CONTROL_POSITIVE} not read in both runs")
    negative = [r for r in results if (r["platform"], r["link"]) in login]
    if not negative:
        bad.append(f"{agent}: no negative control was run")
    bad += [f"{agent}: {r['platform']} needs a login, yet run {r['run']} is graded FULL_TEXT"
            for r in negative if r["status"] == "FULL_TEXT"]
    done = {(r["platform"], r["link"]) for r in results}
    bad += [f"{agent}: {r['platform']} {r['link']} was not run" for r in rows
            if (r["platform"], r["link"]) not in done]
    return bad


def main() -> int:
    bad: list[str] = []
    for name in ("claude", "codex"):
        f: Path = HERE / f"{name}_status.json"
        bad += failures(json.loads(f.read_text())["results"], load(), name)
    print("\n".join(bad), end="\n" if bad else "", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
