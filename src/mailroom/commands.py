"""The commands: read the command line and print. The only module that prints."""
import sys
from datetime import date

from mailroom.checks import check_issue
from mailroom.issue import read_issue
from mailroom.subscribers import check_rows, count_by_group, count_joined_since, count_total, next_send, read_subscribers


def run_check(path: str) -> None:
    problems = check_issue(read_issue(path))
    if len(problems) == 0:
        print("OK")
        sys.exit(0)
    for problem in problems:
        print(problem)
    sys.exit(1)


def print_subscribers(path: str, run_date: date, since_days: int | None) -> None:
    subscribers = read_subscribers(path)
    if since_days is None:
        print(f"Total: {count_total(subscribers)}")
        for group, count in count_by_group(subscribers).items():
            print(f"{group}: {count}")
    else:
        count = count_joined_since(subscribers, run_date, since_days)
        print(f"Joined in the last {since_days} days (up to {run_date}): {count}")


def run_import(path: str, run_date: date) -> None:
    accepted, rejected = check_rows(path, run_date)
    for subscriber in accepted:
        print(f"accepted: {subscriber.first_name} {subscriber.last_name}")
    for row in rejected:
        print(f"rejected: {row.first_name}: {row.reason}")


def option_value(name: str) -> str | None:
    """Return the text after an option like --run-date, or None if it is not given."""
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return None


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: uv run mailroom subscribers [--since-days N] [--run-date YYYY-MM-DD] | next-send [--run-date YYYY-MM-DD] | check <issue file> | import <csv file> [--run-date YYYY-MM-DD]")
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
    elif command == "import":
        run_import(sys.argv[2], run_date)
    elif command == "next-send":
        print(f"Next send: {next_send(run_date)}")
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
