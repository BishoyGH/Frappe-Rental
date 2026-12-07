#!/usr/bin/env bash
# Demo site on its own database (F330): demo data and the screenshot run never touch the site `run-tests` uses.
#   scripts/demo-site.sh [15|16] [bench-dir]     creates demo<major>.localhost (allow_tests off), seeds it, safe to re-run
# Needs the bench from scripts/bench-setup.sh. Serve it with: cd <bench> && bench --site demo16.localhost serve --port 8000
set -euo pipefail
MAJOR="${1:-16}"
[[ "$MAJOR" =~ ^(15|16)$ ]] || { echo "major must be 15 or 16" >&2; exit 1; }
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BENCH_DIR="${2:-$HOME/bench-v$MAJOR}"
SITE="demo$MAJOR.localhost"
export NO_TESTS=1 SITE
if [ ! -d "$BENCH_DIR/sites/$SITE" ]; then
  "$ROOT/scripts/bench-setup.sh" "$MAJOR" "$BENCH_DIR"
fi
cd "$BENCH_DIR"
bench --site "$SITE" set-config developer_mode 1
bench --site "$SITE" execute frappe_rental.tests.e2e_fixtures.setup >/dev/null
bench --site "$SITE" rental-demo --with-bookings
echo "Demo site $SITE ready (Administrator / ${ADMIN_PASSWORD:-admin})"
