---
title: "Developer setup"
---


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

Composite indexes for these paths live in `frappe_rental/services/setup/indexes.py` and are applied on migrate.

Measured 2026-11-26 (100k bookings, 500 units): `is_available` p50/p95 0.7/0.8 ms on v15 and 0.4/0.6 ms on
v16; `search` p50/p95 221/251 ms on v15 and 184/215 ms on v16. The invoicing target is not measured yet.

## Property-based and mutation tests (F202, F203)

- `tests/test_properties.py` states laws for pricing (a longer rental never costs less, discounts never exceed the base, totals add up) and availability (`peak_load` agrees with a brute-force count). It uses Hypothesis, derandomized so a failure reproduces. `pip install hypothesis` in the bench env (`cloud-bench.sh test` and CI do it); without it the module skips.
- `scripts/mutation_check.py` changes one operator or constant at a time in a service file and checks that the tests notice. Example: `python scripts/mutation_check.py --target frappe_rental/services/core/rounding.py --runner "scripts/cloud-bench.sh test 16 --module frappe_rental.tests.test_rounding" --limit 8`. Survivors are untested behaviour: add a test, as done for the default precision of `round_amount`. The workflow `mutation.yml` runs pricing, proration and rounding monthly and on demand (not on pull requests, it is slow), and may fail without blocking anything.

## One command setup (F205)

`scripts/dev-up.sh [15|16]` takes a fresh checkout to a running site: it installs the bench CLI if missing, runs `bench-setup.sh`, loads demo data on its own site `demo<major>.localhost` (never the test site, F330), builds the frontend and prints how to start. Safe to run again. Needs MariaDB and Redis reachable (see the prerequisites above).

In VS Code or GitHub Codespaces, "Reopen in Container" does it all: `.devcontainer/docker-compose.yml` starts MariaDB and two Redis services, with image tags taken from `ci/versions.yml` by `scripts/devcontainer_env.py` (written to the git-ignored `.devcontainer/.env`), then `postCreateCommand` runs `scripts/dev-up.sh`. Set `DEV_MAJOR=15` on the host to build against v15. The container setup was not run in the cloud sandbox (no Docker there); the scripts are covered by `test_dev_scripts`.

## Storybook (F206)

`cd frontend && yarn storybook` opens the shared components (page header, status badge, tip, swipe row, signature pad, offline banner, undo toast) at http://localhost:6006, with toolbar switches for right-to-left and the high-contrast theme. `yarn build-storybook` writes a static copy to `frontend/storybook-static` (git-ignored); the CI lint job runs it so a broken story fails the build. Add a `Name.stories.js` next to a component to add one. The stories are not part of the app bundle. The prop-table generator is switched off because it fails on frappe-ui's ListView.

## Releasing (T60)

1. All tasks ticked in `website/src/content/docs/reference/tasks.md`, CI green on v15 and v16, `python scripts/extract_messages.py --check ar` clean.
2. Set `__version__` in `frappe_rental/__init__.py` and add a heading for it in `CHANGELOG.md` (`tests/test_release.py` checks both).
3. Upgrade check: on a bench with the previous tag installed, `git checkout <new>`, `bench --site <site> migrate`, then run the test suite. Every migrate runs `install.after_migrate` (the same steps as `after_install`, idempotent, covered by a test; the custom field sync is skipped when `CUSTOM_FIELDS` did not change). There are no data patches: schema changes are DocType JSON only.
4. Packaging: `cd frontend && yarn install --frozen-lockfile && yarn build` produces `public/frontend` and `www/rental.html` (both git-ignored build output), so Marketplace and Frappe Cloud builds must run `bench build --app frappe_rental` or the frontend build before packaging. Check `pyproject.toml` bounds against `ci/versions.yml`.
5. Tag `v1.0.0` on main (`git tag -a v1.0.0 -m "v1.0.0"` and push the tag). Earlier tags `v0.1.0` (phase 3) and `v0.2.0` (phase 4) are only added if wanted for history.
6. Next major: keep the next-major CI job as allowed-to-fail until its tests pass, then promote it to the matrix in `ci/versions.yml`.

## Working in several threads
- Take a feature that is still unticked. To avoid clashes, tell the others which ids you take (one line in the PR or the project chat). Do not edit the same feature twice.
- Branch from the PR branch head, push small commits to it, or push to your own `claude/...` branch and let the main thread merge. Always `git fetch && git merge` before pushing; never force-push.
- Conflicts to expect: `website/src/content/docs/reference/tasks.md` (tick lines), `frappe_rental/services/setup/permissions.py` MATRIX, `rental/workspace/rental/rental.json`, `translations/ar.csv`, `api/booking.py` imports. Resolve by keeping both sides.

## Run tests locally first
Run `scripts/cloud-bench.sh setup 16` once (and `15`), then `scripts/cloud-bench.sh test <15|16> --module <module>` and `lint` before every push. Details in CLAUDE.md, section "Local test bench in the cloud sandbox".

## Loop for each feature
1. Implement in `services/`, thin API in `api/`, DocType JSON for schema. User-facing strings in `_()`.
2. Add a test. Add the new strings to `frappe_rental/translations/ar.csv`.
3. `scripts/cloud-bench.sh test 16 --module ...` (and 15), then `ruff check --fix . && ruff format .` (run both, check the output before committing), then `python scripts/extract_messages.py --check ar`.
4. Tick the id in `website/src/content/docs/reference/tasks.md` with a short note on what is deferred.
5. Commit with the two trailers (Co-Authored-By and Claude-Session), push, then read CI: `gh api repos/BishoyGH/Frappe-Rental/commits/<sha>/check-runs`; job logs via `gh api repos/BishoyGH/Frappe-Rental/actions/jobs/<id>/logs`; re-run with `POST .../actions/runs/<id>/rerun-failed-jobs`.

## Gotchas learned
- `FrappeTestCase` rolls back per class, not per test: use unique dates and names, and clean up rules or records a test creates (a stray booking on 2026-08 broke a list-order test).
- Test classes that reuse other fixtures need the helper methods copied the way `test_consolidated.py` does (`_tax_template`, `make_fixtures`, `monthly_booking`).
- `test_security`: every whitelisted method names its HTTP methods; verb-prefixed names (cancel, change, sign, finish, start, save, mark_read, install_presets, request) are POST-only; guests need a rate limit and an entry in `GUEST_METHODS`.
- `scripts/cloud-bench.sh test` takes one `--module` per call. In the cloud sandbox `apt` hangs on plain http: switch `/etc/apt/sources.list.d/ubuntu.sources` to `https://` before `setup`.
- A new DocType needs: a row in the permissions MATRIX that matches its JSON, a link in the Rental workspace JSON.
- Rental Event Log `event` is a Select: add new event names to its options.
- v16 rejects SQL function strings in `get_list` fields.
- Rental Type has a minimum duration; the T18 test type needs 1 day.
- One e2e test (`settings alert rules show the defaults`) failed once on v15 and passed on re-run: treat as flaky, re-run before changing code.

## Patches and uninstall

- `frappe_rental/patches.txt` is ready and empty: add one dotted path per line under `[pre_model_sync]` or `[post_model_sync]` only for data changes. Patches must be idempotent. Schema changes are DocType JSON only.
- `bench uninstall-app frappe_rental` runs `services/setup/uninstall.py`, which removes our custom fields, print formats, notifications, roles, accounting dimension and workspace (`tests/test_uninstall.py`).
- Every whitelisted endpoint in `api/` calls a guard from `frappe_rental/permissions.py` (`require_signed_in`, `require_staff`, `require_admin`, `require_roles`, `require_perm`); `tests/test_endpoint_guards.py` fails otherwise. Every `ignore_permissions=True` needs a comment (`tests/test_ignore_permissions.py`).

## Layout of `services/`
`frappe_rental/services/<group>/<module>.py`, one group per app module (`core`, `contracts`, `billing`, `operations`, `guarding`, `cleaning`, `machines`, `setup`). Put a new service in the group of the module it belongs to. Helpers shared by several services go in `services/_common.py`. Preset and report-pack group data is in `frappe_rental/rental/presets/data/`.

## Docs website

`website/` is an Astro Starlight site published to GitHub Pages by `.github/workflows/website.yml`. `npm run sync` regenerates its pages from `docs/`, `screens/` and `website/content/course`. Run `cd website && npm ci && npm run dev`. Changes under `website/` do not trigger app CI.
