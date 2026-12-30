#!/usr/bin/env bash

set -euo pipefail
umask 077

cd "$(dirname "${BASH_SOURCE[0]}")/.."

build_package() {
    python3 -B - <<'PY'
import json
import os
import subprocess
import sys

sys.path.insert(0, "scripts")

from deploy_receiver import ALLOWED_FILES, validate_package


def git(*args):
    return subprocess.check_output(["git", *args])


commit = git("rev-parse", "--verify", "HEAD").decode().strip()

expected = os.environ.get("GITHUB_SHA")

if expected and commit != expected:
    raise SystemExit("ERROR: Unexpected deployment commit")

files = {}

for name in sorted(ALLOWED_FILES):
    if name in {"pyproject.toml", "uv.lock"}:
        source = name
    else:
        source = f"agents/second-brain/{name}"

    files[name] = git("show", f"{commit}:{source}").decode("utf-8")

package = json.dumps(
    {
        "commit": commit,
        "files": files,
    },
    ensure_ascii=False,
).encode("utf-8")

validate_package(package)

print(f"PACKAGE VALIDATED: {commit}", file=sys.stderr)
print(f"FILES: {len(files)}", file=sys.stderr)
print(f"SIZE: {len(package)} bytes", file=sys.stderr)

sys.stdout.buffer.write(package)
PY
}

case "${1:-}" in
    --check)
        build_package > /dev/null
        exit 0
        ;;

    --deploy)
        ;;

    *)
        echo "Usage: $0 --check | --deploy" >&2
        exit 2
        ;;
esac

: "${DEPLOY_HOST:?DEPLOY_HOST is required}"
: "${DEPLOY_USER:?DEPLOY_USER is required}"
: "${DEPLOY_SSH_KEY:?DEPLOY_SSH_KEY is required}"
: "${DEPLOY_KNOWN_HOSTS:?DEPLOY_KNOWN_HOSTS is required}"

DEPLOY_PORT="${DEPLOY_PORT:-22}"

if [[ ! -s "$DEPLOY_SSH_KEY" || ! -s "$DEPLOY_KNOWN_HOSTS" ]]; then
    echo "ERROR: Missing SSH credentials or host keys" >&2
    exit 1
fi

PACKAGE=$(mktemp)

trap 'rm -f -- "$PACKAGE"' EXIT

build_package > "$PACKAGE"

ssh \
    -F /dev/null \
    -T \
    -p "$DEPLOY_PORT" \
    -i "$DEPLOY_SSH_KEY" \
    -o BatchMode=yes \
    -o IdentitiesOnly=yes \
    -o IdentityAgent=none \
    -o StrictHostKeyChecking=yes \
    -o "UserKnownHostsFile=$DEPLOY_KNOWN_HOSTS" \
    -o GlobalKnownHostsFile=/dev/null \
    -o UpdateHostKeys=no \
    -o ConnectTimeout=15 \
    -- "$DEPLOY_USER@$DEPLOY_HOST" deploy \
    < "$PACKAGE"
