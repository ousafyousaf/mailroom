"""Subscribers and dates: read the CSV, count, and work out the send date."""
import csv
from datetime import date, timedelta

GROUPS = ["tea-curious", "gift-buyers", "daily-drinkers"]


def read_subscribers(path: str) -> list[dict[str, str]]:
    """Read the CSV file and return a list of rows (one dictionary per subscriber)."""
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def count_total(subscribers: list[dict[str, str]]) -> int:
    return len(subscribers)


def count_by_group(subscribers: list[dict[str, str]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for group in GROUPS:
        counts[group] = 0
    for subscriber in subscribers:
        group = subscriber["group"]
        counts[group] = counts.get(group, 0) + 1
    return counts


def count_joined_since(subscribers: list[dict[str, str]], run_date: date, days: int) -> int:
    """Count who joined in the last `days` days, up to and including the run date."""
    start = run_date - timedelta(days=days)
    count = 0
    for subscriber in subscribers:
        joined = date.fromisoformat(subscriber["joined_on"])
        if start <= joined <= run_date:
            count = count + 1
    return count


def next_send(run_date: date) -> date:
    """The first Monday of the month after the run date."""
    if run_date.month == 12:
        day = date(run_date.year + 1, 1, 1)
    else:
        day = date(run_date.year, run_date.month + 1, 1)
    while day.weekday() != 0:  # 0 is Monday
        day = day + timedelta(days=1)
    return day
