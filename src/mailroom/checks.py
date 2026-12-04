"""The checks: every rule in docs/email-rules.md. Each check returns a list of problems."""

SUBJECT_MAX = 50
PREVIEW_MAX = 90


def check_subject(issue_text: str) -> list[str]:
    """Rule 1: the issue starts with a line 'Subject: ...' of 50 characters or fewer.
    Returns a list of problems; empty when the subject is fine."""
    lines = issue_text.splitlines()
    if len(lines) == 0 or not lines[0].startswith("Subject:"):
        return ["Subject line is missing"]
    subject = lines[0][len("Subject:"):].strip()
    if subject == "":
        return ["Subject is empty"]
    if len(subject) > SUBJECT_MAX:
        return [f"Subject is too long: {len(subject)} characters (max {SUBJECT_MAX})"]
    return []


def check_preview(issue_text: str) -> list[str]:
    """Rule 2: the second line is 'Preview: ...' of 90 characters or fewer."""
    lines = issue_text.splitlines()
    if len(lines) < 2 or not lines[1].startswith("Preview:"):
        return ["Preview line is missing"]
    preview = lines[1][len("Preview:"):].strip()
    if preview == "":
        return ["Preview is empty"]
    if len(preview) > PREVIEW_MAX:
        return [f"Preview is too long: {len(preview)} characters (max {PREVIEW_MAX})"]
    return []


def check_greeting(issue_text: str) -> list[str]:
    """Rule 3: greet the reader with {{first_name}}."""
    if "{{first_name}}" not in issue_text:
        return ["Greeting with {{first_name}} is missing"]
    return []


def check_links(issue_text: str) -> list[str]:
    """Rule 4: exactly one main link. A link is anything starting http:// or https://.
    {{unsubscribe_url}} is a placeholder, not a link."""
    links = issue_text.count("http://") + issue_text.count("https://")
    if links != 1:
        return [f"Expected exactly 1 link, found {links}"]
    return []


def check_footer(issue_text: str) -> list[str]:
    """Rule 5: the last two lines are the footer."""
    lines: list[str] = []
    for line in issue_text.splitlines():
        if line.strip() != "":
            lines.append(line)
    if (
        len(lines) < 2
        or not lines[-2].startswith("You're getting this because")
        or "Unsubscribe: {{unsubscribe_url}}" not in lines[-1]
    ):
        return ["Footer is missing"]
    return []


def check_issue(issue_text: str) -> list[str]:
    """Check every rule in docs/email-rules.md. Returns all problems; empty when the issue is fine."""
    problems: list[str] = []
    problems = problems + check_subject(issue_text)
    problems = problems + check_preview(issue_text)
    problems = problems + check_greeting(issue_text)
    problems = problems + check_links(issue_text)
    problems = problems + check_footer(issue_text)
    return problems
