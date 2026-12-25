#!/usr/bin/env bash
# End-to-end tests on a throwaway database. Usage: ./run.sh [extra pytest options]
set -euo pipefail
E2E="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$E2E")"
DB=smart_library_test

node -e 'const [a,b]=process.versions.node.split(".").map(Number); process.exit(a>20||(a==20&&b>=9)?0:1)' \
  || { echo "Node.js 20.9 or newer is required."; exit 1; }
for port in 8001 3001; do
  if (echo > /dev/tcp/127.0.0.1/$port) 2>/dev/null; then echo "Port $port is busy."; exit 1; fi
done

echo "== Creating a fresh test database ($DB). Your real database is not touched."
sudo mysql <<SQL
DROP DATABASE IF EXISTS $DB;
CREATE USER IF NOT EXISTS 'libtest'@'localhost' IDENTIFIED BY 'LibTest#12345';
GRANT ALL PRIVILEGES ON $DB.* TO 'libtest'@'localhost';
SQL
cat "$ROOT/backend/sql/schema.sql" "$ROOT/backend/sql/upgrade_v3.sql" \
  | sed "s/smart_library_db/$DB/g" | sudo mysql

echo "== Installing packages"
[ -d "$E2E/.venv" ] || python3 -m venv "$E2E/.venv"
source "$E2E/.venv/bin/activate"
pip install -q -r "$ROOT/backend/requirements.txt" -r "$E2E/requirements.txt"
playwright install --with-deps chromium
[ -d "$ROOT/frontend/node_modules" ] || (cd "$ROOT/frontend" && npm install)

# Environment variables override backend/.env
export DATABASE_URL="mysql+pymysql://libtest:LibTest%2312345@localhost:3306/$DB"
export SECRET_KEY="e2e-only-secret-key-0123456789-abcdefghij"
export ADMIN_USERNAME=admin ADMIN_PASSWORD="AdminTest#123"
export SMTP_HOST="" UPI_ID="library@upi" UPI_NAME="Test Library" BANK_ACCOUNT_NUMBER=""
export COOKIE_SECURE=false SESSION_DAYS=14 UPLOAD_DIR="$E2E/results/uploads"
export PYTHONPATH="$ROOT/backend"

rm -rf "$E2E/results"; mkdir -p "$E2E/results"
trap 'kill -- -$API -$WEB 2>/dev/null || true' EXIT
echo "== Starting backend and frontend"
(cd "$ROOT/backend" && exec setsid uvicorn app.main:app --port 8001 > "$E2E/results/backend.log" 2>&1) &
API=$!
(cd "$ROOT/frontend" && API_URL=http://127.0.0.1:8001 exec setsid npx next dev -p 3001 > "$E2E/results/frontend.log" 2>&1) &
WEB=$!
for url in http://127.0.0.1:8001/docs http://localhost:3001; do
  for i in $(seq 1 90); do
    curl -sf -o /dev/null "$url" && break
    [ "$i" = 90 ] && { echo "$url did not start. See $E2E/results/*.log"; exit 1; }
    sleep 2
  done
done

echo "== Running tests"
cd "$E2E" && pytest test_app.py test_responsive.py test_audit.py test_devices.py -v "$@"
