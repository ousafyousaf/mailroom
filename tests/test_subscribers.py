from datetime import date

from mailroom.subscribers import Subscriber, count_by_group, count_joined_since, count_total, next_send, read_subscribers

SUBSCRIBERS, _ = read_subscribers("data/subscribers.csv")
RUN_DATE = date(2026, 11, 20)


def test_total_subscribers_is_24() -> None:
    assert count_total(SUBSCRIBERS) == 24


def test_each_group_has_8_subscribers() -> None:
    groups = count_by_group(SUBSCRIBERS)
    assert groups["tea-curious"] == 8
    assert groups["gift-buyers"] == 8
    assert groups["daily-drinkers"] == 8


# Human's decision after seeing the result (2026-12-02): first prediction was 24, changed to 7.
def test_joined_in_last_30_days_is_7() -> None:
    assert count_joined_since(SUBSCRIBERS, RUN_DATE, 30) == 7


def test_someone_who_joined_30_days_before_the_run_date_counts() -> None:
    one_person = [
        Subscriber(
            first_name="A", last_name="B", email="a.b@example.com",
            group="tea-curious", joined_on=date(2026, 10, 21), consent="waitlist form",
        )
    ]
    assert count_joined_since(one_person, RUN_DATE, 30) == 1


def test_next_send_is_first_monday_of_next_month() -> None:
    assert next_send(date(2026, 11, 20)) == date(2026, 12, 7)


def test_next_send_after_december_is_in_january() -> None:
    assert next_send(date(2026, 12, 7)) == date(2027, 1, 4)


# Step 9: this test first passed the run date as the text "2026-11-20" and crashed (TypeError).
# pyright named the mistake; the call was fixed, not the type hint.
def test_joined_in_last_30_days_with_run_date_as_a_date() -> None:
    assert count_joined_since(SUBSCRIBERS, date.fromisoformat("2026-11-20"), 30) == 7
