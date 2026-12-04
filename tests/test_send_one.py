import json

import httpx
import pytest

from mailroom.mailer import SendRefused, check_guards, get_status, make_client, send_email
from mailroom.plan import Entry

ENTRY = Entry(to="delivered@resend.dev", subject="The Steep Club opens Monday", text="Hi Ayesha,")
SEEN: list[httpx.Request] = []


def fake_server(request: httpx.Request) -> httpx.Response:
    SEEN.append(request)
    if request.method == "POST":
        return httpx.Response(200, json={"id": "abc-123"})
    return httpx.Response(200, json={"id": "abc-123", "status": "delivered"})


def client() -> httpx.Client:
    return make_client("http://localhost:4000", "re_practice", httpx.MockTransport(fake_server))


def test_send_posts_to_emails_with_bearer_key_and_body() -> None:
    SEEN.clear()
    status, email_id = send_email(client(), ENTRY)
    assert (status, email_id) == (200, "abc-123")
    request = SEEN[0]
    assert request.method == "POST"
    assert request.url.path == "/emails"
    assert request.headers["Authorization"] == "Bearer re_practice"
    body = json.loads(request.content)
    assert body == {
        "from": "onboarding@resend.dev",
        "to": "delivered@resend.dev",
        "subject": "The Steep Club opens Monday",
        "text": "Hi Ayesha,",
    }


def test_get_status_reads_the_email_back() -> None:
    assert get_status(client(), "abc-123") == "delivered"


def test_a_gmail_recipient_is_refused() -> None:
    with pytest.raises(SendRefused):
        check_guards("http://localhost:4000", "sara.ali@gmail.com")


def test_the_real_service_is_refused() -> None:
    with pytest.raises(SendRefused):
        check_guards("https://api.resend.com", "delivered@resend.dev")


def test_localhost_and_allowed_recipients_pass() -> None:
    check_guards("http://localhost:4000", "delivered@resend.dev")
    check_guards("http://localhost:4000", "ayesha.khan@example.com")
