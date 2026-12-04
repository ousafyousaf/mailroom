from datetime import date

from mailroom.subscribers import check_rows

# My prediction was "pata nahi" (I don't know). These answers come from the lab's prompt.
RUN_DATE = date(2026, 11, 20)
ACCEPTED, REJECTED = check_rows("data/new-signups.csv", RUN_DATE)


def test_only_maria_and_ines_are_accepted_with_our_own_rules() -> None:
    names = [subscriber.first_name for subscriber in ACCEPTED]
    assert names == ["Maria", "Ines"]


def test_sara_is_rejected_because_she_is_not_at_example_com() -> None:
    reasons = {rejected.first_name: rejected.reason for rejected in REJECTED}
    assert "@example.com" in reasons["Sara"]


def test_tom_is_rejected_because_he_joined_after_the_run_date() -> None:
    reasons = {rejected.first_name: rejected.reason for rejected in REJECTED}
    assert "after the run date" in reasons["Tom"]
