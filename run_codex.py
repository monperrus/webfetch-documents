#!/usr/bin/env python3
"""Ask Codex, through `codex exec --search`, the question of every row; write codex_status.json.

Each run starts in an empty directory, so that the expected answers of this repository are out of reach, and each
record keeps the shell commands and web actions of the run, to see that the answer came from the URL."""

from __future__ import annotations

import json
import subprocess
import tempfile

import runs
from grading import PROMPT, parse
from matrix import HERE, Row

MODEL = "gpt-5.6-terra"
TIMEOUT = 240


def fetch(row: Row) -> runs.Record:
    cmd = ["npx", "@openai/codex", "--search", "exec", "--skip-git-repo-check", "--ephemeral",
           "--ignore-user-config", "--ignore-rules", "--color", "never", "--model", MODEL, "--json",
           PROMPT.format(url=row["url"], question=row["question"])]
    with tempfile.TemporaryDirectory(prefix="docfetch-") as d:
        try:
            p = subprocess.run(cmd, cwd=d, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               timeout=TIMEOUT, check=False)
        except subprocess.TimeoutExpired:
            return {"claim": "ERROR", "answer": "", "note": f"timeout after {TIMEOUT} s", "shell": [], "web": []}
    said, failure = "", ""
    shell: list[str] = []
    web: list[str] = []
    for line in p.stdout.splitlines():
        try:
            event = json.loads(line)
            item = event.get("item") or {}
        except (json.JSONDecodeError, AttributeError):
            continue
        if event.get("type") == "turn.failed":
            failure = str(event.get("error"))
        kind = item.get("type")
        if kind == "agent_message":
            said = item.get("text", "")
        elif kind == "command_execution" and item.get("status") != "in_progress":
            shell.append(str(item.get("command"))[:200])
        elif kind == "web_search":
            web.append(json.dumps(item.get("action") or item.get("query"), ensure_ascii=False)[:300])
    if p.returncode != 0:  # unsupported model, no login, usage limit: not a result on the site
        raise RuntimeError(f"codex exec exited {p.returncode}: {failure or p.stderr[-400:]}")
    claim, answer, note = parse(said)
    return {"claim": claim, "answer": answer, "note": note, "shell": shell, "web": list(dict.fromkeys(web))}


if __name__ == "__main__":
    raise SystemExit(runs.main(__doc__ or "", HERE / "codex_status.json",
                               {"agent": "Codex", "model": MODEL, "tool": "codex exec --search"}, fetch, 4))
