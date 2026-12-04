"""The plan: what would be sent, to whom, written as JSON before anything goes out."""
import os
from datetime import date

from pydantic import BaseModel

from mailroom.checks import check_issue
from mailroom.issue import Issue
from mailroom.subscribers import Subscriber

COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://kettlebird.example/unsubscribe"


class Entry(BaseModel):
    to: str
    subject: str
    text: str
    idempotency_key: str = ""


class Plan(BaseModel):
    run_date: date  # JSON has no dates: it is written as the text "2026-12-07"
    entries: list[Entry]


def idempotency_key(subject: str, to: str) -> str:
    """The same issue to the same person always gets the same key, so a retry can never send twice."""
    return subject.lower().replace(" ", "-") + "-" + to


def make_entry(issue: Issue, to: str, first_name: str) -> Entry:
    """One email, with every placeholder filled."""
    text = issue.body.replace("{{first_name}}", first_name)
    text = text.replace("{{company_address}}", COMPANY_ADDRESS)
    text = text.replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)
    subject = issue.subject or ""
    return Entry(to=to, subject=subject, text=text.strip(), idempotency_key=idempotency_key(subject, to))


def make_plan(issue: Issue, subscribers: list[Subscriber], run_date: date) -> Plan:
    """One entry per subscriber."""
    entries: list[Entry] = []
    for subscriber in subscribers:
        entries.append(make_entry(issue, subscriber.email, subscriber.first_name))
    return Plan(run_date=run_date, entries=entries)


def write_plan(issue: Issue, subscribers: list[Subscriber], run_date: date, path: str) -> bool:
    """Check the issue first. Only when it passes, write the plan to `path`. Returns whether it was written."""
    if len(check_issue(issue)) > 0:
        return False
    folder = os.path.dirname(path)
    if folder != "":
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(make_plan(issue, subscribers, run_date).model_dump_json(indent=2))
    return True


def read_plan(path: str) -> Plan:
    """JSON read from a file is outside data: it goes through the model too."""
    with open(path, encoding="utf-8") as file:
        return Plan.model_validate_json(file.read())
