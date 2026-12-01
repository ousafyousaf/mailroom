from mailroom import check_issue

with open("issues/issue-01.md", encoding="utf-8") as file:
    GOOD = file.read()

PREVIEW_LINE = GOOD.splitlines()[1]
FOOTER = (
    "You're getting this because you joined the Kettlebird Tea waitlist.\n"
    "Kettlebird Tea, {{company_address}} · Unsubscribe: {{unsubscribe_url}}\n"
)

# My answers (predictions for Step 6): every case is "ok", no problems.


def test_issue_01_is_ok():
    assert check_issue(GOOD) == []


def test_preview_of_91_characters_is_ok():
    preview = "Preview: " + "a" * 91
    assert check_issue(GOOD.replace(PREVIEW_LINE, preview)) == []


def test_no_first_name_is_ok():
    assert check_issue(GOOD.replace("{{first_name}}", "there")) == []


def test_two_links_is_ok():
    extra = "\nOr read about it: http://kettlebird.example/about\n"
    text = GOOD.replace("Steep well,", extra + "\nSteep well,")
    assert check_issue(text) == []


def test_no_footer_and_no_greeting_is_ok():
    text = GOOD.replace(FOOTER, "").replace("Hi {{first_name}},", "Hello,")
    assert check_issue(text) == []
