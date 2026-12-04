"""The mailer: talk to the mail server's REST API. Only ever the practice server on localhost."""
import asyncio
import os
import time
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
    return checked(response)


def checked(response: httpx.Response) -> httpx.Response:
    """Turn each error status into a plain SendFailed. A good answer passes through."""
    if response.status_code == 404:
        raise SendFailed(f"The server says this id is unknown: {server_message(response)}")
    if response.status_code == 422:
        raise SendFailed(f"The server refused the email: {server_message(response)}")
    if response.status_code >= 400:
        raise SendFailed(f"The server answered {response.status_code}: {server_message(response)}")
    return response


def send_email(client: httpx.Client, entry: Entry) -> tuple[int, str]:
    """POST /emails. Returns the status code and the email's id."""
    response = request(client, "POST", "/emails", email_body(entry))
    return response.status_code, response.json()["id"]


def get_status(client: httpx.Client, email_id: str) -> str:
    """GET /emails/{id} and return its status, like 'delivered'."""
    response = request(client, "GET", f"/emails/{email_id}")
    return response.json()["status"]


def email_body(entry: Entry) -> dict[str, str]:
    return {"from": SENDER, "to": entry.to, "subject": entry.subject, "text": entry.text}


def send_all_one_by_one(client: httpx.Client, entries: list[Entry], latency: float) -> list[tuple[int, str]]:
    """Send every entry in turn, waiting `latency` seconds before each request."""
    results: list[tuple[int, str]] = []
    for entry in entries:
        time.sleep(latency)
        results.append(send_email(client, entry))
    return results


def make_async_client(url: str, key: str, transport: httpx.AsyncBaseTransport | None = None) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=url, headers={"Authorization": f"Bearer {key}"}, transport=transport)


async def send_email_async(client: httpx.AsyncClient, entry: Entry, latency: float) -> tuple[int, str]:
    """Wait `latency` seconds, then POST /emails. While one waits, the others can run."""
    await asyncio.sleep(latency)
    try:
        response = await client.post("/emails", json=email_body(entry))
    except httpx.ConnectError:
        raise SendFailed(f"The practice server is not running at {client.base_url}. Start it with: {START_SERVER}")
    response = checked(response)
    return response.status_code, response.json()["id"]


async def send_all_at_once(
    client: httpx.AsyncClient, entries: list[Entry], latency: float, at_once: int
) -> list[tuple[int, str]]:
    """Send every entry, at most `at_once` at the same time. Results come back in the plan's order."""
    limit = asyncio.Semaphore(at_once)

    async def send_with_limit(entry: Entry) -> tuple[int, str]:
        async with limit:
            return await send_email_async(client, entry, latency)

    return await asyncio.gather(*[send_with_limit(entry) for entry in entries])
