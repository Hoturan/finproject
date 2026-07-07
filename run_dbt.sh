#!/bin/bash
# Load .env and run dbt
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Save the caller's arguments before we touch $@.
DBT_ARGS=("$@")

# Source .env but strip CR (carriage returns) from values so CRLF
# files don't corrupt env vars (e.g. GCS_PROJECT_ID) on WSL/Linux.
set -a
while IFS= read -r line || [ -n "$line" ]; do
  line="${line%$'\r'}"
  [ -z "$line" ] && continue
  case "$line" in
    ''|\#*) continue ;;
  esac
  export "${line?}"
done < "$SCRIPT_DIR/.env"
set +a

cd "$SCRIPT_DIR/finance_pipeline"

# Prefer the project venv if it exists, otherwise fall back to PATH.
if [ -x "$SCRIPT_DIR/.venv/bin/dbt" ]; then
  exec "$SCRIPT_DIR/.venv/bin/dbt" "${DBT_ARGS[@]}"
else
  exec dbt "${DBT_ARGS[@]}"
fi