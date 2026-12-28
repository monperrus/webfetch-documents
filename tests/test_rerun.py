"""Which runs are done again, and which URLs the index follow-up asks for."""

from __future__ import annotations

import index_followup
import runs
from matrix import CONTROLS


def test_todo_skips_only_recorded_runs() -> None:
    rows = CONTROLS[:2]
    done = {(rows[0]["platform"], rows[0]["link"], 2)}
    assert len(runs.todo(rows, 2, set())) == 4
    assert runs.todo(rows, 2, done) == [(rows[0], 1), (rows[1], 1), (rows[1], 2)]


def test_followup_variants() -> None:
    got = index_followup.variants()
    assert [n for n, _ in got] == ["original", "published", "new"] * 2
    known = {r["url"] for r in CONTROLS}
    assert all((r["url"] in known) == (n != "new") for n, r in got)
    again = index_followup.variants()
    assert {r["url"] for n, r in got if n == "new"}.isdisjoint(r["url"] for n, r in again if n == "new")
