# My expected answers, written before the code.
from mailroom import read_subscribers, count_total, count_by_group

subscribers = read_subscribers("data/subscribers.csv")

assert count_total(subscribers) == 24
groups = count_by_group(subscribers)
assert groups["tea-curious"] == 8
assert groups["gift-buyers"] == 8
assert groups["daily-drinkers"] == 8

print("All checks passed")
