"""The mailer: talk to the mail server's REST API. Only ever the practice server on localhost."""
import os
from urllib.parse import urlparse

import httpx

from mailroom.plan import Entry

SENDER = "onboarding@resend.dev"
ALLOWED_DOMAINS = ["@example.com", "@resend.dev"]


class SendRefused(Exception):
    """A guard said no, before any request was made."""


def settings() -> tuple[str, str]:
    """The server's address and the key come from the environment, never from the code."""
    url = os.environ.get("RESEND_API_URL", "http://localhost:4000")
    key = os.environ.get("RESEND_API_KEY", "re_practice")
    return url, key


def check_guards(url: str, to: str) -> None:
    """Guard 1: only localhost. Guard 2: only made-up recipients."""
    host = urlparse(url).hostname
    if host not in ["localhost", "127.0.0.1"]:
        raise SendRefused(f"Refused: {url} is not localhost. Mailroom only sends to the practice server.")
    if not any(to.endswith(domain) for domain in ALLOWED_DOMAINS):
        raise SendRefused(f"Refused: {to} is not at @example.com or @resend.dev.")


class SendFailed(Exception):
    """The server said no, or could not be reached. The message says which, in plain words."""


START_SERVER = "npx emulate@0.12.3 start --service resend"


def make_client(url: str, key: str, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    return httpx.Client(base_url=url, headers={"Authorization": f"Bearer {key}"}, transport=transport)


def server_message(response: httpx.Response) -> str:
    """The error body has statusCode, name and message. We show the message."""
    try:
        return str(response.json()["message"])
    except (ValueError, KeyError):
        return response.text


def request(client: httpx.Client, method: str, path: str, body: dict[str, str] | None = None) -> httpx.Response:
    """Make one request and handle each answer on purpose. Nothing here is retried."""
    try:
        response = client.request(method, path, json=body)
    except httpx.ConnectError:
        raise SendFailed(f"The practice server is not running at {client.base_url}. Start it with: {START_SERVER}")
    if response.status_code == 404:
        raise SendFailed(f"The server says this id is unknown: {server_message(response)}")
    if response.status_code == 422:
        raise SendFailed(f"The server refused the email: {server_message(response)}")
    if response.status_code >= 400:
        raise SendFailed(f"The server answered {response.status_code}: {server_message(response)}")
    return response


def send_email(client: httpx.Client, entry: Entry) -> tuple[int, str]:
    """POST /emails. Returns the status code and the email's id."""
    body = {"from": SENDER, "to": entry.to, "subject": entry.subject, "text": entry.text}
    response = request(client, "POST", "/emails", body)
    return response.status_code, response.json()["id"]


def get_status(client: httpx.Client, email_id: str) -> str:
    """GET /emails/{id} and return its status, like 'delivered'."""
    response = request(client, "GET", f"/emails/{email_id}")
    return response.json()["status"]
