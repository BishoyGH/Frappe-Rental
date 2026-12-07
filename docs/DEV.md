# Development guide

## Supported toolchain per Frappe major

Values come from `ci/versions.yml` (single source of truth, each value cites its upstream source). Do not copy them into other files; update the YAML and this table together.

| | Frappe/ERPNext v15 | Frappe/ERPNext v16 |
|---|---|---|
| Branch | `version-15` | `version-16` |
| Python | 3.11 (supports 3.11 to 3.14) | 3.14 |
| Node | 18 | 24 |
| MariaDB | 10.6 | 11.8 |
| Redis | 6.2 | 6.2 |

Notes:
- MariaDB: Frappe v15 warns outside 10.6 to 10.8; v16 warns above 11.8. CI uses the versions in the table.
- Redis: the table follows the `frappe_docker` reference stack. Official docs do not set a hard minimum.
- App bounds for `pyproject.toml` (T01): `frappe>=15,<17`, `erpnext>=15,<17`, Python `>=3.11`, declared through `[tool.bench.frappe-dependencies]`. ERPNext v15 itself needs Frappe >=15.111, v16 needs >=16.60.
- The app targets the lowest Python (3.11), so ruff uses `py311`.

Dev environment setup (two benches) is added by T00B.

## Two benches side by side

```
scripts/bench-setup.sh 15   # ~/bench-v15, site rental15.localhost
scripts/bench-setup.sh 16   # ~/bench-v16, site rental16.localhost
scripts/test-both.sh        # run the app tests on both, non-zero if either fails
```

The script reads branches, Python and Node from `ci/versions.yml`. Optional env: `SITE`, `ADMIN_PASSWORD`, `DB_ROOT_PASSWORD`, `BENCH_DIR_V15`, `BENCH_DIR_V16` (for the test helper). Prerequisites: `bench` CLI, git, running MariaDB (10.6 for v15, 11.8 for v16; use separate servers or ports, or one 10.6-compatible server for dev) and Redis, plus `nvm` and the required Python. The app is installed once `pyproject.toml` exists (T01). 

Verified 2026-11-25 in a Linux sandbox (Ubuntu 24.04, MariaDB 10.11 for both, Redis, Python 3.11/3.14, Node 18/24 from nodejs.org): Frappe/ERPNext v15.128/15.127 and v16.61, `install-app frappe_rental`, `migrate` and `run-tests --app frappe_rental` all pass on both. Gotchas found:
- Run `bench` as a non-root user; it refuses root.
- `bench get-app erpnext` needs the full URL (`https://github.com/frappe/erpnext`); the bare name failed behind the proxy.
- Each Node version needs its own `yarn` (`npm i -g yarn@1`). Set `SKIP_ASSETS=1` to skip the JS build when only backend tests matter.
- Install `cron` (bench calls `crontab`), `mariadb-server`, `libmariadb-dev`, `build-essential`, `pkg-config`.
- Set the utf8mb4 settings in the MariaDB config (`character-set-server=utf8mb4`, `collation-server=utf8mb4_unicode_ci`, `character-set-client-handshake=FALSE`).
- v15 `yarn install` could not fetch a GitHub tarball through the sandbox proxy (not an app issue); the sandbox used a no-op yarn shim, so JS assets were not built on v15 there.
- Not yet verified: MariaDB 10.6 / 11.8 exact versions, and the JS asset build on v15.

## Staff app (frontend)

The staff app lives in `frontend/` (Vue 3, `frappe-ui`, Vite 5) and is served at `/rental`.

```
cd frontend && yarn install --frozen-lockfile
yarn dev            # proxies API calls to the bench site on port 8000
yarn build          # writes frappe_rental/public/frontend and frappe_rental/www/rental.html
bench --site <site> execute frappe_rental.tests.e2e_fixtures.setup   # data the Playwright specs use (idempotent)
cd ../e2e && yarn install && BASE_URL=http://127.0.0.1:8000 yarn test   # Playwright smoke (Node >=20)
```

`bench build` runs the root `package.json` build script, so a normal bench build also builds the app.
The built files are not committed. Guests are redirected to `/login`; users need a Rental role (or System Manager).

## Demo data and acceptance scenarios

Demo data and `run-tests` must not share a site: demo rows make timesheet and block tests fail. `scripts/demo-site.sh [15|16]` creates `demo<major>.localhost` (with `allow_tests` off) and seeds it; `rental-demo` warns when run on a site that allows tests. In the cloud sandbox `scripts/cloud-bench.sh demo 16` does the same, and `scripts/cloud-bench.sh shots 16` also builds the frontend, serves the demo site and runs `e2e/quality-smoke.spec.js` (F328), which opens every sidebar screen from `frontend/src/nav.js`, fails on page errors or 5xx API calls and writes `e2e/screens/smoke-<screen>-<major>.png`.

```
bench --site <site> rental-demo [--with-bookings] [--basic]   # every preset; --basic = Device and Apartment only
bench --site <site> rental-seed <small|hotel|equipment|load> [--count N]   # seed profiles (F204); load defaults to 100000 bookings and takes hours
```

This installs the type presets and creates a demo location, rate cards, a Device item with three serialised units, an Apartment item with two units and two customers. Running it again creates nothing new. The Phase 1 acceptance scenarios live in `frappe_rental/tests/test_scenarios.py`:
- a 3-day Device rental, booked, confirmed, Sales Order and invoice;
- a 1-month Apartment that needs a signed contract, then is invoiced and cancelled.

They run in the normal test suite on both versions.

## Performance targets (T55)

Measured with `frappe_rental.perf.load.run` (see its docstring) on a site with 100,000 bookings over
500 units, on each supported major:

| Path | Target |
| --- | --- |
| `availability.is_available` for one unit | p95 under 50 ms |
| `search.search` over one type, 3-day window, 50 results | p95 under 500 ms |
| Daily invoicing job, 1,000 due rows | under 5 minutes |

Composite indexes for these paths live in `frappe_rental/services/indexes.py` and are applied on migrate.

Measured 2026-11-26 (100k bookings, 500 units): `is_available` p50/p95 0.7/0.8 ms on v15 and 0.4/0.6 ms on
v16; `search` p50/p95 221/251 ms on v15 and 184/215 ms on v16. The invoicing target is not measured yet.

## Property-based and mutation tests (F202, F203)

- `tests/test_properties.py` states laws for pricing (a longer rental never costs less, discounts never exceed the base, totals add up) and availability (`peak_load` agrees with a brute-force count). It uses Hypothesis, derandomized so a failure reproduces. `pip install hypothesis` in the bench env (`cloud-bench.sh test` and CI do it); without it the module skips.
- `scripts/mutation_check.py` changes one operator or constant at a time in a service file and checks that the tests notice. Example: `python scripts/mutation_check.py --target frappe_rental/services/rounding.py --runner "scripts/cloud-bench.sh test 16 --module frappe_rental.tests.test_rounding" --limit 8`. Survivors are untested behaviour: add a test, as done for the default precision of `round_amount`. The workflow `mutation.yml` runs pricing, proration and rounding monthly and on demand (not on pull requests, it is slow), and may fail without blocking anything.

## One command setup (F205)

`scripts/dev-up.sh [15|16]` takes a fresh checkout to a running site: it installs the bench CLI if missing, runs `bench-setup.sh`, loads demo data on its own site `demo<major>.localhost` (never the test site, F330), builds the frontend and prints how to start. Safe to run again. Needs MariaDB and Redis reachable (see the prerequisites above).

In VS Code or GitHub Codespaces, "Reopen in Container" does it all: `.devcontainer/docker-compose.yml` starts MariaDB and two Redis services, with image tags taken from `ci/versions.yml` by `scripts/devcontainer_env.py` (written to the git-ignored `.devcontainer/.env`), then `postCreateCommand` runs `scripts/dev-up.sh`. Set `DEV_MAJOR=15` on the host to build against v15. The container setup was not run in the cloud sandbox (no Docker there); the scripts are covered by `test_dev_scripts`.

## Storybook (F206)

`cd frontend && yarn storybook` opens the shared components (page header, status badge, tip, swipe row, signature pad, offline banner, undo toast) at http://localhost:6006, with toolbar switches for right-to-left and the high-contrast theme. `yarn build-storybook` writes a static copy to `frontend/storybook-static` (git-ignored); the CI lint job runs it so a broken story fails the build. Add a `Name.stories.js` next to a component to add one. The stories are not part of the app bundle. The prop-table generator is switched off because it fails on frappe-ui's ListView.
