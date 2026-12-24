"""Serve committed readings without accessing GPIO or starting the collector."""

import argparse
from datetime import UTC, datetime
from pathlib import Path
import sqlite3
import time

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from .sensor.default_db import DEFAULT_DB
from .sensor.json_utils import get_last_x


class Reading(BaseModel):
    """UTC sample time, degrees Celsius and relative humidity in percent."""

    timestamp: datetime
    temperature: float
    humidity: float | None


def create_app(db: Path = DEFAULT_DB) -> FastAPI:
    """Create an independent reader for one collector database."""
    app = FastAPI(title="DHT monitor", docs_url=None, redoc_url=None, openapi_url=None)

    def fetch(limit: int, **bounds: int) -> list[Reading]:
        try:
            return [
                Reading(
                    timestamp=datetime.fromtimestamp(row["timestamp"], UTC),
                    temperature=row["temperature"],
                    humidity=row["humidity"],
                )
                for row in get_last_x(db, limit, **bounds)
            ]
        except sqlite3.Error as exc:
            raise HTTPException(503, "Readings database unavailable") from exc

    @app.get("/latest")
    def latest() -> Reading:
        """Return the last recorded sample, even if collection has stopped."""
        rows = fetch(1)
        if not rows:
            raise HTTPException(404, "No readings yet")
        return rows[0]

    @app.get("/readings")
    def history(
        hours: int = Query(24, ge=1, le=168),
        limit: int = Query(10000, ge=1, le=10000),
    ) -> list[Reading]:
        """Return the newest samples in the rolling window, oldest first."""
        now = int(time.time())
        return fetch(limit, since=now - hours * 3600, until=now)

    return app


def main() -> None:
    """Start the HTTP reader on loopback unless explicitly bound to the LAN."""
    import uvicorn

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    uvicorn.run(create_app(args.db), host=args.host, port=args.port, proxy_headers=False)
