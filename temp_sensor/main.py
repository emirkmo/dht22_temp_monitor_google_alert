"""Collect DHT22 readings in a local SQLite database."""

import argparse
import logging
from pathlib import Path

from .sensor.default_db import DEFAULT_DB
from .sensor.physical_config import DEFAULT_PIN, get_dht_sensor
from .sensor.write import write_to_db


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--pin", type=int, default=DEFAULT_PIN, help="BCM GPIO number")
    parser.add_argument("--interval", type=float, default=10, help="Seconds between samples")
    args = parser.parse_args()
    if not 2 <= args.interval < float("inf"):
        parser.error("--interval must be finite and at least 2 seconds")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        write_to_db(get_dht_sensor(pin=args.pin), args.db, args.interval)
    except KeyboardInterrupt:
        pass
