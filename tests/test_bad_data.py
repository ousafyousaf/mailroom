import subprocess
from datetime import date

import pytest

from mailroom.errors import DataFileError
from mailroom.subscribers import read_subscribers

# My prediction was "pata nahi" (I don't know). These answers come from the lab's prompt.
RUN_DATE = date(2026, 11, 20)


def test_new_signups_gives_2_good_subscribers_and_6_problems() -> None:
    good, problems = read_subscribers("data/new-signups.csv", RUN_DATE)
    assert len(good) == 2
    assert len(problems) == 6


def test_each_problem_has_its_row_and_field() -> None:
    _, problems = read_subscribers("data/new-signups.csv", RUN_DATE)
    first = problems[0]
    assert first.row == 3  # Omar: line 1 is the header, Maria is line 2
    assert first.field == "email"


def test_no_file_stops_everything() -> None:
    with pytest.raises(DataFileError):
        read_subscribers("data/no-such-file.csv", RUN_DATE)


def test_wrong_columns_stops_everything(tmp_path: object) -> None:
    path = f"{tmp_path}/wrong.csv"
    with open(path, "w", encoding="utf-8") as file:
        file.write("name,mail\nMaria,maria@example.com\n")
    with pytest.raises(DataFileError):
        read_subscribers(path, RUN_DATE)


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["uv", "run", "mailroom", *args], capture_output=True, text=True, encoding="utf-8")


def test_import_prints_every_problem_and_exits_with_1() -> None:
    result = run("import", "data/new-signups.csv", "--run-date", "2026-11-20")
    assert result.returncode == 1
    assert result.stdout.count("row ") == 6


def test_a_missing_file_is_one_sentence_no_traceback_exit_2() -> None:
    result = run("import", "data/no-such-file.csv", "--run-date", "2026-11-20")
    assert result.returncode == 2
    assert "Traceback" not in result.stdout + result.stderr
    assert len(result.stdout.strip().splitlines()) == 1


def test_help_prints_the_commands_and_exits_with_0() -> None:
    result = run("--help")
    assert result.returncode == 0
    assert "Usage" in result.stdout
    assert "report" in result.stdout
