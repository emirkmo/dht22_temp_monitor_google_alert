# Raspberry Pi DHT22 monitor

Record temperature in Celsius and relative humidity in a local SQLite database.
The collector requires Python 3.11+ and uses `dht_pi` to read the sensor.
The default pin is BCM GPIO 12 and the default interval is ten seconds.

## Run from the checkout

```sh
uv run --locked temp-sensor --db ./readings.db --pin 12 --interval 10
```

The account running the collector needs read and write access to
`/dev/gpiomem`. `uv` installs the locked `dht-pi` version from PyPI.

## Deploy to a 64-bit Pi

Build the monitor wheel from this checkout with `uv build --wheel`. Bundle it
with the ARM64 `dht-pi` wheel from PyPI that matches `uv.lock` and the Pi’s Python
version. Copy the wheels and `deploy/dht-monitor.service` to the Pi. From that
directory, run:

```sh
sudo python3 -m venv /opt/dht-monitor/venv
sudo /opt/dht-monitor/venv/bin/python -m pip install --no-index --find-links . ./temp_sensor-*.whl
sudo install -m 0644 dht-monitor.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now dht-monitor.service
sudo journalctl -u dht-monitor.service -n 25
```

The service writes `/var/lib/dht-monitor/readings.db` and uses the same
`readings(timestamp, temperature, humidity)` schema as the original collector.
It commits each valid sample and logs when a reading is unavailable.

The old database on uterum is `/var/lib/temp_sensor/data.db`. The old collector
is preserved in this repo at commit `c788d8d`. Chromecast alerting is preserved
in the separate `emirkmo/google-alert` repository and the old Pi checkout.
The new collector has no alerting dependency.

## Query readings over HTTP

See the [LAN architecture and setup plan](docs/readings-api.md) for the optional
read-only API, example requests and Home Assistant integration.
