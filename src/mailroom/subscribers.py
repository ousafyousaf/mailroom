"""Subscribers and dates: read the CSV, check each row with the model, count, and work out the send date."""
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, ValidationError

GROUPS = ["tea-curious", "gift-buyers", "daily-drinkers"]


class Subscriber(BaseModel):
    """One subscriber. The model checks each field's shape."""

    first_name: str
    last_name: str
    email: EmailStr
    group: Literal["tea-curious", "gift-buyers", "daily-drinkers"]
    joined_on: date
    consent: str = Field(min_length=1)


@dataclass
class Rejected:
    """A row the model did not accept, and why."""

    first_name: str
    reason: str


def reason_from(error: ValidationError) -> str:
    """One line per wrong field, like 'email: value is not a valid email address'."""
    parts: list[str] = []
    for problem in error.errors():
        field = ".".join(str(name) for name in problem["loc"])
        parts.append(f"{field}: {problem['msg']}")
    return "; ".join(parts)


def check_own_rules(subscriber: Subscriber, run_date: date) -> list[str]:
    """Our own rules check the meaning. They need more than one field on its own,
    like the run date, so they cannot live inside the model."""
    problems: list[str] = []
    if not subscriber.email.endswith("@example.com"):
        problems.append("email: must be at @example.com")
    if subscriber.joined_on > run_date:
        problems.append(f"joined_on: {subscriber.joined_on} is after the run date {run_date}")
    return problems


def check_rows(path: str, run_date: date | None = None) -> tuple[list[Subscriber], list[Rejected]]:
    """Put every row of the CSV through the model, then our own rules when a run date is given.
    Returns the accepted and the rejected rows."""
    accepted: list[Subscriber] = []
    rejected: list[Rejected] = []
    with open(path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            try:
                subscriber = Subscriber.model_validate(row)
            except ValidationError as error:
                rejected.append(Rejected(row["first_name"], reason_from(error)))
                continue
            problems: list[str] = []
            if run_date is not None:
                problems = check_own_rules(subscriber, run_date)
            if len(problems) == 0:
                accepted.append(subscriber)
            else:
                rejected.append(Rejected(subscriber.first_name, "; ".join(problems)))
    return accepted, rejected


def read_subscribers(path: str) -> list[Subscriber]:
    """Read the CSV file and return one Subscriber per row."""
    accepted, _ = check_rows(path)
    return accepted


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
