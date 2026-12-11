#!/usr/bin/env bash
# Start HTTP API (use in terminal 1; keep it running).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT}"

if [[ ! -x "${ROOT}/.venv/bin/ska-api" ]]; then
  echo "Missing venv. Run: uv venv .venv && uv pip install -e '.[dev]'" >&2
  exit 1
fi

# Prefer ska-serve alias when installed; ska-api always works.
export APP_PORT="${APP_PORT:-8001}"
export APP_HOST="${APP_HOST:-0.0.0.0}"

if [[ -x "${ROOT}/.venv/bin/ska-serve" ]]; then
  exec "${ROOT}/.venv/bin/ska-serve"
fi
exec "${ROOT}/.venv/bin/ska-api"