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

units=(dht-monitor.service)
package="./${collector[0]}"
if [[ -f dht-monitor-api.service ]]; then
    units+=(dht-monitor-api.service)
    package+="[api]"
elif [[ -f /etc/systemd/system/dht-monitor-api.service ]]; then
    echo "The API shares this environment. Stage again with --api." >&2
    exit 1
fi

listen=/etc/systemd/system/dht-monitor-api.service.d/listen.conf
if [[ -f listen.conf ]]; then
    [[ -f dht-monitor-api.service ]] || exit 1
    if [[ -e $listen ]] && ! cmp -s listen.conf "$listen"; then
        echo "Refusing to overwrite custom $listen. Review it or use --api." >&2
        exit 1
    fi
fi

python3 -m venv /opt/dht-monitor/venv
python=/opt/dht-monitor/venv/bin/python
"$python" -m pip install --no-index --find-links . --require-hashes -r requirements.txt
# Different monitor commits can share a version. Always replace the local wheel.
"$python" -m pip install --no-index --no-deps --force-reinstall "$package"
"$python" -m pip check
systemd-analyze verify "${units[@]}"
install -m 0644 "${units[@]}" /etc/systemd/system/
if [[ -f listen.conf && ! -e $listen ]]; then
    install -D -m 0644 listen.conf "$listen"
fi
systemctl daemon-reload
systemctl enable "${units[@]}"
systemctl restart "${units[@]}"
for unit in "${units[@]}"; do
    systemctl is-active "$unit"
done
