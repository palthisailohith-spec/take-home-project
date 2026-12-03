"""Check the public response contracts without running a network server."""

import asyncio
from datetime import UTC, datetime, timedelta

from httpx import ASGITransport, AsyncClient, Response

from app import app


async def _get(path: str) -> Response:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        return await client.get(path)


def test_healthz() -> None:
    response = asyncio.run(_get("/healthz"))

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"status": "ok"}


def test_time_is_current_utc() -> None:
    before = datetime.now(UTC)
    response = asyncio.run(_get("/time"))
    after = datetime.now(UTC)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "no-store"
    payload = response.json()
    assert set(payload) == {"time"}
    assert payload["time"].endswith("Z")
    timestamp = datetime.fromisoformat(payload["time"])
    assert timestamp.utcoffset() == timedelta(0)
    assert before <= timestamp <= after
