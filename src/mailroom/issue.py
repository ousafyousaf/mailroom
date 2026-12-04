"""The issue: one newsletter issue and what it knows about itself."""
from mailroom.errors import DataFileError


class Issue:
    def __init__(self, text: str) -> None:
        self.text = text
        self.lines = text.splitlines()

    def _line_value(self, number: int, label: str) -> str | None:
        """The text after 'label' on line `number`, or None when that line is not there."""
        if len(self.lines) <= number or not self.lines[number].startswith(label):
            return None
        return self.lines[number][len(label):].strip()

    @property
    def subject(self) -> str | None:
        return self._line_value(0, "Subject:")

    @property
    def preview(self) -> str | None:
        return self._line_value(1, "Preview:")

    @property
    def body(self) -> str:
        """Everything after the subject and preview lines."""
        return "\n".join(self.lines[2:])

    @property
    def links(self) -> list[str]:
        """Every link: a word starting with http:// or https://.
        {{unsubscribe_url}} is a placeholder, not a link."""
        found: list[str] = []
        for word in self.text.replace("(", " ").replace(")", " ").split():
            if word.startswith("http://") or word.startswith("https://"):
                found.append(word)
        return found

    def personalize(self, first_name: str) -> str:
        """The text with first_name where {{first_name}} was. Other placeholders stay."""
        return self.text.replace("{{first_name}}", first_name)


def read_issue(path: str) -> Issue:
    try:
        file = open(path, encoding="utf-8")
    except FileNotFoundError:
        raise DataFileError(f"There is no file called {path}.")
    with file:
        return Issue(file.read())
