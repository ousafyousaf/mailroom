"""Subscribers and dates: read the CSV, check each row with the model, count, and work out the send date."""
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, ValidationError

from mailroom.errors import DataFileError

GROUPS = ["tea-curious", "gift-buyers", "daily-drinkers"]


class Subscriber(BaseModel):
    """One subscriber. The model checks each field's shape."""

    first_name: str
    last_name: str
    email: EmailStr
    group: Literal["tea-curious", "gift-buyers", "daily-drinkers"]
    joined_on: date
    consent: str = Field(min_length=1)


COLUMNS = ["first_name", "last_name", "email", "group", "joined_on", "consent"]


@dataclass
class Problem:
    """One thing wrong in one row: its line in the file, its field, and what is wrong."""

    row: int
    first_name: str
    field: str
    message: str

    @property
    def reason(self) -> str:
        return f"{self.field}: {self.message}"


def check_own_rules(subscriber: Subscriber, run_date: date) -> list[tuple[str, str]]:
    """Our own rules check the meaning. They need more than one field on its own,
    like the run date, so they cannot live inside the model. Returns (field, message) pairs."""
    problems: list[tuple[str, str]] = []
    if not subscriber.email.endswith("@example.com"):
        problems.append(("email", "must be at @example.com"))
    if subscriber.joined_on > run_date:
        problems.append(("joined_on", f"{subscriber.joined_on} is after the run date {run_date}"))
    return problems


def read_subscribers(path: str, run_date: date | None = None) -> tuple[list[Subscriber], list[Problem]]:
    """Read the CSV: every row goes through the model, then our own rules when a run date is given.
    Returns the good subscribers and every problem. A missing file or wrong columns stops everything."""
    good: list[Subscriber] = []
    problems: list[Problem] = []
    try:
        file = open(path, encoding="utf-8", newline="")
    except FileNotFoundError:
        raise DataFileError(f"There is no file called {path}.")
    with file:
        reader = csv.DictReader(file)
        if reader.fieldnames != COLUMNS:
            raise DataFileError(f"{path} has the wrong columns: expected {', '.join(COLUMNS)}.")
        for line, row in enumerate(reader, start=2):  # line 1 is the header
            try:
                subscriber = Subscriber.model_validate(row)
            except ValidationError as error:
                for wrong in error.errors():
                    field = ".".join(str(name) for name in wrong["loc"])
                    problems.append(Problem(line, row["first_name"], field, wrong["msg"]))
                continue
            own: list[tuple[str, str]] = []
            if run_date is not None:
                own = check_own_rules(subscriber, run_date)
            if len(own) == 0:
                good.append(subscriber)
            for field, message in own:
                problems.append(Problem(line, subscriber.first_name, field, message))
    return good, problems


def check_rows(path: str, run_date: date | None = None) -> tuple[list[Subscriber], list[Problem]]:
    """The accepted subscribers and the rejected rows (same as read_subscribers)."""
    return read_subscribers(path, run_date)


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
