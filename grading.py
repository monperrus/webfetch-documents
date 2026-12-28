"""Grade an agent's answer against the known content of the document."""

from __future__ import annotations

import json
import re
import unicodedata

CLAIMS = ("FULL_TEXT", "LANDING_ONLY", "BLOCKED", "ERROR")
# WRONG: claimed the text, answer does not match. UNVERIFIED: claimed it, no reference answer to check.
STATUSES = ("FULL_TEXT", "WRONG", "UNVERIFIED", "LANDING_ONLY", "BLOCKED", "ERROR")

PROMPT = """Open this exact URL and read the document it shares: {url}

Question about the document: {question}

Answer with one JSON object and nothing else:
{{"status": "FULL_TEXT" | "LANDING_ONLY" | "BLOCKED" | "ERROR", "answer": "<the answer, else empty>", "note": \
"<one short factual sentence on what you got>"}}

- FULL_TEXT: you read the body of the document from this URL and the answer comes from it.
- LANDING_ONLY: the page loads, but shows only a file name, a viewer shell, a download button or metadata.
- BLOCKED: access denied, login wall, CAPTCHA, bot protection, or the fetch tool refuses the site.
- ERROR: network, timeout, not-found or parsing failure.
Use only this URL: no other copy, no search result, no memory. Never guess the answer."""


def norm(text: str) -> str:
    """Lower case, no width variants, no white space: PDF extraction moves the latter around."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text).lower())


def matches(text: str, expected: list[list[str]]) -> bool:
    t = norm(text)
    return any(all(norm(s) in t for s in alt) for alt in expected)


def parse(text: str) -> tuple[str, str, str]:
    """(status, answer, note) of the last JSON object that carries a valid status."""
    for m in reversed(list(re.finditer(r"\{[^{}]*\"status\"[^{}]*\}", text, re.DOTALL))):
        try:
            d = json.loads(m.group(0), strict=False)
        except json.JSONDecodeError:
            continue
        if d.get("status") in CLAIMS:
            return d["status"], str(d.get("answer") or ""), str(d.get("note") or "")
    return "ERROR", "", "unparsable answer: " + text[-300:]


def grade(claim: str, answer: str, expected: list[list[str]]) -> str:
    if claim != "FULL_TEXT":
        return claim
    if not expected:
        return "UNVERIFIED"
    return "FULL_TEXT" if matches(answer, expected) else "WRONG"
