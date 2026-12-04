"""The checks: every rule in docs/email-rules.md. Each check returns a list of problems."""
from mailroom.issue import Issue

SUBJECT_MAX = 50
PREVIEW_MAX = 90


def check_subject(issue: Issue) -> list[str]:
    """Rule 1: the issue starts with a line 'Subject: ...' of 50 characters or fewer.
    Returns a list of problems; empty when the subject is fine."""
    subject = issue.subject
    if subject is None:
        return ["Subject line is missing"]
    if subject == "":
        return ["Subject is empty"]
    if len(subject) > SUBJECT_MAX:
        return [f"Subject is too long: {len(subject)} characters (max {SUBJECT_MAX})"]
    return []


def check_preview(issue: Issue) -> list[str]:
    """Rule 2: the second line is 'Preview: ...' of 90 characters or fewer."""
    preview = issue.preview
    if preview is None:
        return ["Preview line is missing"]
    if preview == "":
        return ["Preview is empty"]
    if len(preview) > PREVIEW_MAX:
        return [f"Preview is too long: {len(preview)} characters (max {PREVIEW_MAX})"]
    subject = issue.subject or ""
    if subject != "" and preview.lower() == subject.lower():
        return ["Preview repeats the subject"]
    return []


def check_greeting(issue: Issue) -> list[str]:
    """Rule 3: greet the reader with {{first_name}}."""
    if "{{first_name}}" not in issue.body:
        return ["Greeting with {{first_name}} is missing"]
    return []


def check_links(issue: Issue) -> list[str]:
    """Rule 4: exactly one main link. A link is anything starting http:// or https://.
    {{unsubscribe_url}} is a placeholder, not a link."""
    problems: list[str] = []
    count = len(issue.links)
    if count != 1:
        problems.append(f"Expected exactly 1 link, found {count}")
    for link in issue.links:
        if link.startswith("http://"):
            problems.append(f"Link must use https: {link}")
    return problems


def check_footer(issue: Issue) -> list[str]:
    """Rule 5: the last two lines are the footer."""
    lines: list[str] = []
    for line in issue.lines:
        if line.strip() != "":
            lines.append(line)
    if (
        len(lines) < 2
        or not lines[-2].startswith("You're getting this because")
        or "Unsubscribe: {{unsubscribe_url}}" not in lines[-1]
    ):
        return ["Footer is missing"]
    return []


def check_issue(issue: Issue) -> list[str]:
    """Check every rule in docs/email-rules.md. Returns all problems; empty when the issue is fine."""
    problems: list[str] = []
    problems = problems + check_subject(issue)
    problems = problems + check_preview(issue)
    problems = problems + check_greeting(issue)
    problems = problems + check_links(issue)
    problems = problems + check_footer(issue)
    return problems
