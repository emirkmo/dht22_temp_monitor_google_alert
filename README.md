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

Run [deploy.sh](deploy/deploy.sh) manually from the checkout you want to ship.
It builds the current working tree, including local source edits. Check
`git status` and `git rev-parse HEAD` first. Merging a PR never deploys.

The workstation needs uv, Bash and key-based SSH. The Pi needs 64-bit Raspberry
Pi OS, Python 3.11+ with venv, systemd, the gpio group and access to PyPI.
Replace `user@pi.local` with your SSH destination. Set `SSH_CONFIG` to an
alternate SSH config file if needed.

### Stage and inspect first

```sh
./deploy/deploy.sh user@pi.local --build-only
```

This exports locked dependencies with hashes, builds the monitor wheel locally
and copies it, the installer and the unit to a fresh directory on the Pi.
The Pi downloads compatible binary wheels and verifies their hashes. This
step writes temporary files on the Pi and leaves running services alone.

SSH into the Pi and use the exact staging directory printed above.

```sh
cd /tmp/dht-monitor.XXXXXX
ls -l
cat install.sh dht-monitor.service
sudo bash ./install.sh
```

[install.sh](deploy/install.sh) installs the staged wheels offline into
`/opt/dht-monitor/venv`, checks dependencies, verifies and installs the units,
then enables and restarts the services. The environment is updated in place.
Keep the previous bundle for manual rollback. Staging directories remain
until removed or cleared by the OS.

### Deploy in one command

With noninteractive sudo on the Pi, you can combine staging and installation.

```sh
./deploy/deploy.sh user@pi.local
```

### Deploy for Home Assistant

Give the Pi a stable hostname independent of the room, such as `oak`.
Use the same command for the first install and subsequent updates. Replace
`user@oak.local` with your SSH destination. Add `--build-only` to stage first.

```sh
./deploy/deploy.sh user@oak.local --api-lan
curl -fsS http://oak.local:8000/latest
```

| Option | Installed services | HTTP listener on a fresh Pi |
| --- | --- | --- |
| No flag | Collector | None |
| `--api` | Collector and API | Loopback |
| `--api-lan` | Collector and API | All IPv4 interfaces |

The API has no authentication or encryption. Use LAN mode only where all
clients with access are trusted. Keep it off the public internet. The script
does not configure a firewall or change the hostname.

Both services share a virtual environment. Keep including an API flag after
installing it. Existing overrides persist, so switching to `--api` alone
will **not** disable LAN access. See [listener settings](docs/readings-api.md#listener-settings)
and the [Home Assistant quick start](docs/home-assistant.md).

### Verify on the Pi

```sh
systemctl is-active dht-monitor.service
sudo journalctl -u dht-monitor.service -n 25
sudo sqlite3 -readonly /var/lib/dht-monitor/readings.db \
  'SELECT datetime(timestamp, "unixepoch"), temperature, humidity FROM readings ORDER BY timestamp DESC LIMIT 3;'
```

Repeat the SQLite query after two sampling intervals and check for a newer row.
The query requires the sqlite3 CLI.

The service writes `/var/lib/dht-monitor/readings.db` and uses the same
`readings(timestamp, temperature, humidity)` schema as the original collector.
It commits each valid sample and logs when a reading is unavailable.

The legacy database path is `/var/lib/temp_sensor/data.db`. The old collector
is preserved in this repo at commit `c788d8d`. Chromecast alerting is preserved
in the separate `emirkmo/google-alert` repository and the old Pi checkout.
The new collector has no alerting dependency.

## Query readings over HTTP

See the [LAN architecture and setup plan](docs/readings-api.md) for the optional
read-only API, example requests and Home Assistant integration.
