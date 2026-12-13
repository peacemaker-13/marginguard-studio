#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
py="${PYTHON:-.venv/bin/python}"
if [[ ! -x "$py" ]]; then echo "Create .venv and install requirements first; see README.md." >&2; exit 2; fi
root="$(mktemp -d)"
root="$(cd "$root" && pwd -P)"
trap 'rm -rf -- "$root"' EXIT
key="$("$py" -m marginguard.team_cli --root "$root" issue demo operator)"
printf '\nMarginGuard Studio | synthetic demo\nhttp://127.0.0.1:8771/\nTemporary key: %s\nPress Ctrl+C to stop the demo.\n\n' "$key"
unset key
"$py" -m marginguard.team_cli --root "$root" serve --port 8771 --demo --mapping examples/accounting/mapping.json
