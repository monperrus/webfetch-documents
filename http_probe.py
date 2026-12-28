#!/usr/bin/env python3
"""What a plain `curl -L -A Mozilla/5.0` gets from every URL: status, type, and whether the answer is in the bytes.

Writes http_status.json."""

from __future__ import annotations

import html
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from grading import matches
from matrix import HERE, Row, load


def body_text(data: bytes) -> str:
    if data[:4] != b"%PDF":
        return html.unescape(re.sub(r"<[^>]+>", "", data.decode("utf-8", "replace")))
    p = subprocess.run(["pdftotext", "-", "-"], input=data, capture_output=True, check=False)
    if p.returncode != 0:
        raise RuntimeError(f"pdftotext: {p.stderr.decode(errors='replace')[:200]}")
    return p.stdout.decode(errors="replace")


def probe(row: Row) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "body"
        p = subprocess.run(["curl", "-sSL", "--max-time", "30", "-A", "Mozilla/5.0", "-o", str(f), "-w",
                            "%{http_code}\t%{content_type}", row["url"]], capture_output=True, text=True, check=False)
        data = f.read_bytes() if f.exists() else b""
    code, _, ctype = p.stdout.partition("\t")
    return {"platform": row["platform"], "link": row["link"], "url": row["url"],
            "http": int(code) if code.isdigit() and code != "000" else None, "content_type": ctype,
            "bytes": len(data), "is_pdf": data[:4] == b"%PDF",
            "has_answer": matches(body_text(data), row["expected"]), "error": p.stderr.strip()[:200]}


def main() -> None:
    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(probe, load()))
    (HERE / "http_status.json").write_text(json.dumps(
        {"at": datetime.now(UTC).isoformat(timespec="seconds"), "results": results}, indent=1) + "\n")


if __name__ == "__main__":
    main()
