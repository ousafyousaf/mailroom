from mailroom.checks import check_subject
from mailroom.issue import Issue

EMOJI_SUBJECT = "👍🏽 Thanks for joining"

# Decision: a character is what Python's len() counts.
# My first prediction for len() was 25; changed to 21 by my decision after seeing len().


def test_emoji_subject_length_is_what_len_counts() -> None:
    assert len(EMOJI_SUBJECT) == 21


def test_emoji_subject_over_50_by_len_is_too_long() -> None:
    # A reader sees 50 characters here, but len() counts 51 (the skin-tone emoji is 2).
    subject = "👍🏽 " + "a" * 48
    problems = check_subject(Issue(f"Subject: {subject}\n"))
    assert len(problems) == 1
    assert "too long" in problems[0]
