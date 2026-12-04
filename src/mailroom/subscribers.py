"""Subscribers and dates: read the CSV, count, and work out the send date."""
import csv
from dataclasses import dataclass
from datetime import date, timedelta

GROUPS = ["tea-curious", "gift-buyers", "daily-drinkers"]


@dataclass
class Subscriber:
    first_name: str
    last_name: str
    email: str
    group: str
    joined_on: date
    consent: str


def read_subscribers(path: str) -> list[Subscriber]:
    """Read the CSV file and return one Subscriber per row. The only code that uses column names."""
    subscribers: list[Subscriber] = []
    with open(path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            subscribers.append(
                Subscriber(
                    first_name=row["first_name"],
                    last_name=row["last_name"],
                    email=row["email"],
                    group=row["group"],
                    joined_on=date.fromisoformat(row["joined_on"]),
                    consent=row["consent"],
                )
            )
    return subscribers


def count_total(subscribers: list[Subscriber]) -> int:
    return len(subscribers)


def count_by_group(subscribers: list[Subscriber]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for group in GROUPS:
        counts[group] = 0
    for subscriber in subscribers:
        group = subscriber.group
        counts[group] = counts.get(group, 0) + 1
    return counts


def count_joined_since(subscribers: list[Subscriber], run_date: date, days: int) -> int:
    """Count who joined in the last `days` days, up to and including the run date."""
    start = run_date - timedelta(days=days)
    count = 0
    for subscriber in subscribers:
        if start <= subscriber.joined_on <= run_date:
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
