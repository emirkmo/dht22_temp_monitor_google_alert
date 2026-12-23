"""Configure the sensor attached to the Pi."""

from dht_pi import DHT22, Sensor, SensorType

DEFAULT_PIN = 12


def get_dht_sensor(sensor: SensorType = DHT22, pin: int = DEFAULT_PIN) -> Sensor:
    return Sensor(sensor=sensor, pin=pin)
