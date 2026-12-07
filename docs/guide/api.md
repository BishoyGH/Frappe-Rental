# API

All endpoints are whitelisted methods under `frappe_rental.api.*`, called as
`/api/method/frappe_rental.api.<module>.<method>` with a Frappe API key or session. The full reference, with
parameters and responses, is [`docs/openapi.json`](../openapi.json) (generated from the v1 code).

- Every method checks permissions; customers only see their own bookings and contracts.
- Create, check-out, check-in and payment calls accept an `Idempotency-Key` header (kept 24 hours); retrying
  with the same key returns the first result.
- Create calls are rate limited (60 per minute per IP).
- Events (booking confirmed, invoice created, contract signed, and so on) are listed in
  [`docs/EVENTS.md`](../EVENTS.md) and can drive Notifications or webhooks.

Groups: availability and pricing, booking lifecycle, payment, contract and signing, maintenance visits,
provider slots and schedule, metering, housekeeping, waitlist, dashboard, setup and import.

## Public API v1 with keys (for other systems)

A small, stable API for partners and websites, separate from the staff API above: `frappe_rental.api.v1.*`.
Make a key in the app under **API access** (Rental Admin or System Manager), choose its scopes, a limit per
minute and an optional expiry, and send it in the `X-Rental-Api-Key` header. The key is shown once; rotating it
makes the old one stop at once. A key acts as the user you choose, so that user's permissions apply on top of the
scopes.

| Scope | Allows |
| --- | --- |
| `catalogue:read` | `v1.catalogue`: published items, with prices when dates are given |
| `availability:read` | `v1.availability`: free units for a period, cheapest first |
| `bookings:read` | `v1.bookings`, `v1.booking`: read bookings the user may read |
| `bookings:write` | `v1.create_booking`: a draft or held booking (send `Idempotency-Key`) |

`v1.usage` (any valid key) returns that key's calls per day. Refusals: 401 (no, wrong, off or expired key), 403
(scope or permission), 429 (per-minute limit). Calls and refusals are counted per key and day.

The description of this API is generated from the code: [`docs/openapi.json`](../openapi.json) (OpenAPI 3.1, also
served at `/api/method/frappe_rental.api.v1.openapi_spec`) and a TypeScript client,
[`clients/typescript/rental-api.ts`](../../clients/typescript/rental-api.ts). After changing `api/v1.py` run
`python scripts/gen_openapi.py` (with the bench's Python); a test fails when the files are out of date, and
another calls every operation and checks the answer against its schema.

## Secrets rotation

**API access** also lists every stored secret (payment gateway keys in Rental Settings, webhook signing secrets,
API keys) with the date it was last changed. Saving a new value in Rental Settings records the change. Secrets
older than *Remind to rotate secrets after (days)* (default 180, 0 = off) are marked red and Rental Admins get a
reminder once a week. Webhook secrets and API keys can be replaced from the page; a gateway key is replaced in the
gateway's dashboard and pasted into Rental Settings.

## Performance and archive

- Availability searches cache the list of free units in Redis; any booking, block, unit, item or type change
  invalidates it. Prices are always computed live.
- The staff search box also finds near matches (typos, other Arabic spellings).
- **Archive finished bookings** (Rental Settings, days after the booking ends, 0 = off): a daily job moves closed,
  cancelled and no-show bookings, with their handovers, deposits, payments and messages, to a cold table. A booking
  with an invoice, contract visit or loyalty points stays live. The Archive page reads and restores them.
- `ci/perf-budget.json` holds the load-test size and p95 limits; the Perf budget workflow (weekly, on demand, or a PR
  labelled `perf`) fails when a path is over its limit. Locally: `bench --site <site> execute frappe_rental.perf.budget.run`.
