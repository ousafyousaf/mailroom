"""Mailroom: a command-line tool for Kettlebird Tea's Steep Club."""
import csv
import sys

GROUPS = ["tea-curious", "gift-buyers", "daily-drinkers"]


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


def print_subscribers(path):
    subscribers = read_subscribers(path)
    print(f"Total: {count_total(subscribers)}")
    for group, count in count_by_group(subscribers).items():
        print(f"{group}: {count}")


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run mailroom.py subscribers")
        sys.exit(1)
    command = sys.argv[1]
    if command == "subscribers":
        print_subscribers("data/subscribers.csv")
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
