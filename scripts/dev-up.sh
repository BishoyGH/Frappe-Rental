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

# Fresh machines and the dev container (plain Ubuntu image): system packages and the Node major from ci/versions.yml
if command -v apt-get >/dev/null && ! command -v mariadb >/dev/null; then
  SUDO=""; [ "$(id -u)" = 0 ] || SUDO="sudo"
  $SUDO apt-get update -qq && $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq mariadb-client libmariadb-dev pkg-config build-essential git curl redis-tools python3-pip python3-yaml xz-utils
fi
NODE_MAJOR="$(python3 "$ROOT/scripts/_versions.py" "$MAJOR" node)"
if [ "$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || true)" != "$NODE_MAJOR" ]; then
  NV="$(curl -fsSL https://nodejs.org/dist/index.json | python3 -c "import json,sys;print(next(x['version'] for x in json.load(sys.stdin) if x['version'].startswith('v$NODE_MAJOR.')))")"
  mkdir -p "$HOME/.node-$NODE_MAJOR" && curl -fsSL "https://nodejs.org/dist/$NV/node-$NV-linux-x64.tar.xz" | tar -xJ -C "$HOME/.node-$NODE_MAJOR" --strip-components=1
  export PATH="$HOME/.node-$NODE_MAJOR/bin:$PATH"
fi
command -v yarn >/dev/null || npm i -g yarn >/dev/null
command -v bench >/dev/null || { command -v pipx >/dev/null || pip install --user -q pipx; pipx install frappe-bench; }
command -v uv >/dev/null || pip install --user -q uv
python3 -c 'import yaml' 2>/dev/null || pip install --user -q pyyaml

"$ROOT/scripts/bench-setup.sh" "$MAJOR" "$BENCH_DIR"
# F330: demo data goes to its own site, never the test site (tests fail on leftover demo rows)
"$ROOT/scripts/demo-site.sh" "$MAJOR" "$BENCH_DIR"
SITE="demo$MAJOR.localhost"
(cd "$ROOT/frontend" && yarn install --frozen-lockfile && yarn build)

cat <<MSG

Ready. Frappe/ERPNext v$MAJOR, site $SITE (Administrator / ${ADMIN_PASSWORD:-admin}).
  Start the server:   cd $BENCH_DIR && bench --site $SITE serve --port 8000     (open http://localhost:8000/rental)
  Edit the frontend:  cd $ROOT/frontend && yarn dev                            (proxied dev server)
  Run the tests:      scripts/test-both.sh   or   cd $BENCH_DIR && bench --site rental$MAJOR.localhost run-tests --app frappe_rental
MSG
