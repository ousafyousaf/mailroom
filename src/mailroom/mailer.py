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


def recipient_allowed(address: str) -> bool:
    """The one recipient rule: only made-up addresses at @example.com or @resend.dev."""
    return any(address.lower().endswith(domain) for domain in ALLOWED_DOMAINS)


def check_guards(url: str, to: str) -> None:
    """Guard 1: only localhost. Guard 2: only made-up recipients."""
    host = urlparse(url).hostname
    if host not in ["localhost", "127.0.0.1"]:
        raise SendRefused(f"Refused: {url} is not localhost. Mailroom only sends to the practice server.")
    if not recipient_allowed(to):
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


MAX_TRIES = 3
WAITS = [0.5, 1.0]  # seconds to wait after try 1 and try 2: they grow


def wait(seconds: float) -> None:
    time.sleep(seconds)


def can_succeed_later(status_code: int) -> bool:
    """Only a 429 (too many requests) or a 5xx (server trouble) can work on another try. A 4xx never will."""
    return status_code == 429 or status_code >= 500


def request(
    client: httpx.Client,
    method: str,
    path: str,
    body: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    """Make the request and handle each answer on purpose.
    Retry only what can succeed later: no connection, a timeout, a 429 or a 5xx. At most 3 tries."""
    for attempt in range(1, MAX_TRIES + 1):
        last_try = attempt == MAX_TRIES
        try:
            response = client.request(method, path, json=body, headers=headers)
        except (httpx.ConnectError, httpx.TimeoutException):
            if last_try:
                raise SendFailed(
                    f"The practice server is not running at {client.base_url}. Start it with: {START_SERVER}"
                )
            wait(WAITS[attempt - 1])
            continue
        if can_succeed_later(response.status_code) and not last_try:
            wait(WAITS[attempt - 1])
            continue
        return checked(response)
    raise SendFailed("No answer after 3 tries.")  # not reached: the last try always returns or raises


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
    response = request(client, "POST", "/emails", email_body(entry), {"Idempotency-Key": entry.idempotency_key})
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
    headers = {"Idempotency-Key": entry.idempotency_key}
    for attempt in range(1, MAX_TRIES + 1):
        last_try = attempt == MAX_TRIES
        try:
            response = await client.post("/emails", json=email_body(entry), headers=headers)
        except (httpx.ConnectError, httpx.TimeoutException):
            if last_try:
                raise SendFailed(
                    f"The practice server is not running at {client.base_url}. Start it with: {START_SERVER}"
                )
            await asyncio.sleep(WAITS[attempt - 1])
            continue
        if can_succeed_later(response.status_code) and not last_try:
            await asyncio.sleep(WAITS[attempt - 1])
            continue
        response = checked(response)
        return response.status_code, response.json()["id"]
    raise SendFailed("No answer after 3 tries.")  # not reached: the last try always returns or raises


async def send_all_at_once(
    client: httpx.AsyncClient, entries: list[Entry], latency: float, at_once: int
) -> list[tuple[int, str]]:
    """Send every entry, at most `at_once` at the same time. Results come back in the plan's order."""
    limit = asyncio.Semaphore(at_once)

    async def send_with_limit(entry: Entry) -> tuple[int, str]:
        async with limit:
            return await send_email_async(client, entry, latency)

    return await asyncio.gather(*[send_with_limit(entry) for entry in entries])
