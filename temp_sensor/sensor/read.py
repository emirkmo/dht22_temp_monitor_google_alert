"""Map a sensor reading to the monitor's SQLite row format."""

import time
from typing import NamedTuple

from dht_pi import Sensor


class Reading(NamedTuple):
    timestamp: int
    temperature: float
    humidity: float | None


def read_sensor(sensor: Sensor) -> Reading | None:
    reading = sensor.read_retry()
    if reading.temperature is None:
        return None
    return Reading(int(time.time()), reading.temperature, reading.humidity)
