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


def make_client(url: str, key: str, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    return httpx.Client(base_url=url, headers={"Authorization": f"Bearer {key}"}, transport=transport)


def send_email(client: httpx.Client, entry: Entry) -> tuple[int, str]:
    """POST /emails. Returns the status code and the email's id."""
    body = {"from": SENDER, "to": entry.to, "subject": entry.subject, "text": entry.text}
    response = client.post("/emails", json=body)
    response.raise_for_status()
    return response.status_code, response.json()["id"]


def get_status(client: httpx.Client, email_id: str) -> str:
    """GET /emails/{id} and return its status, like 'delivered'."""
    response = client.get(f"/emails/{email_id}")
    response.raise_for_status()
    return response.json()["status"]
