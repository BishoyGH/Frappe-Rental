# Frappe Rental

Rental engine for ERPNext: rent resources and services, take bookings, sign contracts and invoice on a schedule.

The app is being rewritten to build on native Frappe and ERPNext documents wherever they can do the job. The state before the rewrite is tagged `legacy-v0`. Decisions: `website/src/content/docs/manual/14-native-swap-decisions.md`.

## Supported versions

Frappe and ERPNext **v15 and v16** from one codebase. Versions of Python, Node, MariaDB and Redis are in `ci/versions.yml`.

## Install

```
bench get-app https://github.com/BishoyGH/Frappe-Rental
bench --site <site> install-app frappe_rental
```

ERPNext must be installed on the site first.

## What is in the app now

- Rental types, items, units, rate cards, seasons and blocks.
- The availability engine (overlap checks, buffers, holds, overbooking), pricing with proration and rounding, cancellation policies.
- Bookings, handover and return, deposits, billable events, invoicing and billing schedules.
- Contracts with terms, allocations, amendments and renewal.
- A minimal staff app at `/rental` (shell only; the screens return in later steps).

## Develop

See `CLAUDE.md` and `scripts/cloud-bench.sh`.
