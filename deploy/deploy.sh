#!/usr/bin/env bash
# Build the collector here, build the locked driver on the Pi, then install both.
set -euo pipefail

if [[ $# != 1 && $# != 2 ]] || [[ $# == 2 && $2 != --build-only ]]; then
    echo "Usage: $0 user@pi [--build-only]" >&2
    exit 2
fi
target=$1
if [[ ! $target =~ ^[a-zA-Z0-9._-]+@[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]]; then
    echo "Expected an SSH target in user@host form" >&2
    exit 2
fi

cd "$(dirname "$0")/.."
ssh_options=(-o BatchMode=yes)
if [[ -n ${SSH_CONFIG:-} ]]; then
    ssh_options+=(-F "$SSH_CONFIG")
fi

uv lock --check
driver=$(python3 - <<'PY'
import re
import tomllib

with open("pyproject.toml", "rb") as file:
    source = tomllib.load(file)["tool"]["uv"]["sources"]["dht-pi"]
url, revision = source["git"], source["rev"]
if not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+\.git", url):
    raise SystemExit("Expected an HTTPS GitHub URL for the driver")
if not re.fullmatch(r"[a-f0-9]{40}", revision):
    raise SystemExit("Expected a full driver commit SHA")
print(url, revision)
PY
)
read -r driver_url driver_revision <<< "$driver"

build_dir=$(mktemp -d)
trap 'rm -rf -- "$build_dir"' EXIT
uv build --wheel --out-dir "$build_dir"

stage=$(ssh "${ssh_options[@]}" "$target" 'mktemp -d /tmp/dht-monitor.XXXXXX')
if [[ ! $stage =~ ^/tmp/dht-monitor\.[A-Za-z0-9]+$ ]]; then
    echo "Unexpected staging directory from Pi: $stage" >&2
    exit 1
fi
echo "Pi staging directory: $stage"
scp "${ssh_options[@]}" "$build_dir"/*.whl deploy/dht-monitor.service deploy/install.sh "$target:$stage/"
ssh "${ssh_options[@]}" "$target" bash -s -- "$stage" "$driver_url" "$driver_revision" <<'REMOTE'
set -euo pipefail
stage=$1
url=$2
revision=$3
python3 -m venv "$stage/build"
"$stage/build/bin/python" -m pip wheel --no-deps --wheel-dir "$stage" \
    "dht-pi @ git+$url@$revision"
REMOTE

if [[ ${2:-} == --build-only ]]; then
    echo "Wheel bundle staged on $target in $stage"
else
    ssh "${ssh_options[@]}" "$target" "sudo -n bash '$stage/install.sh'"
fi
