"""Collect DHT22 readings in a local SQLite database."""

import argparse
import logging
from pathlib import Path

from dht_pi import DHT22, Sensor

from .collector import write_to_db
from .sensor.default_db import DEFAULT_DB


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--pin", type=int, default=12, help="BCM GPIO number")
    parser.add_argument("--interval", type=float, default=10, help="Seconds between samples")
    args = parser.parse_args()
    if not 2 <= args.interval < float("inf"):
        parser.error("--interval must be finite and at least 2 seconds")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        write_to_db(Sensor(sensor=DHT22, pin=args.pin), args.db, args.interval)
    except KeyboardInterrupt:
        pass
