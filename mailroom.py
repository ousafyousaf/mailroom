"""Mailroom: a command-line tool for Kettlebird Tea's Steep Club."""
import csv
import sys
from datetime import date, timedelta

GROUPS = ["tea-curious", "gift-buyers", "daily-drinkers"]
SUBJECT_MAX = 50
PREVIEW_MAX = 90


def read_subscribers(path):
    """Read the CSV file and return a list of rows (one dictionary per subscriber)."""
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def count_total(subscribers):
    return len(subscribers)


def count_by_group(subscribers):
    counts = {}
    for group in GROUPS:
        counts[group] = 0
    for subscriber in subscribers:
        group = subscriber["group"]
        counts[group] = counts.get(group, 0) + 1
    return counts


def count_joined_since(subscribers, run_date, days):
    """Count who joined in the last `days` days, up to and including the run date."""
    start = run_date - timedelta(days=days)
    count = 0
    for subscriber in subscribers:
        joined = date.fromisoformat(subscriber["joined_on"])
        if start <= joined <= run_date:
            count = count + 1
    return count


def next_send(run_date):
    """The first Monday of the month after the run date."""
    if run_date.month == 12:
        day = date(run_date.year + 1, 1, 1)
    else:
        day = date(run_date.year, run_date.month + 1, 1)
    while day.weekday() != 0:  # 0 is Monday
        day = day + timedelta(days=1)
    return day


def check_subject(issue_text):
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


def check_preview(issue_text):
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


def check_greeting(issue_text):
    """Rule 3: greet the reader with {{first_name}}."""
    if "{{first_name}}" not in issue_text:
        return ["Greeting with {{first_name}} is missing"]
    return []


def check_links(issue_text):
    """Rule 4: exactly one main link. A link is anything starting http:// or https://.
    {{unsubscribe_url}} is a placeholder, not a link."""
    links = issue_text.count("http://") + issue_text.count("https://")
    if links != 1:
        return [f"Expected exactly 1 link, found {links}"]
    return []


def check_footer(issue_text):
    """Rule 5: the last two lines are the footer."""
    lines = []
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


def check_issue(issue_text):
    """Check every rule in docs/email-rules.md. Returns all problems; empty when the issue is fine."""
    problems = []
    problems = problems + check_subject(issue_text)
    problems = problems + check_preview(issue_text)
    problems = problems + check_greeting(issue_text)
    problems = problems + check_links(issue_text)
    problems = problems + check_footer(issue_text)
    return problems


def run_check(path):
    with open(path, encoding="utf-8") as file:
        problems = check_issue(file.read())
    if len(problems) == 0:
        print("OK")
        sys.exit(0)
    for problem in problems:
        print(problem)
    sys.exit(1)


def print_subscribers(path, run_date, since_days):
    subscribers = read_subscribers(path)
    if since_days is None:
        print(f"Total: {count_total(subscribers)}")
        for group, count in count_by_group(subscribers).items():
            print(f"{group}: {count}")
    else:
        count = count_joined_since(subscribers, run_date, since_days)
        print(f"Joined in the last {since_days} days (up to {run_date}): {count}")


def option_value(name):
    """Return the text after an option like --run-date, or None if it is not given."""
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return None


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run mailroom.py subscribers [--since-days N] [--run-date YYYY-MM-DD] | next-send [--run-date YYYY-MM-DD] | check <issue file>")
        sys.exit(1)
    command = sys.argv[1]

    # The command line is the only place that reads today's date.
    run_date_text = option_value("--run-date")
    if run_date_text is None:
        run_date = date.today()
    else:
        run_date = date.fromisoformat(run_date_text)

    if command == "subscribers":
        since_days = option_value("--since-days")
        if since_days is not None:
            since_days = int(since_days)
        print_subscribers("data/subscribers.csv", run_date, since_days)
    elif command == "check":
        run_check(sys.argv[2])
    elif command == "next-send":
        print(f"Next send: {next_send(run_date)}")
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
