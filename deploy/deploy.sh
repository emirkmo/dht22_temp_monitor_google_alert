#!/usr/bin/env bash
# Build the collector here, download locked wheels on the Pi, then install both.
set -euo pipefail

if (( $# < 1 )); then
    echo "Usage: $0 user@pi [--build-only] [--api | --api-lan]" >&2
    exit 2
fi
cd "$(dirname "$0")/.."
target=$1
shift
build_only=false
files=(deploy/dht-monitor.service)
extras=()
for option in "$@"; do
    case "$option" in
        --build-only) build_only=true ;;
        --api|--api-lan)
            if [[ ! -f deploy/dht-monitor-api.service ]]; then
                echo "This checkout does not include the API service" >&2
                exit 2
            fi
            files+=(deploy/dht-monitor-api.service)
            if [[ $option == --api-lan ]]; then
                files+=(deploy/listen.conf)
                echo "Including unauthenticated HTTP on all IPv4 interfaces." >&2
            fi
            extras=(--extra api)
            ;;
        *) echo "Unknown option: $option" >&2; exit 2 ;;
    esac
done
if [[ ! $target =~ ^[a-zA-Z0-9_][a-zA-Z0-9._-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]]; then
    echo "Expected an SSH target in user@host form" >&2
    exit 2
fi

ssh_options=(-o BatchMode=yes)
if [[ -n ${SSH_CONFIG:-} ]]; then
    ssh_options+=(-F "$SSH_CONFIG")
fi

build_dir=$(mktemp -d)
trap 'rm -rf -- "$build_dir"' EXIT
uv export --locked --no-dev --no-emit-project "${extras[@]}" -o "$build_dir/requirements.txt" >/dev/null
uv build --wheel --out-dir "$build_dir"

stage=$(ssh "${ssh_options[@]}" "$target" 'mktemp -d /tmp/dht-monitor.XXXXXX')
if [[ ! $stage =~ ^/tmp/dht-monitor\.[A-Za-z0-9]+$ ]]; then
    echo "Unexpected staging directory from Pi: $stage" >&2
    exit 1
fi
echo "Pi staging directory: $stage"
scp "${ssh_options[@]}" "$build_dir"/*.whl "$build_dir/requirements.txt" \
    "${files[@]}" deploy/install.sh "$target:$stage/"
ssh "${ssh_options[@]}" "$target" bash -s -- "$stage" <<'REMOTE'
set -euo pipefail
cd "$1"
[[ $(uname -m) == aarch64 ]] || { echo "Expected a 64-bit ARM Pi" >&2; exit 1; }
python3 -m venv build
build/bin/python -m pip download --only-binary=:all: --require-hashes -r requirements.txt -d .
REMOTE

if [[ $build_only == true ]]; then
    echo "Wheel bundle staged on $target in $stage"
else
    ssh "${ssh_options[@]}" "$target" "sudo -n bash '$stage/install.sh'"
fi
