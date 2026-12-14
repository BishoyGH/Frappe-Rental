#!/usr/bin/env bash
# Fast local bench for cloud sandboxes (Ubuntu 24.04, root, no docker). Runs the app tests before you push.
#   scripts/cloud-bench.sh setup [15|16]        one-time (~minutes); safe to re-run, skips what exists
#   scripts/cloud-bench.sh test  [15|16] [args] syncs working tree into the bench (migrates if DocType/patch/hook files changed),
#                                               then run-tests for frappe_rental; extra args pass through
#                                               e.g. test 16 --module frappe_rental.tests.test_foo
#   scripts/cloud-bench.sh lint                 ruff check + format check
#   scripts/cloud-bench.sh frontend             yarn install + build (frontend/)
#   scripts/cloud-bench.sh manual [15|16]       seed the sample data, serve the site and regenerate the manual figures
#   scripts/cloud-bench.sh demo  [15|16]        sync the tree into the bench and migrate the test site (rental<major>.localhost)
#   scripts/cloud-bench.sh shots [15|16]        built frontend + Playwright smoke of every screen; PNGs land in e2e/screens/
#   scripts/cloud-bench.sh services             (re)start MariaDB and Redis
# Default major is 16. Versions of Python/Node/branches come from ci/versions.yml (via bench-setup.sh).
# MariaDB is the distro one (10.11), fine for tests; CI stays the authority for the exact version matrix.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cmd="${1:-}"; shift || true
major() { [[ "${1:-16}" =~ ^(15|16)$ ]] && echo "${1:-16}" || { echo "major must be 15 or 16" >&2; exit 1; }; }
v() { python3 -I "$ROOT/scripts/_versions.py" "$1" "$2"; }
export PATH="$HOME/.local/bin:$PATH"

services() {
  if ! mysqladmin ping --silent 2>/dev/null; then
    mkdir -p /run/mysqld && chown mysql:mysql /run/mysqld
    nohup mysqld_safe >/tmp/mariadb.log 2>&1 &
    for _ in $(seq 30); do mysqladmin ping --silent 2>/dev/null && break; sleep 1; done
  fi
  mysql -uroot -e "ALTER USER 'root'@'localhost' IDENTIFIED VIA mysql_native_password USING PASSWORD('root'); FLUSH PRIVILEGES;" 2>/dev/null || true
  for p in 13000 11000; do
    redis-cli -p $p ping >/dev/null 2>&1 || redis-server --port $p --daemonize yes --save "" >/dev/null
  done
}

prereqs() {
  if ! command -v mysqld_safe >/dev/null; then
    apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq mariadb-server mariadb-client libmariadb-dev pkg-config build-essential redis-server git curl cron rsync xvfb >/dev/null
    cat >/etc/mysql/mariadb.conf.d/99-frappe.cnf <<CNF
[mysqld]
character-set-client-handshake = FALSE
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci
innodb_flush_log_at_trx_commit = 0
skip-log-bin
[mysql]
default-character-set = utf8mb4
CNF
  fi
  id frappe >/dev/null 2>&1 || useradd -m -s /bin/bash frappe   # bench refuses to run as root
  command -v uv >/dev/null || pip install -q uv
  runuser -u frappe -- git config --global --add safe.directory '*'
}

as_frappe() { # re-run this script as the frappe user, keeping the proxy / CA environment
  local keep; keep=$(env | grep -E '^(https?_proxy|HTTPS?_PROXY|NO_PROXY|SSL_CERT_FILE|REQUESTS_CA_BUNDLE|NODE_EXTRA_CA_CERTS|GIT_SSL_CAINFO|CURL_CA_BUNDLE|UV_[A-Z_]+|SKIP_ASSETS)=|=/root/.ccr/' || true)
  if [ -f /root/.ccr/ca-bundle.crt ]; then   # frappe cannot read /root
    install -m 644 /root/.ccr/ca-bundle.crt /home/frappe/ca-bundle.crt; keep=${keep//\/root\/.ccr\/ca-bundle.crt//home/frappe/ca-bundle.crt}
  fi
  # shellcheck disable=SC2086
  runuser -u frappe -- env HOME=/home/frappe PATH=/home/frappe/.local/bin:/usr/local/bin:/usr/bin:/bin $keep bash "$ROOT/scripts/cloud-bench.sh" "$@" </dev/null
}

use_node() { # install the Node major from ci/versions.yml into ~/.node-N, put it first on PATH
  local n; n="$(v "$1" node)"
  if [ ! -x "$HOME/.node-$n/bin/node" ]; then
    local ver; ver="$(curl -fsSL https://nodejs.org/dist/index.json | python3 -I -c "import json,sys;print(next(x['version'] for x in json.load(sys.stdin) if x['version'].startswith('v$n.')))")"
    mkdir -p "$HOME/.node-$n"; curl -fsSL "https://nodejs.org/dist/$ver/node-$ver-linux-x64.tar.xz" | tar -xJ -C "$HOME/.node-$n" --strip-components=1
  fi
  [ -x "$HOME/.node-$n/bin/yarn" ] || "$HOME/.node-$n/bin/npm" i -g --prefix "$HOME/.node-$n" yarn >/dev/null 2>&1
  export PATH="$HOME/.node-$n/bin:$PATH"
}

case "$cmd" in
  services) services ;;
  setup)
    M="$(major "${1:-}")"; prereqs; services
    # a failed earlier run can leave an orphan site DB; drop `_xxxx` DBs that no existing site uses
    used=$(cat /home/frappe/bench-v*/sites/*/site_config.json 2>/dev/null | grep -o '"db_name": *"[^"]*"' | cut -d'"' -f4 || true)
    for d in $(mysql -uroot -proot -N -e "SHOW DATABASES LIKE '\\_%'" 2>/dev/null); do
      grep -qx "$d" <<<"$used" || mysql -uroot -proot -e "DROP DATABASE \`$d\`"
    done
    as_frappe _setup "$M" ;;
  _setup)
    M="$1"; command -v uv >/dev/null || pip install -q --user uv
    command -v bench >/dev/null || uv tool install frappe-bench >/dev/null
    uv python install "$(v "$M" python)" >/dev/null
    use_node "$M"
    # Backend-only bench: the proxy blocks codeload.github.com (v15 has a GitHub tarball JS dep), and tests
    # need no node_modules, so yarn is a no-op shim during bench creation. Use `frontend` for real builds.
    mkdir -p "$HOME/.shim"; printf '#!/bin/sh\nexit 0\n' >"$HOME/.shim/yarn"; chmod +x "$HOME/.shim/yarn"
    PATH="$HOME/.shim:$PATH" SKIP_ASSETS=1 "$ROOT/scripts/bench-setup.sh" "$M" ;;
  test)
    M="$(major "${1:-}")"; shift || true; services; as_frappe _test "$M" "$@" ;;
  _test)
    M="$1"; shift; use_node "$M"; B="$HOME/bench-v$M"
    # bench holds a clone of the app: copy the working tree over it, and migrate only when schema inputs changed
    rsync -a --delete --exclude .git --exclude node_modules --exclude 'frontend/dist' --exclude __pycache__ "$ROOT/" "$B/apps/frappe_rental/"
    h=$(cd "$ROOT" && find frappe_rental \( -name '*.json' -o -name patches.txt -o -name hooks.py \) -print0 | sort -z | xargs -0 cat | md5sum | cut -c1-12)
    if [ "$h" != "$(cat "$B/.schema-hash" 2>/dev/null)" ]; then
      (cd "$B" && bench --site "rental$M.localhost" migrate >/tmp/migrate-$M.log 2>&1 || { tail -20 /tmp/migrate-$M.log; exit 1; }) && echo "$h" >"$B/.schema-hash"
    fi
    "$B/env/bin/python" -c 'import hypothesis' 2>/dev/null || uv pip install -q --python "$B/env/bin/python" hypothesis   # property tests (F202)
    cd "$B" && exec bench --site "rental$M.localhost" run-tests --app frappe_rental "$@" ;;
  demo) # sync the working tree into the bench and migrate the test site; the Playwright specs seed their own data
    M="$(major "${1:-}")"; services; as_frappe _demo "$M" ;;
  _demo)
    M="$1"; use_node "$M"; B="$HOME/bench-v$M"
    rsync -a --delete --exclude .git --exclude node_modules --exclude 'frontend/dist' --exclude __pycache__ "$ROOT/" "$B/apps/frappe_rental/"
    (cd "$B" && bench --site "rental$M.localhost" migrate >/tmp/migrate-$M.log 2>&1 || { tail -20 /tmp/migrate-$M.log; exit 1; }) ;;
  manual) # sample data + figures of the manual (website/public/figures), English UI
    M="$(major "${1:-}")"; services; as_frappe _demo "$M"
    ( use_node 16; cd "$ROOT/frontend" && yarn install --frozen-lockfile && yarn build )
    as_frappe _seed "$M"; as_frappe _serve "$M"
    use_node 16; cd "$ROOT/e2e" && yarn install --frozen-lockfile
    rc=0; PW_CHROMIUM="${PW_CHROMIUM:-/opt/pw-browsers/chromium}" BASE_URL=http://127.0.0.1:8000 node "$ROOT/scripts/manual_shots.js" || rc=$?
    as_frappe _stop "$M"; exit $rc ;;
  _seed)
    M="$1"; use_node "$M"; B="$HOME/bench-v$M"
    (cd "$B" && bench --site "rental$M.localhost" execute frappe_rental.services.setup.sample_data.seed_demo) ;;
  shots) # the app tree is root's, so root builds the frontend and runs Playwright; the frappe user seeds and serves
    M="$(major "${1:-}")"; services; as_frappe _demo "$M"
    ( use_node 16; cd "$ROOT/frontend" && yarn install --frozen-lockfile && yarn build )
    as_frappe _serve "$M"
    use_node 16; cd "$ROOT/e2e" && yarn install --frozen-lockfile
    rc=0; PW_CHROMIUM="${PW_CHROMIUM:-/opt/pw-browsers/chromium}" FRAPPE_MAJOR="$M" BASE_URL=http://127.0.0.1:8000 npx playwright test --trace off || rc=$?
    as_frappe _stop "$M"
    echo "Screens in $ROOT/e2e/screens (smoke-<screen>-$M.png)"; exit $rc ;;
  _serve)
    M="$1"; B="$HOME/bench-v$M"; use_node "$M"
    rsync -a --delete "$ROOT/frappe_rental/public/" "$B/apps/frappe_rental/frappe_rental/public/"
    rsync -a --delete "$ROOT/frappe_rental/www/" "$B/apps/frappe_rental/frappe_rental/www/" 2>/dev/null || true
    mkdir -p "$B/sites/assets"; [ -s "$B/sites/assets/assets.json" ] || echo '{}' >"$B/sites/assets/assets.json"
    ln -sfn "$B/apps/frappe_rental/frappe_rental/public" "$B/sites/assets/frappe_rental"
    cd "$B" && { nohup bench --site "rental$M.localhost" serve --port 8000 >/tmp/serve-$M.log 2>&1 </dev/null & echo $! >/tmp/serve-$M.pid; }
    for _ in $(seq 30); do curl -sf -o /dev/null http://127.0.0.1:8000/api/method/ping && break; sleep 2; done ;;
  _stop) kill "$(cat /tmp/serve-$1.pid)" 2>/dev/null || true ;;
  lint)
    command -v ruff >/dev/null || uv tool install ruff >/dev/null
    cd "$ROOT" && ruff check . && ruff format --check . ;;
  frontend)
    use_node 16; cd "$ROOT/frontend" && yarn install --frozen-lockfile && yarn build ;;
  *) sed -n 2,11p "$0"; exit 1 ;;
esac
