# My expected answers, written before the code.
from mailroom import read_subscribers, count_total, count_by_group

subscribers = read_subscribers("data/subscribers.csv")

assert count_total(subscribers) == 24
groups = count_by_group(subscribers)
assert groups["tea-curious"] == 8
assert groups["gift-buyers"] == 8
assert groups["daily-drinkers"] == 8

print("All checks passed")

# Step 2: dates. My expected answers.
from datetime import date
from mailroom import count_joined_since, next_send

run_date = date(2026, 11, 20)
assert count_joined_since(subscribers, run_date, 30) == 24
one_person = [{"joined_on": "2026-10-21"}]
assert count_joined_since(one_person, run_date, 30) == 1
assert next_send(date(2026, 11, 20)) == date(2026, 12, 7)
assert next_send(date(2026, 12, 7)) == date(2027, 1, 4)

print("Date checks passed")
