import asyncio
import json

import httpx

from mailroom.mailer import make_async_client, send_all_at_once
from mailroom.plan import Entry

# My prediction was "24 TIMES". The lab expects about 7 s one by one and about 1.5 s five at a time.
ENTRIES = [Entry(to=f"person{n}@example.com", subject="Hi", text="Hi") for n in range(24)]


def test_order_is_kept_and_never_more_than_5_run_at_once() -> None:
    running = 0
    most = 0

    async def slow_server(request: httpx.Request) -> httpx.Response:
        nonlocal running, most
        running = running + 1
        most = max(most, running)
        await asyncio.sleep(0.01)
        running = running - 1
        to = json.loads(request.content)["to"]
        return httpx.Response(200, json={"id": f"id-{to}"})

    async def go() -> list[tuple[int, str]]:
        async with make_async_client("http://localhost:4000", "re_practice", httpx.MockTransport(slow_server)) as client:
            return await send_all_at_once(client, ENTRIES, latency=0.01, at_once=5)

    results = asyncio.run(go())
    assert [email_id for _, email_id in results] == [f"id-{entry.to}" for entry in ENTRIES]
    assert most <= 5
    assert most > 1  # really at once, not one by one
