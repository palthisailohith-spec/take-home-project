"""A stateless HTTP service with health and UTC clock endpoints."""

from datetime import UTC, datetime

from fastapi import FastAPI, Response

app = FastAPI(title="Tiny HTTP Service", version="1.0.0")


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    """Report that the process can serve requests."""
    return {"status": "ok"}


@app.get("/time")
async def current_time(response: Response) -> dict[str, str]:
    """Return the current UTC time in ISO 8601 format."""
    response.headers["Cache-Control"] = "no-store"
    return {"time": datetime.now(UTC).isoformat().replace("+00:00", "Z")}
