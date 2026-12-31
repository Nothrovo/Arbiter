#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Load .env safely without executing arbitrary shell code.
if [ -f "$DIR/.env" ]; then
    while IFS= read -r line || [ -n "$line" ]; do
        line="${line%$'\r'}"
        case "$line" in
            ''|\#*) continue ;;
        esac
        if [[ "$line" =~ ^([A-Za-z_][A-Za-z0-9_]*)=(.*)$ ]]; then
            key="${BASH_REMATCH[1]}"
            val="${BASH_REMATCH[2]}"
            if [[ "$val" =~ ^\"(.*)\"$ ]] || [[ "$val" =~ ^\'(.*)\'$ ]]; then
                val="${BASH_REMATCH[1]}"
            fi
            export "$key=$val"
        fi
    done < "$DIR/.env"
fi

PORT="${PORT:-8000}"
HOST="${HOST:-0.0.0.0}"

# Use local virtual environment if present
if [ -x "$DIR/.venv/bin/python" ]; then
    PY="$DIR/.venv/bin/python"
else
    PY="python3"
fi

echo "=========================================================="
echo " Starting Arbiter — SOC Telemetry & Incident Workspace   "
echo " Database: PostgreSQL                                     "
echo " Access URL: http://${HOST}:${PORT}                       "
echo "=========================================================="

if [ "${ARBITER_RELOAD:-0}" = "1" ]; then
    exec "$PY" -m uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
else
    exec "$PY" -m uvicorn app.main:app --host "$HOST" --port "$PORT"
fi
