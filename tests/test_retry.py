from collections.abc import Callable

import httpx
import pytest

from mailroom import mailer
from mailroom.issue import read_issue
from mailroom.mailer import SendFailed, make_client, send_email
from mailroom.plan import Entry, make_entry

# My prediction was "RETRY IN 30 SECONDS". Reading the SDK showed: timeout 30 seconds, no retry at all.
ENTRY = Entry(to="delivered@resend.dev", subject="Hi", text="Hi", idempotency_key="hi-delivered@resend.dev")
WAITS: list[float] = []


@pytest.fixture(autouse=True)
def no_real_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    WAITS.clear()
    monkeypatch.setattr(mailer, "wait", WAITS.append)


def server_answering(codes: list[int | str]) -> tuple[Callable[[httpx.Request], httpx.Response], list[httpx.Request]]:
    """A fake server that gives these answers in turn. 'down' means no connection."""
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        code = codes[len(calls) - 1]
        if code == "down":
            raise httpx.ConnectError("refused", request=request)
        assert isinstance(code, int)
        return httpx.Response(code, json={"id": "abc", "message": f"answer {code}"})

    return handler, calls


def client_for(handler: Callable[[httpx.Request], httpx.Response]) -> httpx.Client:
    return make_client("http://localhost:4000", "re_practice", httpx.MockTransport(handler))


def test_a_5xx_is_retried_with_growing_waits() -> None:
    handler, calls = server_answering([503, 500, 200])
    assert send_email(client_for(handler), ENTRY) == (200, "abc")
    assert len(calls) == 3
    assert WAITS[0] < WAITS[1]


def test_at_most_3_tries() -> None:
    handler, calls = server_answering([503, 503, 503, 200])
    with pytest.raises(SendFailed):
        send_email(client_for(handler), ENTRY)
    assert len(calls) == 3


def test_a_429_and_no_connection_are_retried() -> None:
    handler, calls = server_answering([429, "down", 200])
    assert send_email(client_for(handler), ENTRY) == (200, "abc")
    assert len(calls) == 3


def test_a_4xx_is_never_retried() -> None:
    handler, calls = server_answering([422, 200])
    with pytest.raises(SendFailed):
        send_email(client_for(handler), ENTRY)
    assert len(calls) == 1


def test_every_send_has_an_idempotency_key() -> None:
    handler, calls = server_answering([200])
    send_email(client_for(handler), ENTRY)
    assert calls[0].headers["Idempotency-Key"] == "hi-delivered@resend.dev"


def test_the_key_is_made_from_the_issue_and_the_recipient() -> None:
    issue = read_issue("issues/issue-01.md")
    one = make_entry(issue, "a@example.com", "A")
    again = make_entry(issue, "a@example.com", "A")
    other = make_entry(issue, "b@example.com", "B")
    assert one.idempotency_key == again.idempotency_key
    assert one.idempotency_key != other.idempotency_key


def test_sends_at_once_are_retried_too() -> None:
    import asyncio

    from mailroom.mailer import make_async_client, send_all_at_once

    calls: list[httpx.Request] = []

    async def flaky(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(503, json={"message": "busy"})
        return httpx.Response(200, json={"id": "abc"})

    async def go() -> list[tuple[int, str]]:
        async with make_async_client("http://localhost:4000", "re_practice", httpx.MockTransport(flaky)) as client:
            return await send_all_at_once(client, [ENTRY], latency=0, at_once=5)

    assert asyncio.run(go()) == [(200, "abc")]
    assert len(calls) == 2
