"""Stream live readings and fetch recent rows in a JSON-ready shape."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import time
from typing import Iterable, TypedDict

from dht_pi import Sensor


from .default_db import DEFAULT_DB


def print_json(sensor: Sensor) -> None:
    """Print one JSON object per reading with a temperature."""
    while True:
        reading = sensor.read_retry()
        if reading.temperature is not None:
            print(json.dumps({
                "timestamp": int(time.time()),
                "temperature": reading.temperature,
                "humidity": reading.humidity,
            }))
        time.sleep(2)


class JSONTemps(TypedDict):
    timestamp: int
    temperature: float
    humidity: float | None


def get_last_x(db_path: Path = DEFAULT_DB, limit: int = 24) -> Iterable[JSONTemps]:
    """Yield the most recent readings as dictionaries, oldest first."""
    with closing(sqlite3.connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT timestamp, temperature, humidity "
            "FROM readings "
            "ORDER BY timestamp DESC "
            "LIMIT ?",
            (limit,),
        ).fetchall()
    for ts, temp, hum in reversed(rows):
        yield {"timestamp": ts, "temperature": temp, "humidity": hum}
