from mailroom.issue import read_issue

ISSUE = read_issue("issues/issue-01.md")


def test_issue_01_has_one_link_to_the_steep_club() -> None:
    assert ISSUE.links == ["https://kettlebird.example/steep-club"]


def test_personalize_puts_the_first_name_in_and_leaves_unsubscribe_url() -> None:
    text = ISSUE.personalize("Ayesha")
    assert "Hi Ayesha," in text
    assert "{{first_name}}" not in text
    assert "{{unsubscribe_url}}" in text
