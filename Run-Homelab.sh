#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v python3 >/dev/null 2>&1; then
  printf 'STOP: Python 3.9+ required. See docs/quickstart.md for official setup.\n' >&2
  exit 2
fi
exec python3 "$root/deploy/scripts/homelab.py" "$@"
