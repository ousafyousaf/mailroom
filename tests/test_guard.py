import json
import subprocess

from mailroom.guard import guard_problems

# My prediction was "pata nahi". These answers come from the lab's prompt.


def call(tool: str, tool_input: dict[str, object]) -> str:
    return json.dumps({"tool_name": f"mcp__resend__{tool}", "tool_input": tool_input})


def test_a_gmail_recipient_is_refused_with_a_reason() -> None:
    problems = guard_problems(call("send-email", {"to": "sara.ali@gmail.com", "subject": "Hi"}))
    assert len(problems) == 1
    assert "sara.ali@gmail.com" in problems[0]


def test_a_practice_address_is_allowed() -> None:
    assert guard_problems(call("send-email", {"to": "delivered@resend.dev"})) == []


def test_another_tool_is_allowed() -> None:
    assert guard_problems(call("list-emails", {})) == []


def test_cc_bcc_lists_and_names_are_all_checked() -> None:
    tool_input: dict[str, object] = {
        "to": ["Ayesha <ayesha.khan@example.com>"],
        "cc": "delivered@resend.dev",
        "bcc": ["boss@company.com"],
    }
    problems = guard_problems(call("send-email", tool_input))
    assert len(problems) == 1
    assert "boss@company.com" in problems[0]


def test_every_email_in_a_batch_is_checked() -> None:
    batch: dict[str, object] = {"emails": [{"to": "delivered@resend.dev"}, {"to": "x@gmail.com"}]}
    problems = guard_problems(call("send-batch-emails", batch))
    assert len(problems) == 1
    assert "x@gmail.com" in problems[0]


def test_unreadable_input_is_refused() -> None:
    assert len(guard_problems("this is not json")) == 1


def guard(stdin: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["uv", "run", "mailroom", "guard"], input=stdin, capture_output=True, text=True, encoding="utf-8"
    )


def test_the_command_exits_2_with_the_reason_on_standard_error() -> None:
    result = guard(call("send-email", {"to": "sara.ali@gmail.com"}))
    assert result.returncode == 2
    assert "sara.ali@gmail.com" in result.stderr


def test_the_command_exits_0_for_a_practice_address() -> None:
    assert guard(call("send-email", {"to": "delivered@resend.dev"})).returncode == 0
