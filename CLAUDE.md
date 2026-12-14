# Frappe Rental: instructions for Claude Code

App `frappe_rental` extending ERPNext, supporting **Frappe and ERPNext v15 and v16** with one codebase. Generic rental engine: anything can be rented (resources and services).

## Where the docs live
All documentation is the user manual on the website, in `website/src/content/docs/manual/` (English only). There are no Markdown docs elsewhere and no engineering docs. The manual is being rewritten with the app (native-first rewrite, steps R1 to R8); after a UI change update the manual. The website build fails when a sidebar entry is missing from the screen reference. Rules for v15 and v16 are the section below.

## How to work a task
- Work one small, well-scoped task at a time. The backlog is the owner's list in the project, not a file in the repo.
- Branch `task/<id>-<slug>` from `develop`. One PR per task, small and reviewable. Title `T<id>: <summary>`.
- Definition of done: acceptance criteria met, tests written and passing **on both v15 and v16**, `ruff` and pre-commit clean, CI matrix green, docs updated, no TODOs left without a linked task.
- If the plan is ambiguous or a decision is missing, stop and ask.

## Version compatibility rules (v15 and v16)
- Code must work unchanged on both majors. Do not write anything that only one supports.
- Use only documented public Frappe and ERPNext APIs. No private helpers, no monkey patching, no core overrides.
- All version-specific code lives in `frappe_rental/compat/`. Business code imports from `compat` and never checks versions itself. Prefer feature detection over version numbers. Every shim has a docstring (versions covered, removal condition) and a test.
- Versions of Python, Node, MariaDB and Redis come only from `ci/versions.yml`. Do not hard-code them in other files.
- Reproduce and test failures on both versions before fixing. If a fix is needed on one version only, gate it in `compat` and keep the other path covered.
- The frontend is bundled with the app (Vue 3 + `frappe-ui`) and talks only to `frappe_rental.api.*`. Do not depend on desk globals such as `cur_frm` from the SPA.
- New deprecation warnings from our code fail CI.
- When a task touches ERPNext fields or behaviour that differ between versions, add or extend a compat helper first.

## Engineering rules
- Business logic lives in `frappe_rental/services/` as plain, unit-testable Python. DocType controllers stay thin. API methods only validate, permission-check and call services.
- Never override ERPNext core controllers. Use hooks, custom fields (fixtures) and links.
- All money uses Frappe currency fields and `flt` with precision; never floats in comparisons. Datetimes stored UTC, shown in the Location timezone.
- Every whitelisted method checks permissions (`frappe.has_permission`) and validates input. No `ignore_permissions=True` without a comment and a test.
- Every user-facing string wrapped in `_()`. No hard-coded company, account or item names; read from Rental Settings.
- Anything with side effects on other documents is idempotent (safe to run twice) and runs in a transaction. Concurrency-sensitive code (availability, billing) has a test.
- Migrations: patches are idempotent; schema changes via DocType JSON only.
- Tests: `FrappeTestCase`, fixtures built in code, no reliance on demo data. Target 85% coverage on `services/`.
- Frontend follows the mockups (Frappe UI look). No custom design system.
- Commits: small, imperative. Never commit secrets.

## Local test bench in the cloud sandbox (use this before pushing)
Sandbox threads run as root on Ubuntu 24.04 with apt, uv and Node reachable, but no Docker. `scripts/cloud-bench.sh` builds a real bench (distro MariaDB 10.11, Redis, ERPNext, this app) as a `frappe` user, backend-only.
```
scripts/cloud-bench.sh setup 16      # once per sandbox: ~1m45s (v15 the same); safe to re-run
scripts/cloud-bench.sh test 16 --module frappe_rental.tests.test_availability   # ~10s; syncs the working tree, migrates only if DocType/patch/hook files changed
scripts/cloud-bench.sh test 15       # whole suite ~2 min; run before pushing code that touches shared logic
scripts/cloud-bench.sh lint          # ruff check + format check, instant
scripts/cloud-bench.sh frontend      # yarn install + build, ~40s
```
- Run the targeted module(s) you touched on v16 and v15, then the full suite once per batch. Push only when they are green; this replaces fix-by-CI loops.
- Docs-only changes need no test run.
- Before pushing UI changes run `scripts/cloud-bench.sh frontend` (lint, build, bundle budget: entry 90 kB gzip).
- `scripts/dev-up.sh` and `.devcontainer/` need Docker and are not run in CI or the sandbox: treat them as untested.
- Known local-only difference: `TestConcurrentBooking.test_parallel_bookings_one_wins` can fail here (MariaDB 10.11 vs the 10.6/11.8 in CI); treat CI as the authority for it.
- JS deps are skipped during bench creation (the proxy blocks codeload.github.com); backend tests do not need them.

## Commands
```
bench get-app frappe_rental <path>; bench --site rental.localhost install-app frappe_rental
bench --site rental.localhost run-tests --app frappe_rental
ruff check . && ruff format --check .
cd frontend && yarn && yarn dev | yarn build
```
Create one bench per supported major (see `website/src/content/docs/reference/dev.md`, task T00B) and run tests on both.
