#!/usr/bin/env bash
# Clean site for the handout screenshots (F307, F308): its own database, no E2E fixtures, only the Nile Rentals demo company.
#   scripts/handout-site.sh [15|16] [bench-dir]     creates handouts<major>.localhost and seeds it, safe to re-run
# Serve it with: cd <bench> && bench --site handouts16.localhost serve --port 8000   (scripts/cloud-bench.sh handouts does all of it)
set -euo pipefail
MAJOR="${1:-16}"
[[ "$MAJOR" =~ ^(15|16)$ ]] || { echo "major must be 15 or 16" >&2; exit 1; }
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BENCH_DIR="${2:-$HOME/bench-v$MAJOR}"
SITE="handouts$MAJOR.localhost"
export NO_TESTS=1 SITE
[ -d "$BENCH_DIR/sites/$SITE" ] || "$ROOT/scripts/bench-setup.sh" "$MAJOR" "$BENCH_DIR"
cd "$BENCH_DIR"
bench --site "$SITE" set-config developer_mode 1
bench --site "$SITE" execute frappe_rental.tests.handout_demo.setup >/dev/null
echo "Handout site $SITE ready (Administrator / ${ADMIN_PASSWORD:-admin})"
