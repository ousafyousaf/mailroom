from datetime import date
from pathlib import Path

from mailroom.report import SentEmail, count_per_group, failures, read_sent, write_sent
from mailroom.subscribers import read_subscribers

# My prediction (which files) was "pata nahi". These answers come from the lab's prompt.
SUBSCRIBERS, _ = read_subscribers("data/subscribers.csv", date(2026, 12, 7))
SENT_TO_ALL = [SentEmail(id=f"id-{n}", to=s.email, status="sent") for n, s in enumerate(SUBSCRIBERS)]


def test_after_a_send_to_all_24_the_report_says_8_per_group() -> None:
    assert count_per_group(SENT_TO_ALL, SUBSCRIBERS) == {"tea-curious": 8, "gift-buyers": 8, "daily-drinkers": 8}


def test_after_a_send_to_all_24_there_are_no_failures() -> None:
    assert failures(SENT_TO_ALL) == []


def test_a_failed_email_is_reported() -> None:
    sent = [*SENT_TO_ALL[:23], SentEmail(id="", to=SUBSCRIBERS[23].email, status="failed: busy")]
    assert [email.to for email in failures(sent)] == [SUBSCRIBERS[23].email]


def test_sent_json_is_written_and_read_back_through_the_model(tmp_path: Path) -> None:
    path = str(tmp_path / "sent.json")
    write_sent(path, SENT_TO_ALL)
    assert read_sent(path) == SENT_TO_ALL
