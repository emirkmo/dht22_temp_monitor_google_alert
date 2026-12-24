# Room readings on the home network

Each Pi owns its readings. Only the collector touches GPIO. The API opens SQLite
in read-only mode for each request and closes it before sending the response.
Collection continues while the API or Home Assistant is offline.

```mermaid
flowchart LR
    subgraph Pi[One Raspberry Pi per room]
        D[DHT22] --> C[Collector]
        C -->|writes every 10 s| DB[(SQLite)]
        DB -->|committed rows| A[Read-only HTTP API]
    end
    A -->|GET /latest every 30 s| HA[Home Assistant REST sensors]
    HA --> R[Recorder]
    HA --> T[Dashboard tiles]
    R --> G[History graphs]
    A -.->|latest and history| S[Future home server chat backend]
```

## Try the API

With an existing collector database, run from the project root on the Pi.

```sh
uv run --locked --extra api temp-sensor-api --db /path/to/readings.db
```

From another terminal on the same host, request the last sample or a rolling window.

```sh
curl http://127.0.0.1:8000/latest
curl 'http://127.0.0.1:8000/readings?hours=24&limit=10000'
```

An example latest response follows.

```json
{"timestamp":"2026-01-01T12:00:00Z","temperature":21.5,"humidity":43.0}
```

Time is UTC. Temperature is in °C and relative humidity is in percent or
`null` when unavailable. Check the timestamp for freshness. An empty table
returns 404 for latest and an empty array for history. An inaccessible database
or missing table returns 503.

History includes both ends of the window ending now. It returns the newest
`limit` samples in chronological order. Integer hours range from 1 to 168
(default 24) and limit from 1 to 10000 (default 10000). Invalid values return
422. At ten-second intervals the cap covers just over a day.

## Rollout plan

1. Verify both requests locally against the collector database. Compare the
   latest timestamp and values with SQLite.
2. Run the API under its own systemd unit. Bind to the Pi's LAN address with
   `--host` and restrict TCP port 8000 to trusted clients. HTTP has no
   authentication or encryption. Keep it off the public internet.
3. Configure one Home Assistant REST resource per Pi at
   `http://<room-host>:8000/latest` with a 30-second scan interval. Extract
   temperature and humidity as separate measurement sensors with stable room
   IDs. Mark missing values and samples older than two minutes unavailable.
4. Add both entities to the existing overview with tiles and 24-hour history
   graphs. Recorder keeps the polled values. It cannot backfill missed polls.
5. Later, let the chat backend on the home server query the same two routes
   over the LAN for current conditions and full-resolution recent samples.

## Test and run under systemd

Run the tests on a workstation without a sensor.

```sh
uv run --locked --extra api --group test python -m unittest discover -s tests -v
```

For manual installation, first install this project's wheel with its
`[api]` extra into the collector environment at `/opt/dht-monitor/venv`.
The unit assumes the stock `dht-monitor.service` dynamic user and state
directory. It shares the collector's identity without requesting GPIO access.
The API opens the database with SQLite `mode=ro`.

```sh
sudo install -m 0644 deploy/dht-monitor-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now dht-monitor-api.service
curl http://127.0.0.1:8000/latest
```

The default is loopback only. After limiting network access to trusted clients,
use `sudo systemctl edit dht-monitor-api.service` to set the Pi's own static
LAN address. Replace the example address below.

```ini
[Service]
Environment=DHT_API_HOST=192.0.2.10
```

Restart with `sudo systemctl restart dht-monitor-api.service` and check
`/latest` from the Home Assistant host using that address.
