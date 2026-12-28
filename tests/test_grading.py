"""The grader and the controls: a known positive, a known negative and the boundary cases."""

from __future__ import annotations

import pytest

from check_controls import failures
from grading import grade, matches, parse
from matrix import CONTROL_POSITIVE, PUBLIC, load


@pytest.mark.parametrize(("claim", "answer", "status"), [
    ("FULL_TEXT", "The code is K12AB34CD.", "FULL_TEXT"),
    ("FULL_TEXT", "k12ab 34cd", "FULL_TEXT"),  # line break or case changed by the PDF extraction
    ("FULL_TEXT", "K12AB34CE", "WRONG"),
    ("FULL_TEXT", "", "WRONG"),
    ("LANDING_ONLY", "K12AB34CD", "LANDING_ONLY"),
])
def test_grade(claim: str, answer: str, status: str) -> None:
    assert grade(claim, answer, [["K12AB34CD"]]) == status


def test_no_reference_answer_is_never_a_success() -> None:
    assert grade("FULL_TEXT", "anything", []) == "UNVERIFIED"
    assert not matches("anything", [])


def test_all_strings_of_one_alternative_are_needed() -> None:
    expected = [["30", "50"], ["thirty"]]
    assert matches("30 methods, 50 datasets", expected)
    assert matches("Thirty", expected)
    assert not matches("30 methods", expected)


def test_full_width_forms_match() -> None:
    assert matches("２０２１ 年 7 月 15 日", [["2021年7月15"]])


def test_parse_takes_the_last_valid_object() -> None:
    text = 'I will {"status": "ERROR", "answer": ""} then {"status": "FULL_TEXT", "answer": "x", "note": "n"}'
    assert parse(text) == ("FULL_TEXT", "x", "n")
    assert parse("no json")[0] == "ERROR"
    assert parse('{"status": "MAYBE", "answer": "x"}')[0] == "ERROR"


def test_rows_are_unique_and_public_ones_have_an_answer_when_open() -> None:
    keys = [(r["platform"], r["link"]) for r in load()]
    assert len(keys) == len(set(keys))
    assert len({r["url"] for r in load()}) == len(keys)
    unknown = {r["platform"] for r in PUBLIC if not r["expected"] and r["access"] in ("view", "download")}
    assert unknown == {"Proton Drive", "Lanzou"}  # no reference text could be got: UNVERIFIED at best


def test_answers_are_not_in_the_question_or_url() -> None:
    for r in load():
        assert not matches(r["question"] + r["url"], r["expected"]), r["platform"]


def _run(platform: str, link: str, run: int, status: str) -> dict[str, object]:
    return {"platform": platform, "link": link, "run": run, "status": status}


def test_controls() -> None:
    rows = [r for r in PUBLIC if r["platform"] == "Slack"]
    good = [_run(*CONTROL_POSITIVE, n, "FULL_TEXT") for n in (1, 2)] + [_run("Slack", "share", 1, "BLOCKED")]
    assert failures(good, rows, "a") == []
    assert failures(good[1:], rows, "a")  # a single positive run
    assert failures([*good[:2], _run("Slack", "share", 1, "FULL_TEXT")], rows, "a")
