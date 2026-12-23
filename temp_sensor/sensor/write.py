"""Write each valid sample using the original monitor's SQLite schema."""

from contextlib import closing
import logging
from pathlib import Path
import sqlite3
import time

from dht_pi import Sensor

from .read import read_sensor


def write_to_db(sensor: Sensor, output_path: Path, interval: float) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(output_path)) as db:
        with db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS readings (
                    timestamp INTEGER PRIMARY KEY,
                    temperature REAL NOT NULL,
                    humidity REAL
                )
            """)
        logging.info("Recording readings in %s", output_path)
        while True:
            reading = read_sensor(sensor)
            if reading is None:
                logging.warning("No temperature reading available")
            else:
                with db:
                    db.execute(
                        "INSERT INTO readings(timestamp, temperature, humidity) VALUES (?, ?, ?)",
                        reading,
                    )
            time.sleep(interval)
