#!/usr/bin/env bash
# One command from a fresh checkout to a running dev site (F205).
#   scripts/dev-up.sh [15|16]     default 16; inside the dev container it also reads DB_HOST and REDIS_*.
# Installs the bench CLI when missing, builds a bench with ERPNext and this app (scripts/bench-setup.sh), builds the
# frontend, loads demo data, then tells you how to start. Safe to run again: every step skips what exists.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MAJOR="${1:-${DEV_MAJOR:-16}}"
export PATH="$HOME/.local/bin:$PATH"
BENCH_DIR="${BENCH_DIR:-$HOME/bench-v$MAJOR}"
SITE="${SITE:-rental$MAJOR.localhost}"

command -v bench >/dev/null || { command -v pipx >/dev/null || pip install --user -q pipx; pipx install frappe-bench; }
command -v uv >/dev/null || pip install --user -q uv
python3 -c 'import yaml' 2>/dev/null || pip install --user -q pyyaml

"$ROOT/scripts/bench-setup.sh" "$MAJOR" "$BENCH_DIR"
(cd "$BENCH_DIR" && bench --site "$SITE" execute frappe_rental.tests.e2e_fixtures.setup >/dev/null && bench --site "$SITE" rental-demo)
(cd "$ROOT/frontend" && yarn install --frozen-lockfile && yarn build)

cat <<MSG

Ready. Frappe/ERPNext v$MAJOR, site $SITE (Administrator / ${ADMIN_PASSWORD:-admin}).
  Start the server:   cd $BENCH_DIR && bench --site $SITE serve --port 8000     (open http://localhost:8000/rental)
  Edit the frontend:  cd $ROOT/frontend && yarn dev                            (proxied dev server)
  Run the tests:      scripts/test-both.sh   or   cd $BENCH_DIR && bench --site $SITE run-tests --app frappe_rental
MSG
