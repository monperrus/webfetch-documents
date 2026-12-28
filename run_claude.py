#!/usr/bin/env python3
"""Ask Claude, with the API web_fetch tool, the question of every row; write claude_status.json.

Beside the graded answer, each record says what the fetch tool itself returned: its error code, and whether the
fetched content holds the expected answer. The two differ when the model misreads what it got."""

from __future__ import annotations

import base64
import json
import time
from pathlib import Path
from typing import Any

import anthropic

import runs
from grading import PROMPT, matches, parse
from matrix import HERE, Row
from pdf import pdf_text

MODEL = "claude-haiku-4-5-20251001"
TOOL = {"type": "web_fetch_20260209", "name": "web_fetch", "allowed_callers": ["direct"], "max_uses": 3}
CREDENTIALS = Path.home() / ".claude" / ".credentials.json"


def client() -> anthropic.Anthropic:
    token = json.loads(CREDENTIALS.read_text()).get("claudeAiOauth", {}).get("accessToken")
    if not token:
        raise SystemExit(f"no claudeAiOauth.accessToken in {CREDENTIALS}")
    return anthropic.Anthropic(auth_token=token, max_retries=5, timeout=180)


def document_text(source: dict[str, str]) -> str:
    if source["type"] != "base64":
        return source["data"]
    return pdf_text(base64.b64decode(source["data"]))


def fetch(row: Row) -> runs.Record:
    """Ask, and ask again while the tool answers too_many_requests, so that our own pace is not measured. What
    remains after a minute is a limit on that site: on 2026-12-28, other sites were fetched between two refusals."""
    for wait in (20, 40):
        rec = ask(row)
        if "too_many_requests" not in rec["tool_errors"] or rec["claim"] != "ERROR":
            return rec
        time.sleep(wait)
    return ask(row)


def ask(row: Row) -> runs.Record:
    messages: list[Any] = [{"role": "user", "content": PROMPT.format(url=row["url"], question=row["question"])}]
    errors: list[str] = []
    urls: list[str] = []
    content = said = ""
    for _ in range(4):
        try:
            r = API.messages.create(model=MODEL, max_tokens=600, tools=[TOOL], messages=messages)  # type: ignore
        except anthropic.APIError as e:
            if isinstance(e, (anthropic.AuthenticationError, anthropic.RateLimitError)):
                raise  # the harness failed, not the site
            said = json.dumps({"status": "ERROR", "answer": "", "note": f"API error: {str(e)[:200]}"})
            break
        blocks: list[Any] = r.to_dict(warnings=False)["content"]  # type: ignore[assignment]  # dicts: old SDKs do not type web_fetch
        for b in blocks:
            if b["type"] == "web_fetch_tool_result":
                if b["content"]["type"] == "web_fetch_tool_result_error":
                    errors.append(b["content"]["error_code"])
                else:
                    urls.append(b["content"]["url"])
                    content += document_text(b["content"]["content"]["source"])
        said = " ".join(b["text"] for b in blocks if b["type"] == "text")
        if r.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": blocks})
        time.sleep(1)
    claim, answer, note = parse(said)
    return {"claim": claim, "answer": answer, "note": note, "tool_errors": errors, "fetched_urls": urls,
            "fetched_chars": len(content), "fetched_has_answer": matches(content, row["expected"]),
            "fetched_head": " ".join(content.split())[:300]}


if __name__ == "__main__":
    API = client()
    raise SystemExit(runs.main(__doc__ or "", HERE / "claude_status.json",
                               {"agent": "Claude", "model": MODEL, "tool": TOOL["type"]}, fetch, 6))
