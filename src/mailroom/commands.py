"""The commands: read the command line and print. The only module that prints."""
import asyncio
import sys
import time
from datetime import date

from mailroom.checks import check_issue
from mailroom.errors import DataFileError
from mailroom.guard import guard_problems
from mailroom.issue import read_issue
from mailroom.mailer import (
    SendFailed,
    SendRefused,
    check_guards,
    get_status,
    make_async_client,
    make_client,
    send_all_at_once,
    send_all_one_by_one,
    send_email,
    settings,
)
from mailroom.plan import make_entry, make_plan, write_plan
from mailroom.report import SentEmail, count_per_group, failures, read_sent, write_sent
from mailroom.subscribers import Problem, count_by_group, count_joined_since, count_total, next_send, read_subscribers

PLAN_PATH = "outbox/plan.json"
SENT_PATH = "outbox/sent.json"


def run_check(path: str) -> None:
    problems = check_issue(read_issue(path))
    if len(problems) == 0:
        print("OK")
        sys.exit(0)
    for problem in problems:
        print(problem)
    sys.exit(1)


def print_subscribers(path: str, run_date: date, since_days: int | None) -> None:
    subscribers, problems = read_subscribers(path)
    if since_days is None:
        print(f"Total: {count_total(subscribers)}")
        for group, count in count_by_group(subscribers).items():
            print(f"{group}: {count}")
    else:
        count = count_joined_since(subscribers, run_date, since_days)
        print(f"Joined in the last {since_days} days (up to {run_date}): {count}")
    exit_if_problems(problems)


def exit_if_problems(problems: list[Problem]) -> None:
    """Print every problem with its row, then exit with 1. Do nothing when there are none."""
    if len(problems) == 0:
        return
    print(f"{len(problems)} problems:")
    for problem in problems:
        print(f"  row {problem.row} ({problem.first_name}): {problem.reason}")
    sys.exit(1)


def run_import(path: str, run_date: date) -> None:
    good, problems = read_subscribers(path, run_date)
    for subscriber in good:
        print(f"accepted: {subscriber.first_name} {subscriber.last_name}")
    exit_if_problems(problems)


def run_dry_run(issue_path: str, run_date: date) -> None:
    issue = read_issue(issue_path)
    problems = check_issue(issue)
    if len(problems) > 0:
        print("The issue fails the check, so no plan was written:")
        for problem in problems:
            print(f"  {problem}")
        sys.exit(1)
    subscribers, data_problems = read_subscribers(subscribers_path(), run_date)
    exit_if_problems(data_problems)
    write_plan(issue, subscribers, run_date, PLAN_PATH)
    print(f"Dry run: {len(subscribers)} emails planned in {PLAN_PATH}. Nothing was sent.")


def run_send_one(issue_path: str, to: str, run_date: date) -> None:
    issue = read_issue(issue_path)
    problems = check_issue(issue)
    if len(problems) > 0:
        print("The issue fails the check, so nothing was sent.")
        sys.exit(1)
    url, key = settings()
    try:
        check_guards(url, to)
    except SendRefused as refused:
        print(refused)
        sys.exit(1)
    entry = make_entry(issue, to, "there")
    with make_client(url, key) as client:
        status, email_id = send_email(client, entry)
        print(f"Sent: status {status}, id {email_id}")
        print(f"Server says: {get_status(client, email_id)}")


def run_report(run_date: date) -> None:
    sent = read_sent(SENT_PATH)
    subscribers, _ = read_subscribers(subscribers_path(), run_date)
    for group, count in count_per_group(sent, subscribers).items():
        print(f"{group}: {count}")
    failed = failures(sent)
    if len(failed) == 0:
        print("No failures.")
        return
    print(f"{len(failed)} failures:")
    for email in failed:
        print(f"  {email.to}: {email.status}")
    sys.exit(1)


MAX_AT_ONCE = 5


def run_send(issue_path: str, run_date: date, latency: float, at_once: int | None) -> None:
    issue = read_issue(issue_path)
    if len(check_issue(issue)) > 0:
        print("The issue fails the check, so nothing was sent.")
        sys.exit(1)
    subscribers, problems = read_subscribers(subscribers_path(), run_date)
    exit_if_problems(problems)
    plan = make_plan(issue, subscribers, run_date)
    url, key = settings()
    try:
        for entry in plan.entries:
            check_guards(url, entry.to)
    except SendRefused as refused:
        print(refused)
        sys.exit(1)
    start = time.perf_counter()
    if at_once is None:
        with make_client(url, key) as client:
            results = send_all_one_by_one(client, plan.entries, latency)
        how = "one by one"
    else:
        limit = min(at_once, MAX_AT_ONCE)

        async def go() -> list[tuple[int, str]]:
            async with make_async_client(url, key) as client:
                return await send_all_at_once(client, plan.entries, latency, limit)

        results = asyncio.run(go())
        how = f"{limit} at a time"
    seconds = time.perf_counter() - start
    sent = [SentEmail(id=email_id, to=entry.to, status="sent") for entry, (_, email_id) in zip(plan.entries, results)]
    write_sent(SENT_PATH, sent)
    print(f"Sent {len(results)} emails {how} in {seconds:.1f} seconds. Written to {SENT_PATH}.")


def subscribers_path() -> str:
    """--subscribers <csv file>, or data/subscribers.csv."""
    return option_value("--subscribers") or "data/subscribers.csv"


def run_guard() -> None:
    """For a Claude Code hook: the tool call comes in as JSON on standard input.
    Exit 2 with the reason on standard error to block it, exit 0 to allow it."""
    problems = guard_problems(sys.stdin.read())
    if len(problems) == 0:
        sys.exit(0)
    for problem in problems:
        print(problem, file=sys.stderr)
    sys.exit(2)


def option_value(name: str) -> str | None:
    """Return the text after an option like --run-date, or None if it is not given."""
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return None


USAGE = """Usage: uv run mailroom <command> [options]

Commands:
  subscribers [--since-days N] [--run-date YYYY-MM-DD]   count subscribers (per group, or who joined recently)
  next-send [--run-date YYYY-MM-DD]                      the next send date (first Monday of next month)
  check <issue file>                                     check an issue against docs/email-rules.md
  import <csv file> [--run-date YYYY-MM-DD]              check new signups: accepted rows and every problem
  send <issue file> --dry-run [--run-date YYYY-MM-DD]    write outbox/plan.json, send nothing
  send <issue file> [--latency S] [--at-once N]          send to every subscriber (practice server only)
  send-one <issue file> --to <address>                   send one email (practice server only)
  status <email id>                                      ask the server about one email
  report [--run-date YYYY-MM-DD]                         how many each group got, and any failures
  guard                                                  for a Claude Code hook: read a tool call (JSON) on standard input,
                                                         exit 2 if any recipient breaks the rule, else 0

Commands that read subscribers also take --subscribers <csv file> (default data/subscribers.csv).
  --help                                                 show this help"""


def main() -> None:
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(1)
    command = sys.argv[1]
    if command in ["--help", "-h", "help"]:
        print(USAGE)
        sys.exit(0)

    # The command line is the only place that reads today's date.
    run_date_text = option_value("--run-date")
    if run_date_text is None:
        run_date = date.today()
    else:
        run_date = date.fromisoformat(run_date_text)

    try:
        run_command(command, run_date)
    except DataFileError as error:
        # A user's mistake: one plain sentence, no traceback.
        print(error)
        sys.exit(2)
    except SendFailed as failed:
        # The server said no, or is not there: say which, no traceback.
        print(failed)
        sys.exit(1)


def run_command(command: str, run_date: date) -> None:
    if command == "subscribers":
        since_days = option_value("--since-days")
        if since_days is not None:
            since_days = int(since_days)
        print_subscribers(subscribers_path(), run_date, since_days)
    elif command == "check":
        run_check(sys.argv[2])
    elif command == "import":
        run_import(sys.argv[2], run_date)
    elif command == "send" and "--dry-run" in sys.argv:
        run_dry_run(sys.argv[2], run_date)
    elif command == "send":
        latency = float(option_value("--latency") or "0")
        at_once_text = option_value("--at-once")
        at_once = None if at_once_text is None else int(at_once_text)
        run_send(sys.argv[2], run_date, latency, at_once)
    elif command == "send-one":
        to = option_value("--to") or "delivered@resend.dev"
        run_send_one(sys.argv[2], to, run_date)
    elif command == "status":
        url, key = settings()
        with make_client(url, key) as client:
            print(f"Server says: {get_status(client, sys.argv[2])}")
    elif command == "report":
        run_report(run_date)
    elif command == "guard":
        run_guard()
    elif command == "next-send":
        print(f"Next send: {next_send(run_date)}")
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
