#!/bin/sh
set -e

mkdir -p /app/data/outputs /app/Scoring_System/output

if [ -f /app/.env ]; then
  echo "[SEVA] Using environment from /app/.env"
elif [ -f /app/.env.example ]; then
  echo "[SEVA] No /app/.env found. Copy .env.example to .env and fill your keys if needed."
fi

exec "$@"
