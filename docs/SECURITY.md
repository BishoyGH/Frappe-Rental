# Security review (T38)

Checked at the end of phase 3. Re-run before each release (T56 goes deeper).

## Guests

Only six methods allow guests, and each is rate limited per IP: `checkout.extras`, `checkout.start`, `public.items`, `public.quote`, `public.calendar` and the payment webhook (`payment.stripe_webhook`, which verifies an HMAC signature with a 5 minute window). `tests/test_security.py` fails if another guest method appears or one loses its limit.

## Customers

Customers are Website Users with no desk rights. Every portal and checkout method resolves the booking or contract through `checkout.own_booking` or `contract_views.customer_contract`, which answer "not found" for anyone else's record, so ids cannot be probed. Server steps that need ERPNext rights run in `checkout._as_system()`, only after that check. Draft and in-review contracts are never shown to customers. Downloads (invoices, signed contracts) are limited to the booking's own documents.

## Staff

Every desk and staff-app method checks `frappe.has_permission`. The role matrix lives in `services/permissions.py`. Alert rules need write access to Rental Settings.

## HTTP verbs and CSRF

Every whitelisted method names its HTTP verbs. Methods that change data are POST only, so Frappe's CSRF check applies. Fixed in this pass: `booking.cancel`, `deposit.request` and `setup.install_presets` accepted GET.

## Rate limits

Guest endpoints as above. Customer writes (`portal.change`, `portal.cancel`, signing, OTP requests) and downloads are limited per user. Online payments are idempotent per attempt, and a webhook for a paid payment changes nothing.

## Data and secrets

Stripe keys are Password fields (encrypted). No secrets in the repository. SQL uses parameters. The only f-strings in SQL are doctype table names taken from constants. `ignore_permissions=True` is used in 65 places, each with a comment saying why and covered by an ownership test.

## Dependencies

`yarn audit` (runtime): the high advisory in `@vue/server-renderer` is fixed by upgrading `vue` to 3.5.46. Two moderate advisories remain, both inside `frappe-ui` (echarts XSS, postcss-selector-parser CPU use at build time). We render no user supplied echarts options and the parser runs only in the build, so they are accepted until frappe-ui updates. Python: the only runtime dependency is `pyqrcode`, also a Frappe dependency.

## Input fuzzing and PII (T56)

`tests/test_fuzz.py` throws hostile values (SQL and script strings, huge or null input, wrong types, bad dates) at every guest endpoint, against both a missing and a real published item. Findings fixed: blank or unparsable dates and non-text customer details raised bare Python errors; they now give a clear validation message. Dates go through one checked helper (`services/booking.moment`).

Personal data we hold: customer name, email, phone (Customer, Contact, User), signature audit fields (IP, browser) on contracts, payment references. None is written to logs; the event payload carries ids and totals, not contact details. Error logs are written only for failed staff alerts and carry no customer data. Guests never receive another person's data: portal reads are ownership checked and answer "not found" otherwise.

CI now runs a dependency audit (fails on high findings) and a secrets scan in the lint job.

## Penetration-test checklist (F180)

Run before each release and after any change to guest, portal, payment or webhook code. The automated part is the
`ZAP scan` workflow (`.github/workflows/zap.yml`, weekly and on demand); the manual part below covers what a scanner
cannot judge. Record the date, version and findings in the release notes.

### Automated: OWASP ZAP

- **Baseline scan** of the public pages (`/rental`, `/rental/book`, public item pages, the quote and verify pages): passive checks for missing headers, cookies without flags, leaked versions, mixed content.
- **API scan** of `docs/openapi.json` (the `/api/v1` gateway) with the sandbox site: injection, wrong content types, error leaks.
- Failing rules (FAIL) fail the job; warnings are reported in the artifact `zap-report`. Rules we accept are in `ci/zap-rules.tsv`, each with a reason. Add a rule there only with a reason; do not widen it to silence a real finding.
- The scan runs against a throw-away bench seeded with demo data. Never point it at a production site.

### Manual checklist

Guest endpoints (each must be rate limited; `tests/test_security.py` fails on a new one):

| Method | Check |
|---|---|
| `checkout.extras`, `checkout.waiver_offer`, `checkout.start` | Try another customer's email (must say "sign in", never reveal the account), huge quantities, negative prices, past dates, dates far in the future, HTML in names. |
| `public.items`, `public.quote`, `public.calendar` | Filter injection, huge page sizes, unpublished items, hidden prices. |
| `quote.view_by_token`, `quote.respond_by_token` | Guess or reuse tokens, accept twice, accept an expired quote. |
| `contract.verify_signed` | Wrong code, wrong contract, upload a different file, hammer the endpoint. |
| `payment.stripe_webhook`, `payment.tap_webhook` | Missing or stale signature, replayed event, paid twice, amount that differs from the invoice. |
| `ical.feed` | Feed token for another unit or customer, token after revoke. |
| `health.check` | Reveals no versions, hostnames or paths. |
| `v1.openapi_spec`, `v1.catalogue`, `v1.availability`, `v1.bookings`, `v1.booking`, `v1.create_booking`, `v1.usage` | Missing, revoked or expired API key, key scope too small, key of another customer, rate limit, replayed idempotency key with different data. |

Accounts and sessions:

- Customer A cannot read or change customer B's booking, contract, invoice, document, credit or issue (swap ids in every portal call; answers must be "not found").
- A portal user cannot open the staff app APIs; a staff role without Rental rights gets "not permitted".
- Signing codes expire, are single use, and lock after repeated failures. Magic links expire.
- Logout ends the session; password reset links do not leak the account.

Data handling:

- Uploads: wrong type, huge file, script in an SVG or PDF name, path in the filename, files of another booking.
- Stored text (notes, messages, issue text, names) is escaped everywhere it is shown, including emails and PDFs.
- No secrets, tokens or personal data in logs, error pages, URLs or webhook payload samples.
- CSV and report exports: a cell starting with `=`, `+`, `-` or `@` is neutralised.
- Webhooks we send: target cannot be a private address (SSRF), secret is sent as a signature only.

Platform:

- Response headers on the public pages: `Content-Security-Policy` (or `frame-ancestors` for the embed route), `X-Content-Type-Options`, `Referrer-Policy`, `Strict-Transport-Security` on https.
- `bench` secrets rotated as in `docs/SECURITY.md` and the System status "Secrets" report; `developer_mode` is off in production.
- `yarn audit` and `pip` dependency audit are clean (CI fails on high findings).
- Backups restore into a fresh site and the restored copy passes `health.check`.

### Findings log

| Date | Version | Finding | Status |
|---|---|---|---|
| (none yet: first scan runs when the workflow is first triggered) | | | |
