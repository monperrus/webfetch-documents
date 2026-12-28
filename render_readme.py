#!/usr/bin/env python3
"""Write the generated tables of README.md from the JSON datasets; `--check` exits 1 if they are stale."""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

from matrix import HERE, OPEN_ACCESS, Row, load

README = HERE / "README.md"
ICON = {"FULL_TEXT": "✅", "LANDING_ONLY": "📄", "BLOCKED": "🚫", "ERROR": "❌", "WRONG": "⚠️", "UNVERIFIED": "❔"}
# When two runs fail differently, the one that says most is shown.
TELLING = ("WRONG", "UNVERIFIED", "LANDING_ONLY", "BLOCKED", "ERROR")
ACCESS = {"view": "👁 reads it", "download": "⬇️ downloads it", "captcha": "🧩 CAPTCHA", "login": "🔒 login",
          "dead": "💀 gone"}
Records = dict[tuple[str, str], list[dict[str, Any]]]


def results(name: str) -> Records:
    out: Records = {}
    for r in json.loads((HERE / f"{name}_status.json").read_text())["results"]:
        out.setdefault((r["platform"], r["link"]), []).append(r)
    return out


def verdict(runs: list[dict[str, Any]]) -> str:
    """FULL_TEXT needs every run; "MIXED" when only some read the document."""
    got = {r["status"] for r in runs}
    if got == {"FULL_TEXT"}:
        return "FULL_TEXT"
    return "MIXED" if "FULL_TEXT" in got else next(s for s in TELLING if s in got)


def cell(runs: list[dict[str, Any]]) -> str:
    v = verdict(runs)
    if v == "MIXED":
        return f"◐ {sum(r['status'] == 'FULL_TEXT' for r in runs)} of {len(runs)} runs"
    return f"{ICON[v]} `{v}`"


def obstacle(row: Row, runs: list[dict[str, Any]], robots: dict[str, Any]) -> str:
    """What stopped Claude, from the error code of its fetch tool and from what the tool returned."""
    if verdict(runs) == "FULL_TEXT":
        return ""
    errors = {e for r in runs for e in r["tool_errors"]}
    if "url_not_allowed" in errors:
        allowed = robots["allowed"]
        if allowed and not allowed["Claude-User"]:
            return "robots.txt disallows it"
        return "tool refuses the URL"
    if "too_many_requests" in errors:
        return "rate limit on that site"
    if any(r["fetched_has_answer"] for r in runs):
        return "text fetched, model did not use it"
    if any(r["fetched_head"].startswith("JVBERi") for r in runs):
        return "PDF served as octet-stream"
    if any(r["fetched_chars"] for r in runs):
        return "page without the document text"
    return "site refuses the fetch"


def tables() -> dict[str, str]:
    claude, codex = results("claude"), results("codex")
    robots = {(r["platform"], r["link"]): r for r in results_flat("robots")}
    http = {(r["platform"], r["link"]): r for r in results_flat("http")}

    def rank(row: Row) -> tuple[int, int, int]:
        k = (row["platform"], row["link"])
        return (-sum(verdict(a[k]) == "FULL_TEXT" for a in (claude, codex)), row["access"] not in OPEN_ACCESS,
                TELLING.index(v) if (v := verdict(claude[k])) in TELLING else -1)

    head = ("| Platform | Link | URL is | A person | curl | Claude | Codex | What stops Claude |\n"
            "|---|---|---|---|:-:|---|---|---|\n")
    age = {"planted": "new", "public": "published", "control": "control"}

    def line(row: Row) -> str:
        k = (row["platform"], row["link"])
        code = f"{http[k]['http'] or '–'}{' + text' if http[k]['has_answer'] else ''}"
        return (f"| {k[0]} | {k[1]} | {age[row['source']]} | {ACCESS[row['access']]} | {code} | {cell(claude[k])} | "
                f"{cell(codex[k])} | {obstacle(row, claude[k], robots[k])} |\n")

    rows = load()
    matrix = [r for r in rows if r["source"] != "control"]
    out = {"MATRIX": head + "".join(map(line, sorted(matrix, key=rank))),
           "CONTROLS": head + "".join(line(r) for r in rows if r["source"] == "control")}
    summary = "| Links a person can open without an account | n | Claude reads | Codex reads |\n|---|--:|--:|--:|\n"
    can = [r for r in matrix if r["access"] in OPEN_ACCESS]
    for label, sel in (("share links", [r for r in can if r["link"] == "share"]),
                       ("direct links", [r for r in can if r["link"] == "direct"]),
                       ("new URLs (planted)", [r for r in can if r["source"] == "planted"]),
                       ("published URLs", [r for r in can if r["source"] == "public"]), ("all", can)):
        read = [sum(verdict(a[(r["platform"], r["link"])]) == "FULL_TEXT" for r in sel) for a in (claude, codex)]
        summary += f"| {label} | {len(sel)} | {read[0]} | {read[1]} |\n"
    out["SUMMARY"] = summary
    return out


def results_flat(name: str) -> list[dict[str, Any]]:
    return list(json.loads((HERE / f"{name}_status.json").read_text())["results"])


def rendered(text: str) -> str:
    for name, table in tables().items():
        text, n = re.subn(rf"(<!-- {name}:START[^>]*-->\n).*?(<!-- {name}:END -->)",
                          lambda m, t=table: m[1] + t + m[2], text, flags=re.DOTALL)  # type: ignore[misc]
        if n != 1:
            raise SystemExit(f"README.md needs exactly one {name} block, found {n}")
    return text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    old = README.read_text()
    new = rendered(old)
    if args.check:
        if new != old:
            print("README.md tables are stale: run python3 render_readme.py", file=sys.stderr)
        return int(new != old)
    if new != old:
        README.write_text(new)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
