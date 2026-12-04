"""The guard: read a Claude Code hook's tool call and check every recipient with Mailroom's one rule."""
from pydantic import BaseModel, ValidationError

from mailroom.mailer import recipient_allowed

PREFIX = "mcp__resend__"
CHECKED_TOOLS = ["send-email", "send-batch-emails"]
FIELDS = ["to", "cc", "bcc"]


class HookCall(BaseModel):
    """The part of the hook's JSON the guard needs: which tool, and what it was given."""

    tool_name: str
    tool_input: dict[str, object] = {}


def addresses(value: object) -> list[str]:
    """Every address in a to/cc/bcc value: a text, a list, or 'Name <a@b.c>'."""
    if isinstance(value, list):
        found: list[str] = []
        for item in value:
            found = found + addresses(item)
        return found
    if not isinstance(value, str):
        return []
    found = []
    for part in value.split(","):
        part = part.strip()
        if "<" in part and part.endswith(">"):
            part = part[part.index("<") + 1 : -1]
        if part != "":
            found.append(part.lower())
    return found


def guard_problems(raw_json: str) -> list[str]:
    """Empty when the call may go ahead. Otherwise, why it must not. Unreadable input is refused."""
    try:
        call = HookCall.model_validate_json(raw_json)
    except ValidationError:
        return ["Could not read the tool call, so it is refused to be safe."]
    tool = call.tool_name.removeprefix(PREFIX)
    if tool not in CHECKED_TOOLS:
        return []
    emails: list[object] = [call.tool_input]
    batch = call.tool_input.get("emails")
    if tool == "send-batch-emails" and isinstance(batch, list):
        emails = list(batch)
    recipients: list[str] = []
    for email in emails:
        if isinstance(email, dict):
            for field in FIELDS:
                recipients = recipients + addresses(email.get(field))
    if len(recipients) == 0:
        return ["No recipient address found in the call."]
    problems: list[str] = []
    for address in recipients:
        if not recipient_allowed(address):
            problems.append(f"{address} is not at @example.com or @resend.dev, so Mailroom refuses it.")
    return problems
