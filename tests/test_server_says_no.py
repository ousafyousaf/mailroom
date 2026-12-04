from collections.abc import Callable

import httpx
import pytest

from mailroom.mailer import SendFailed, get_status, make_client, send_email
from mailroom.plan import Entry

# My prediction was "500". The real server answers are in lab-logs/step-16-mistake.txt.
ENTRY = Entry(to="delivered@resend.dev", subject="", text="Hi")
CALLS: list[httpx.Request] = []


def answer_422(request: httpx.Request) -> httpx.Response:
    CALLS.append(request)
    return httpx.Response(
        422, json={"statusCode": 422, "name": "validation_error", "message": "Missing required field: subject"}
    )


def answer_404(request: httpx.Request) -> httpx.Response:
    return httpx.Response(404, json={"statusCode": 404, "name": "not_found", "message": "Email not found"})


def no_connection(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("connection refused", request=request)


def client_for(handler: Callable[[httpx.Request], httpx.Response]) -> httpx.Client:
    return make_client("http://localhost:4000", "re_practice", httpx.MockTransport(handler))


def test_a_422_shows_the_servers_message_and_is_never_retried() -> None:
    CALLS.clear()
    with pytest.raises(SendFailed, match="Missing required field: subject"):
        send_email(client_for(answer_422), ENTRY)
    assert len(CALLS) == 1


def test_a_404_says_the_id_is_unknown() -> None:
    with pytest.raises(SendFailed, match="unknown"):
        get_status(client_for(answer_404), "does-not-exist")


def test_no_connection_says_the_practice_server_is_not_running_and_how_to_start_it() -> None:
    with pytest.raises(SendFailed, match="not running") as caught:
        send_email(client_for(no_connection), ENTRY)
    assert "npx emulate" in str(caught.value)
