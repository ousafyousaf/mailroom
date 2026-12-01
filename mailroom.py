"""Mailroom: a command-line tool for Kettlebird Tea's Steep Club."""
import csv
import sys
from datetime import date, timedelta

GROUPS = ["tea-curious", "gift-buyers", "daily-drinkers"]
SUBJECT_MAX = 50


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
        print("Usage: uv run mailroom.py subscribers [--since-days N] [--run-date YYYY-MM-DD] | next-send [--run-date YYYY-MM-DD]")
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
    elif command == "next-send":
        print(f"Next send: {next_send(run_date)}")
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
