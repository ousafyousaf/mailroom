"""The issue: read an issue file."""


def read_issue(path: str) -> str:
    """Return the full text of an issue file."""
    with open(path, encoding="utf-8") as file:
        return file.read()
