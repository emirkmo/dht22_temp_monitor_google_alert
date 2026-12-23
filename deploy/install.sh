#!/usr/bin/env bash
# Install a complete wheel bundle on the Pi.
set -euo pipefail
shopt -s nullglob
cd "$(dirname "$0")"

if (( EUID != 0 )); then
    echo "Run the installer with sudo" >&2
    exit 1
fi
collector=(temp_sensor-*.whl)
driver=(dht_pi-*.whl)
if (( ${#collector[@]} != 1 || ${#driver[@]} != 1 )); then
    echo "Expected one collector wheel and one driver wheel" >&2
    exit 1
fi

python3 -m venv /opt/dht-monitor/venv
python=/opt/dht-monitor/venv/bin/python
"$python" -m pip install --no-index --force-reinstall "./${collector[0]}" "./${driver[0]}"
"$python" -m pip check
systemd-analyze verify "$PWD/dht-monitor.service"
install -m 0644 dht-monitor.service /etc/systemd/system/dht-monitor.service
systemctl daemon-reload
systemctl enable dht-monitor.service
systemctl restart dht-monitor.service
systemctl is-active dht-monitor.service
