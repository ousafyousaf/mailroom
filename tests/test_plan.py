import json
from datetime import date
from pathlib import Path

from mailroom.issue import Issue, read_issue
from mailroom.plan import make_plan, write_plan
from mailroom.subscribers import read_subscribers

# My prediction was "pata nahi" (I don't know). These answers come from the lab's prompt.
RUN_DATE = date(2026, 12, 7)
SUBSCRIBERS, _ = read_subscribers("data/subscribers.csv", RUN_DATE)


def test_the_plan_has_24_entries_and_the_first_is_to_ayesha() -> None:
    plan = make_plan(read_issue("issues/issue-01.md"), SUBSCRIBERS, RUN_DATE)
    assert len(plan.entries) == 24
    first = plan.entries[0]
    assert first.to == "ayesha.khan@example.com"
    assert "Hi Ayesha" in first.text


def test_every_placeholder_is_filled_and_the_run_date_is_in() -> None:
    plan = make_plan(read_issue("issues/issue-01.md"), SUBSCRIBERS, RUN_DATE)
    for entry in plan.entries:
        assert "{{" not in entry.text
        assert "12 Leaf Lane, Portland, OR 97201" in entry.text
        assert "https://kettlebird.example/unsubscribe" in entry.text
    assert plan.run_date == RUN_DATE


def test_an_issue_that_fails_the_check_writes_no_plan(tmp_path: Path) -> None:
    path = tmp_path / "plan.json"
    bad = Issue("Subject: \nPreview: x\n")
    written = write_plan(bad, SUBSCRIBERS, RUN_DATE, str(path))
    assert written is False
    assert not path.exists()


def test_a_good_issue_writes_a_plan_that_reads_back(tmp_path: Path) -> None:
    path = tmp_path / "plan.json"
    assert write_plan(read_issue("issues/issue-01.md"), SUBSCRIBERS, RUN_DATE, str(path)) is True
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    assert len(data["entries"]) == 24
    assert data["run_date"] == "2026-12-07"
