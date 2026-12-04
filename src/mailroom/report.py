"""The report: what was sent, how many each group got, and what failed."""
import os

from pydantic import BaseModel

from mailroom.subscribers import GROUPS, Subscriber


class SentEmail(BaseModel):
    id: str
    to: str
    status: str  # "sent", or "failed: <reason>"


class SentLog(BaseModel):
    emails: list[SentEmail]


def write_sent(path: str, emails: list[SentEmail]) -> None:
    folder = os.path.dirname(path)
    if folder != "":
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(SentLog(emails=emails).model_dump_json(indent=2))


def read_sent(path: str) -> list[SentEmail]:
    """JSON read from a file is outside data: it goes through the model."""
    with open(path, encoding="utf-8") as file:
        return SentLog.model_validate_json(file.read()).emails


def count_per_group(sent: list[SentEmail], subscribers: list[Subscriber]) -> dict[str, int]:
    """How many emails each group got. Only emails that were really sent count."""
    group_of: dict[str, str] = {}
    for subscriber in subscribers:
        group_of[subscriber.email] = subscriber.group
    counts: dict[str, int] = {}
    for group in GROUPS:
        counts[group] = 0
    for email in sent:
        if email.status == "sent" and email.to in group_of:
            group = group_of[email.to]
            counts[group] = counts[group] + 1
    return counts


def failures(sent: list[SentEmail]) -> list[SentEmail]:
    return [email for email in sent if email.status != "sent"]
