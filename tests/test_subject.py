from mailroom.checks import check_subject
from mailroom.issue import Issue

REST = "Preview: Your monthly tea box.\n\nHi {{first_name}},\n"


def issue_with_subject(subject: str) -> Issue:
    return Issue(f"Subject: {subject}\n{REST}")


# My first predictions were all OK. After seeing the results and reading docs/email-rules.md,
# I (the human) changed the last four on 2026-12-02 to follow rule 1.


def test_short_subject_is_ok() -> None:
    assert check_subject(issue_with_subject("The Steep Club opens Monday")) == []


def test_subject_of_exactly_50_characters_is_ok() -> None:
    assert check_subject(issue_with_subject("Your Steep Club box ships on Monday with new teas.")) == []


def test_subject_of_51_characters_is_too_long() -> None:
    problems = check_subject(issue_with_subject("Your Steep Club box ships on Monday with fresh teas"))
    assert len(problems) == 1
    assert "too long" in problems[0]


def test_empty_subject_is_empty() -> None:
    problems = check_subject(issue_with_subject(""))
    assert len(problems) == 1
    assert "empty" in problems[0]


def test_subject_of_only_spaces_is_empty() -> None:
    problems = check_subject(issue_with_subject("      "))
    assert len(problems) == 1
    assert "empty" in problems[0]


def test_issue_with_no_subject_line_is_missing() -> None:
    problems = check_subject(Issue(REST))
    assert len(problems) == 1
    assert "missing" in problems[0]
