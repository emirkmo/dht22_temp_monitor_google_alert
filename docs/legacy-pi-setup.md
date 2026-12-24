# Legacy Raspberry Pi DHT22 deployment

This records the setup found on the Raspberry Pi before the collector switched
to `dht_pi`. The repositories below contain the exact source revisions found
on the device.

| Component | Source revision | Role |
| --- | --- | --- |
| Sensor collector | [`c788d8d`](https://github.com/emirkmo/dht22_temp_monitor_google_alert/commit/c788d8d1b012b4f1f58560743721603e61f5de62) | The top-level `main.py` read a DHT22 on BCM GPIO 12 using `Adafruit_DHT` and wrote to SQLite through `google_alert.sensor_db`. The adjacent `monitor.py` could display recent rows. |
| Chromecast alerts | [`bad73cf`](https://github.com/emirkmo/google-alert/commit/bad73cfc4fdf5aa5aedafe287fcd768248a3dc82) | Cron ran `google_alert/monitor_chron.py` as a Python module. It used the adjacent `browser.py` for Chromecast discovery and notifications. |
| Adafruit DHT fork | [`05394e1`](https://github.com/emirkmo/dht_pi/commit/05394e19234a512b43c0134002ccf1cf2e8cc232) | The Pi checkout contained a custom commit that forced Raspberry Pi 3 detection and changed which native extension the Python wrapper imported. |

## Collector and database

The hardware was a Raspberry Pi 3B+ with a DHT22 connected to BCM GPIO 12.
The collector slept 2.5 seconds between iterations, in addition to the time
taken by sensor reads, and attempted to save a batch after 24 valid
temperature readings. Both the collector and the alert job used
`/var/lib/temp_sensor/data.db`.

The database had two tables:

```sql
CREATE TABLE readings (
    timestamp INTEGER PRIMARY KEY,
    temperature REAL NOT NULL,
    humidity REAL
);

CREATE TABLE alerts (
    alert_time INTEGER PRIMARY KEY
);
```

Both timestamps use Unix seconds. Temperature is in Celsius and humidity is
relative humidity in percent. The database and original crontab were backed up
separately on the workstation.

The collector's virtual environment contained `Adafruit_DHT` 1.4.0, with a
native extension exporting the legacy `pi_dht_read` symbol. The build command
that produced the installed binary was not recovered. No legacy collector
launcher, custom shell wrapper, systemd service, or timer was found.

The monitor's full vendored copy is preserved in the
[`Adafruit_DHT/` tree at `dfbd512`](https://github.com/emirkmo/dht22_temp_monitor_google_alert/tree/dfbd5126a0d01fb8c4b4c8fc5eda930a1cc7ee36/Adafruit_DHT).

## Alert cron job

The alert job ran every ten minutes in its checkout's virtual environment.
Each invocation averaged temperatures from the preceding 60 seconds. Below
8 °C it could send a Chromecast alert, subject to a one-hour cooldown and quiet
hours from 21:00 to 07:00 in the Pi's local time. If no recent rows were
available, it logged that and exited. The alert code recorded alert timestamps
in SQLite and could cache Chromecast names and UUIDs in
`.local_chromecasts.json`.

This sanitized example is commented out as it is on the retired setup. Replace
the placeholder checkout path if you need to reconstruct the command.

```cron
# */10 * * * * cd /path/to/google-alert && .venv/bin/python -m google_alert.monitor_chron /var/lib/temp_sensor/data.db 2>&1 | logger -t monitor_chron
```
