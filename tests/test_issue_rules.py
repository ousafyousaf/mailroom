from mailroom.checks import check_issue
from mailroom.issue import Issue

with open("issues/issue-01.md", encoding="utf-8") as file:
    GOOD = file.read()

PREVIEW_LINE = GOOD.splitlines()[1]
FOOTER = (
    "You're getting this because you joined the Kettlebird Tea waitlist.\n"
    "Kettlebird Tea, {{company_address}} · Unsubscribe: {{unsubscribe_url}}\n"
)

# My first predictions: every case "ok". After seeing the results, I (the human) chose on
# 2026-12-02 to follow docs/email-rules.md for the last four cases.


def test_issue_01_is_ok() -> None:
    assert check_issue(Issue(GOOD)) == []


def test_preview_of_91_characters_is_one_problem() -> None:
    preview = "Preview: " + "a" * 91
    problems = check_issue(Issue(GOOD.replace(PREVIEW_LINE, preview)))
    assert len(problems) == 1
    assert "Preview is too long" in problems[0]


def test_no_first_name_is_one_problem() -> None:
    problems = check_issue(Issue(GOOD.replace("{{first_name}}", "there")))
    assert len(problems) == 1
    assert "first_name" in problems[0]


# Human's decision 2026-12-04 (Step 24): an http:// link is a problem of its own, so this changed from 1 to 2.
def test_two_links_one_of_them_http_is_two_problems() -> None:
    extra = "\nOr read about it: http://kettlebird.example/about\n"
    text = GOOD.replace("Steep well,", extra + "\nSteep well,")
    problems = check_issue(Issue(text))
    assert len(problems) == 2
    assert "link" in problems[0]
    assert "https" in problems[1]


def test_no_footer_and_no_greeting_is_two_problems() -> None:
    text = GOOD.replace(FOOTER, "").replace("Hi {{first_name}},", "Hello,")
    problems = check_issue(Issue(text))
    assert len(problems) == 2
    assert "first_name" in problems[0]
    assert "Footer" in problems[1]


# Step 20: the preview must not repeat the subject. My prediction was "I DONT KNOW"; answers from the lab's prompt.
def test_a_preview_that_repeats_the_subject_is_one_problem() -> None:
    subject = GOOD.splitlines()[0][len("Subject: "):]
    problems = check_issue(Issue(GOOD.replace(PREVIEW_LINE, f"Preview: {subject}")))
    assert len(problems) == 1
    assert "repeats the subject" in problems[0]


def test_a_preview_that_repeats_the_subject_in_other_capitals_is_one_problem() -> None:
    subject = GOOD.splitlines()[0][len("Subject: "):]
    problems = check_issue(Issue(GOOD.replace(PREVIEW_LINE, f"Preview: {subject.upper()}")))
    assert len(problems) == 1


# Step 24: links must use https. My prediction was "pata nahi"; answers from the lab's prompt.
def test_a_single_http_link_is_one_problem() -> None:
    text = GOOD.replace("https://kettlebird.example/steep-club", "http://kettlebird.example/steep-club")
    problems = check_issue(Issue(text))
    assert len(problems) == 1
    assert "https" in problems[0]
