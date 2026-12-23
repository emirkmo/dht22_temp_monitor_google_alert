# Raspberry Pi DHT22 monitor

Record temperature in Celsius and relative humidity in a local SQLite database.
The collector requires Python 3.11+ and uses `dht_pi` to read the sensor.
The default pin is BCM GPIO 12 and the default interval is ten seconds.

## Run from the checkout

```sh
uv run --locked temp-sensor --db ./readings.db --pin 12 --interval 10
```

The account running the collector needs read and write access to
`/dev/gpiomem`. The current lockfile pins a tested API revision of `dht_pi`
from GitHub while the corresponding wheel is prepared for PyPI.

## Deploy to a 64-bit Pi

Run from the Linux checkout with `uv`, Python 3.11+, and SSH key access. The
Pi needs Git, a C compiler, Python headers, Python venv support, and permission
to run the installer with `sudo -n`.

```sh
./deploy/deploy.sh emir@uterum.local
```

The deploy script builds the collector wheel on your workstation and builds
the locked `dht_pi` revision as a native wheel in a temporary directory on the
Pi. The installer uses only the two staged wheels, installs them into
`/opt/dht-monitor/venv`, installs the tracked systemd unit, and enables and
restarts it. Re-running the installer also replaces an existing wheel with
the same package version, which matters for the Pi timing fix.

Pass `--build-only` after the SSH target to stage both wheels and the installer
without changing the live service. Set `SSH_CONFIG=/dev/null` if you need to
bypass a broken local SSH config. For an already built bundle, place both
wheels beside `deploy/install.sh` and `deploy/dht-monitor.service` in the same
staging directory on the Pi and run `sudo bash install.sh` there.

```sh
sudo journalctl -u dht-monitor.service -n 25
```

The service writes `/var/lib/dht-monitor/readings.db` and uses the same
`readings(timestamp, temperature, humidity)` schema as the original collector.
It commits each valid sample and logs when a reading is unavailable.

The old database on uterum is `/var/lib/temp_sensor/data.db`. The old collector
is preserved in this repo at commit `c788d8d`. Chromecast alerting is preserved
in the separate `emirkmo/google-alert` repository and the old Pi checkout.
The new collector has no alerting dependency.
