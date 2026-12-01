from mailroom import check_subject

REST = "Preview: Your monthly tea box.\n\nHi {{first_name}},\n"


def issue_with_subject(subject):
    return f"Subject: {subject}\n{REST}"


# My answers: every one of these is OK (no problems).


def test_short_subject_is_ok():
    assert check_subject(issue_with_subject("The Steep Club opens Monday")) == []


def test_subject_of_exactly_50_characters_is_ok():
    assert check_subject(issue_with_subject("Your Steep Club box ships on Monday with new teas.")) == []


def test_subject_of_51_characters_is_ok():
    assert check_subject(issue_with_subject("Your Steep Club box ships on Monday with fresh teas")) == []


def test_empty_subject_is_ok():
    assert check_subject(issue_with_subject("")) == []


def test_subject_of_only_spaces_is_ok():
    assert check_subject(issue_with_subject("      ")) == []


def test_issue_with_no_subject_line_is_ok():
    assert check_subject(REST) == []
