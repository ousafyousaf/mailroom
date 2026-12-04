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


def test_two_links_one_of_them_http_is_one_problem() -> None:
    extra = "\nOr read about it: http://kettlebird.example/about\n"
    text = GOOD.replace("Steep well,", extra + "\nSteep well,")
    problems = check_issue(Issue(text))
    assert len(problems) == 1
    assert "link" in problems[0]


def test_no_footer_and_no_greeting_is_two_problems() -> None:
    text = GOOD.replace(FOOTER, "").replace("Hi {{first_name}},", "Hello,")
    problems = check_issue(Issue(text))
    assert len(problems) == 2
    assert "first_name" in problems[0]
    assert "Footer" in problems[1]
