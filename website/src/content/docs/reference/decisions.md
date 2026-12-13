---
title: "Design decisions"
---


## D1. Rent anything
No fixed list of verticals. Every rentable thing is defined by a user-created **Rental Type** (called "Item type" in the UI) with its own booking rules (resource or service, billing units, min/max duration, buffers, deposit, cancellation policy, required steps) and **custom fields** added in the UI (Frappe Custom Field / child table, no code). The types named in `PLAN.md` (apartment, hotel room, device, storage, photographer, maintenance contract) ship only as **presets** to copy from, plus examples such as vehicle, boat and event gear. The first release is the generic engine, not a set of verticals. Phase 1 is validated with two presets (Device and Apartment) only as acceptance tests.

## D2. Frappe UI look
The staff app and customer website follow the **Frappe UI** design language (as in Frappe CRM and Helpdesk): gray sidebar with workspace switcher, compact list views, badges, tabbed detail pages with a side panel.
Implementation: a Vue 3 + `frappe-ui` single-page app served at `/rental` (staff, role-gated) and a public Vue/website app at `/rentals` for customers, both talking to the whitelisted REST API in `PLAN.md` section 8. Desk (standard Frappe forms) stays available for setup DocTypes such as Rate Card and Settings. This adds a `frontend/` folder (Vite + frappe-ui) to the layout in section 9 and about 4 weeks to phases 1 and 3.

## D3. Flexibility rules
Anything a business may want to vary is configuration, not code:
- **Rental Settings and Rental Type** hold every toggle (deposit, contract, handover, inspection, buffers, hold time, late fees, tax template, accounts).
- **Per-type workflow**: the booking lifecycle states are fixed internally, but each Rental Type chooses which steps are required (skip Hold, Handover, Return inspection, Contract).
- **Pricing is rule rows**, not hard-coded: any billing unit (minute, hour, day, week, month, year, per use, per km via a metered quantity), tiers, seasons, weekday masks, customer groups, and a custom Python hook (`rental_pricing_hooks` in `hooks.py`) for exotic cases.
- **Custom fields and child tables** on Item type, Item, Unit and Booking, shown in list, form, portal and API automatically (field metadata drives the UI).
- **Document events** (`booking_confirmed`, `handover_done`, `returned`, `cancelled`, `invoice_due`) are exposed as hooks and as Frappe Webhooks and Notifications, so integrations need no fork.
- **Booking modes** per type: exclusive unit (one booking at a time), pooled quantity, capacity (seats/guests), or open-ended (no end date, billed until closed).

## D4. Assets, serial numbers and identification
A **Rental Unit** is the physical or logical thing that gets booked, and it carries identity:
- `unit_code` (auto-series, unique), `barcode` / `qr_code` (generated, printable label), `serial_no` (ERPNext Serial No link when serialised), `batch_no` (optional), `asset` (ERPNext Asset link), `external_ids` (child table: type + value, e.g. IMEI, plate number, MAC, licence, RFID tag, so any identifier works).
- **Identification modes** per Item type: `None`, `Asset` (one Asset per unit), `Serial No` (stock item with serial numbers), `Batch`, `Pooled quantity`. This covers a camera (Serial No or Asset), a building or vehicle (Asset), a tent (pooled), and a service provider (no stock identity).
- **Asset** use: the unit links to an ERPNext Asset; rental income can be tracked per asset through a Cost Center or Accounting Dimension (`Rental Unit`) on invoices; depreciation stays in ERPNext's Asset module; repairs use Asset Repair and Asset Maintenance; check-out/in write **Asset Movement** (issue/receipt) with a rental location; asset status (In Use, In Maintenance) is synced so the same record answers "where is it" for both modules.
- **Serial No** use: for stock items, handover scans or selects the serial, creates a Delivery Note or Stock Entry (Material Issue to a "Rented Out" warehouse), and the return creates a Stock Entry (Material Receipt) back, so stock-ledger history shows exactly which serial was with which customer.
- **Scan-first workflows**: handover and return screens accept barcode, QR or serial input, and the portal/API can look up a unit by any identifier.
- **Rental Unit History** (read-only child list or report): every booking, handover, damage and repair for a unit, searchable by any identifier.

## D5. Accounting choices
Chosen to stay inside standard ERPNext accounting and avoid custom ledger logic.
1. **Revenue**: rental income is recognised on **Sales Invoices**, with a dedicated income account per Item type (default `Rental Income`, overridable per type), set through the Item's income account. Services (photographer, maintenance) use their own income account.
2. **Deposits**: a **liability account** `Customer Deposits (Rental)` (not income). Collected by Payment Entry with the Customer as party (using the "Advance" mechanism or a dedicated account). Never offset against invoices automatically; the settlement step makes the choice explicit.
3. **Deposit settlement**: refund by Payment Entry (Pay), or apply to charges (late fee, damage) with a Journal Entry: Dr Customer Deposits, Cr Rental income / Damage recovery, then refund the remainder. Forfeited deposit is recognised as income (`Deposit Forfeiture Income`).
4. **Prepayments and long stays**: for bookings billed in advance, invoice at confirmation and use **Deferred Revenue** (Item "Enable Deferred Revenue", service start/end dates) so income is recognised over the rental period. Monthly rentals bill each month through Subscription, no deferral needed.
5. **Recurring billing**: ERPNext **Subscription** generates Sales Invoices; Rental Contract stores the plan, so proration and renewals follow standard ERPNext behaviour.
6. **Tax**: one Sales Taxes and Charges template per Rental Type (e.g. VAT on rentals, accommodation tax for hotel rooms, exempt residential leases). Deposits are outside the scope of VAT while held; tax applies when converted to income.
7. **Cancellation and refunds**: cancellation fees are invoiced and any refund is paid by Payment Entry; if an invoice already exists, a **Credit Note** (return invoice) is issued for the refunded part.
8. **Damage and late fees**: separate invoice lines on their own income accounts (`Damage Recovery`, `Late Fee Income`) so reports show them apart from rental revenue.
9. **Cost tracking**: **Cost Center** per location and an **Accounting Dimension** `Rental Item Type` on invoices, so revenue and cost by type and branch come from standard reports (P&L by dimension).
10. **Asset economics**: depreciation and repair costs stay on the Asset; a report joins asset cost and rental revenue per unit (utilisation, revenue, cost, ROI).
11. **Sub-rentals and owner payouts** (property managed for owners): optional later; the Supplier-side is a Purchase Invoice or Journal Entry created from a commission rule. Not in v1.
12. **Multi-currency**: booking uses the Customer's currency and price list; exchange gain/loss is handled by ERPNext on Payment Entry. Deposits are held in the currency received.
13. **Period closing**: a booking never changes posted invoices; changes after invoicing create adjustment invoices or credit notes.
14. **Defaults created at install** (editable): accounts above, Item Group `Rentals`, Warehouse `Rented Out`, Accounting Dimension, Cost Center per Location, tax templates.

Mockups: https://claude.ai/artifact/GWrCpQ4YQmxYKq34oEZmjY

## D-branching (2026-11-25)
Foundation tasks T00A to T00C are stacked as one commit per task on a single branch with one PR, because no `develop` branch exists yet and push access is limited to that branch. Per-task PRs resume once `develop` exists (T01).

## D-accounting-dimension (2026-11-25)
The `Rental Item Type` Accounting Dimension is created in T06 together with the Rental Type DocType it points to, not in T04.

## T14 booking lifecycle (2026-11-26)
- A hold is a saved draft with status Hold; confirming is submitting. Types use the hold step by default (`requires_hold` = 1).
- An expired hold returns to Draft (not Cancelled) so staff can hold it again; a cancelled hold keeps docstatus 0 with status Cancelled.
- Until a Rental Contract doctype exists, `requires_contract` checks a linked ERPNext Contract with `is_signed`.

## D-ui-tests (2026-11-26)
Browser tests use **Playwright**, not Cypress. Frappe core ships Cypress tests, but they target its own desk and test site; Playwright runs headless in CI without extra services, works the same against v15 and v16 benches, and is what `website/src/content/docs/reference/compatibility.md` already names for the smoke suite. The harness is task T16B; later UI tasks add specs to it.

## T16 ERPNext sync (2026-11-26)
- Each booking line is one Sales Order Item with qty 1 and rate = line amount, so ERPNext totals equal the booking's exactly; qty and period go in the description. Charges become items (the Rental Charge's Item, else an auto-made service Item).
- The Sales Order is created and submitted on confirm. The one-off Sales Invoice comes from it on confirm when `auto_invoice` is on, otherwise via `api.booking.make_invoice`.
- Cancel: an unpaid invoice is cancelled, a paid one gets a credit note (the Sales Order is then closed, not cancelled); an uninvoiced Sales Order is cancelled.
- Custom fields are created with `create_custom_fields` on install and migrate instead of fixture files, so they stay idempotent and versioned in code.

## D-phase-prs (2026-11-26)
From T19 on, work is delivered as one pull request per phase, with one commit per task inside it. The PR opens when the phase's last task is done and CI is green on v15 and v16.

## T19 calendar (2026-11-26)
- The calendar moves only draft and held bookings. A confirmed (submitted) booking changes through amendment, which a later task adds.
- A move to another unit is allowed only for a one-item booking and only to a unit of the same item.
- Conflicts are checked in the browser for instant feedback and again on the server, which has the final word.

## D-one-pr (2026-11-26)
All remaining tasks go into one pull request, so Bishoy can run and debug the app from a single branch. It stays a draft while work continues, with one commit per task. This replaces D-phase-prs.

## T20 setup screens (2026-11-26)
- The SPA edits setup records through `api.setup.get_records/get_record/save_record`, which allow only the doctypes and fields each screen names. The item type's custom fields are the only extra keys an Item or Unit form may write.
- Playwright blocks `socket.io` and `favicon.ico` requests. `bench serve` has no socket.io server and is built without website assets, and its error page for those requests leaves a database transaction open. That open transaction blocks the schema change behind a new custom field. Production serves both, so only the test harness needs this.

## D-deposit-journal (2026-11-26, T25)
Deposits move by **Journal Entry**, not Payment Entry. A Payment Entry for a Customer needs a receivable account, and its advance-account options differ between ERPNext v15 and v16. A Journal Entry posts straight to the `Customer Deposits (Rental)` liability on both versions. Each entry carries `rental_deposit` and is listed on the Rental Deposit. Applying a deposit to an invoice credits the customer's receivable against that invoice, so its outstanding amount drops as it would after a payment. VAT on applied or forfeited amounts (D5.6) is not posted automatically yet.

## T33 REST API v1 (2026-11-26)
- Endpoints stay whitelisted methods under `frappe_rental.api.*` (PLAN section 8); the OpenAPI file documents them by hand, since Frappe does not generate one.
- Idempotency keys live in Redis for 24 hours, scoped by user, method and key; a reused key with other arguments returns 409. No new doctype: a lost key only means a retry runs again.
- Rate limits use `frappe.rate_limiter.rate_limit` (same signature on v15 and v16), 60 create calls per minute per IP.
- Payments go through ERPNext Payment Request (`compat.erpnext.make_payment_request`); ERPNext completes it, so there is no rental callback endpoint.

## T35: customer booking flow runs ERPNext side effects as Administrator
Customers (Website Users) have no desk permissions on Rental Booking, Sales Order or Contract, and ERPNext
controllers check the session user's permissions deep inside (item details, price lists). The flow
therefore checks ownership first (`checkout.own_booking`: the booking's customer must be one the user acts
for) and then inserts, holds, signs and submits inside `checkout._as_system()`, which restores the session
user afterwards. Guest sign-up refuses an email that already has an account, so nobody can book as someone
else by typing their address. The flow lives in the staff SPA bundle as public routes rather than a second
bundle, to keep one build.

## T36: payments
Deposits and balances are recorded by staff (deposits through `deposits.collect`, balances as an ERPNext
Payment Entry against the booking's invoice). ERPNext's own Payment Request path (`api.payment.create_request`)
is available for requesting a payment.

## Timesheets (batch X, F251 to F258)
- Draw-down pool: submitted Timesheet hours on a contract's rental project take from the live Provider-time allocation (the booking's own row first), tracked in `Rental Contract Allocation.hours_logged`. It is separate from `capacity_used`, which call-off bookings fill with booked hours, so a visit is not counted twice and the manager sees booked and worked hours apart. Overage hours are billed through the rate rules.
- A Timesheet is processed once (`rental_billed`); the Billable Event of type Timesheet is the record of what was billed.
- Rate rules live in Rental Settings (child table); the most specific row wins: contract, then provider, then rental type. A flat per-visit fee replaces hourly billing for its included hours.
- Approval is a custom field on Timesheet (`rental_approval`); only managers submit an unapproved Timesheet. Rejected entries stay Draft.
- Parts used are Rental Visit Part rows (Stock Entry plus a Parts billable event, once per part), not rows on ERPNext's Timesheet Detail.

## Contracts and booking money (batch Y, F014, F046, F047, F155, F156, F176, F198, F120, F221)
- Mid-stay changes (F014, F046) keep the confirmed booking as it is: the availability row of the line is closed at the change moment and the rest is reserved on the new unit; each change is a Rental Stay Change. An upgrade is a `Upgrade` billable event, a downgrade is customer credit (ledger kind `Adjustment`), both from the booking's own pricing of the rest of the stay.
- Split billing (F047): the booking customer must be one of the payers and is first; their invoice is the booking's own (it keeps the Sales Order link), the others are standalone siblings with the same `rental_payer_group`. Payers can change only until the first invoice exists. Credit notes are not split.
- Signed PDFs (F176): the timestamp is the server clock; the SHA-256 of the PDF is stored on the contract and the public page shows names and times only. A verification code (not the contract name alone) is needed.
- RTL (F198): output is built through `services/setup/rtl.py` inside the customer's language; ad hoc `frappe.sendmail` calls to customers should use `rtl.mail`.
- Inbound email (F120) accepts only mail from an address of the booking's customer; everything else is left untouched.
- Spare parts (F221): stock is issued when the maintenance task is Done, once; visit parts (F258) stay the billable flow.
- Project and Asset (F156): a Project per active contract and `rental_customer` / `rental_contract` marks on Assets; no new accounting entries.
- HR (F155): Leave Application and Shift Assignment are used only when the HR app is installed, checked per doctype.

## Batch Z (2026-12-06)
F108, F159, F166, F167, F079, F212, F215, F138.
- Offline writes (F108, F159) go through `apiWrite`: only network failures are queued; server refusals stay in the banner with the reason and a Discard button. Replays rely on `@idempotent`, so a request that arrived but lost its answer is not done twice. Only handovers and new bookings use it so far; other forms stay online-only.
- Biometric unlock (F167) is a device-local convenience lock (WebAuthn platform authenticator, no server check). The lock screen always offers "Turn the lock off" so a changed fingerprint cannot lock a user out; sign-in is untouched.
- NFC (F166) matches the tag's serial number, stored in `Rental Unit.nfc_tag`; writing tags is out of scope.
- Widget (F079): only origins listed in Rental Settings may frame `/rental/embed`; the hook drops `X-Frame-Options` for that path only. A reverse proxy that adds its own `X-Frame-Options` must be told not to for `/rental/embed`. Payment redirects leave the frame (return pages open in the full page).
- Tour (F212) does not auto-start when `navigator.webdriver` is true, so end-to-end specs are not blocked by the overlay.
- Template gallery (F215) reuses the setup wizard (sample items, idempotent); hotel, cars and studio are new wizard kinds, equipment already existed.
- Dashboards (F138): a layout is an ordered tile list; user layout beats role layout beats default. Layouts only reorder and hide the existing tiles; adding new tile types (charts) is later work.

## Batch AA (2026-12-06)
F148, F149, F208, F181, F184, F183, F185, F178.
- API keys (F148) authenticate through a header (`X-Rental-Api-Key`), not Frappe's `Authorization` header, so they never collide with Frappe's own token and OAuth checks. v1 methods are guest-allowed whitelisted methods whose first act is the key check; the key's user then runs the call. Metering rows are committed straight away (a refused or read-only call would otherwise roll its own count back).
- The OpenAPI file and TypeScript client (F149) are generated from the v1 code and committed; a test keeps them current. The older hand-written staff-API reference was removed (A001).
- Search cache (F181) stores only the free-unit list, never prices. Invalidation is a generation counter bumped on every busy-row, unit, item or type write and again after commit; 120 s expiry as a backstop.
- Fuzzy search (F184) keeps its index in worker memory (rebuilt at most every 30 s per DocType) and returns names only; results are re-read through `get_list`, so permissions apply.
- Archive (F183): a booking moves only if nothing outside the allowed Rental records links to it, found from DocType metadata, so ERPNext links (invoices, orders, projects) keep it live. Deferred: archiving together with invoices. Naming series counters are kept after a delete so numbers are never reused and restore cannot clash.
- Perf budget (F185) runs in its own workflow (weekly, manual, or label `perf`) to protect CI minutes; limits are about 5 times the local numbers at 50,000 busy rows.
- Secrets (F178): the helper never reads or returns secret values; it records when a Password field is saved with a new value and reports age.

## 2026-12-06: batch AB tooling choices
- Property tests use Hypothesis as a test-only dependency installed by CI and the local bench script, not listed in `pyproject.toml` (it is not a runtime need); the module skips itself when missing.
- Mutation testing is a small in-repo script instead of a third-party tool: it needs no extra install, works with `bench run-tests`, and is covered by tests. It runs monthly, not on pull requests, and may fail without blocking.
- Storybook builds with its own Vite config (no frappe proxy or build output), with the prop-table generator removed because it fails on frappe-ui's ListView.
- A placeholder counts as a name for text and date fields in the accessibility lint, but never for selects.
- Dev container and ZAP workflow were written without being able to run Docker in the sandbox; first CI or local run is the check.

## Security guarding rules (F275 to F283, 2026-12-07)
- A guard is rostered only while Active with licence, training certificate and medical certificate all valid on the shift date (Law 86/2015: trained and medically fit). Missing dates count as invalid.
- Roster limits are constants in `services/guarding/guarding.py`: 8 hours rest between shifts of one guard, one rest day in any seven days. Weekly hours above 48 are shown as overtime and not blocked, because overtime is lawful when paid. Change the constants once the executive regulations are confirmed.
- A replacement is a new shift linked to the absent guard; the original shift is kept as Absent so attendance and billing see both.
- An incident is visible to the client only after staff share it (`client_notified`).

## Native first, audit Phase 2 (A009 to A018, 2026-12-07)

Rule (Bishoy): extend native Frappe and ERPNext; keep our own DocType only where native cannot express the rental behaviour. No site has the app installed yet, so replaced DocTypes were deleted with no migration patch.

**Replaced by native**
- **Webhook (A009).** A rental webhook is a Frappe Webhook on Rental Event Log (`after_insert`) with one custom field, `rental_events`, and a validate hook that checks the URL and event names, writes the condition and the JSON body, and turns signing on. Frappe retries three times and logs each try in Webhook Request Log, which the Webhooks page reads. Dropped: Rental Webhook, Rental Webhook Delivery, our `X-Rental-*` headers (now `X-Frappe-Webhook-Signature`), the hourly retry job, the manual retry and test-ping buttons. Frappe's own request log has no attempt counter, so the page shows one row per try.
- **Auto Email Report (A010).** A schedule is an Auto Email Report on the Script Report "Rental Builder Report", whose filter holds the report-builder JSON. Frappe's scheduler, formats (CSV, PDF, HTML, XLSX) and email queue send it. Our hook pins the run-as user to the schedule's owner. Dropped: Rental Scheduled Report, the daily job, the last-error field (see Error Log; the page shows the last Email Queue time).
- **Issue (A011).** Customer reports and cleaning complaints both create a native Issue through `issues.open_issue`. Custom fields: Rental Booking, Rental Unit, photo URL. Dropped: Rental Issue. Archived bookings no longer take their Issues with them.

**Kept, with the reason (bench-checked on v15 and v16)**
- **Rental Quote (A012).** A Quotation is priced from Items at submit and has no availability. Our quote must hold units for N days and take its total from the booking pricing engine, so the quote is a thin record over a held Rental Booking (token page for accept or decline, expiry job). Carrying that on a Quotation would need custom fields for dates, units and the hold plus our own accept path, with ERPNext "Ordered" status fighting ours.
- **Rental Promo Code and Rental Discount Rule (A013).** Pricing Rule and Coupon Code discount ERPNext document lines at transaction time. Our discounts are computed first, on booking duration, lead time and season, and flow into the booking totals, so the Sales Order and Invoice must equal the booking. A native rule on top would discount twice and cannot see duration or lead time.
- **Rental Loyalty Entry (A014).** A Loyalty Point Entry needs a Loyalty Program, an invoice and an expiry date, and ERPNext tiers it by invoice spend. Our points are earned on return, adjusted by hand and redeemed into the credit ledger. Native Loyalty is the better fit only for invoice-spend schemes.
- **Rental Maintenance Plan (A015).** Asset Maintenance needs an Asset; most rental units have none (rooms, people, vehicles by plate). A plan opens a Housekeeping task that blocks the unit's availability, which Asset Maintenance Log does not. Revisit for asset-backed units when asset depreciation is switched on.
- **Rental Approval Request (A016).** It approves an action on an amount (a refund, a discount over the limit, a write-off) that is tied to a reference and used up once. A Workflow moves one document between states and cannot approve an action that has no document state. Booking, contract, amendment and renewal already have their own state machines and roles.
- **Rental Timer, Rental Cash Session, Rental Credit Entry (A017).** Timesheet has only a form timer in the browser; ours is server side, one per user, and logs a Timesheet when stopped. POS Opening and Closing Entry need a POS Profile and POS Invoices; our drawer takes payments against booking invoices and deposits. A native advance is a Payment Entry in money; Credit Entry is an immutable ledger that also holds non-money credit (gift cards, loyalty, referrals).

**Why each other own DocType stays (A018).** Booking, Item, Unit, Type, Location, Package, Season, Occupancy Rule, Stay Rule, Tax Rule, Price Change: the rental model itself (period, unit and availability have no ERPNext equivalent; Item and Asset are linked, not replaced). Rate Card, Rate Agreement, Rate, Charge, Overage Tier: period-based pricing that Item Price cannot do. Contract (with its allocation, amendment, clause, milestone, visit and price-override rows), Terms Template, Clause, Renewal Request: contracts with allocations and visits, no native equivalent (Contract in ERPNext has no billing or availability). Handover and its check and line rows, Damage Report, Inspection Template, Deposit and its rule and entries, Check In, Incident: the hand over and return process, with stock and asset movements. Meter, Meter Reading: usage billing on a unit. Guard, Guard Equipment, Post, Post Billing, Shift: security guarding under Law 86 of 2015. Housekeeping Task and check rows, Visit Part, Task Part, Part Preset, Cleaning records: on-site work orders tied to units. Payment Plan and Instalment, Gift Card, Referral, Review, Waitlist Entry, Time Request, Stay Change, Provider Payout, Schedule and Slot: rental-specific records with no native twin. Customer Document, Event Log, Secret Rotation, Dashboard Layout, Settings: app state. Each stays unless a later audit finds a native DocType that carries it.

## Resolved open decisions (answers to the old PLAN section 12)

The owner asked for the best choices for the app. These are the defaults; each can be changed later without redesign.

1. **Launch scope**: the generic engine (D1). Acceptance presets in order: Device, Apartment, Photographer (service), then Maintenance contract, Hotel room, Storage.
2. **Deposits**: liability account with manual or one-click refund in v1 (D5).
3. **Frontend**: Frappe UI (Vue 3 + `frappe-ui`) for staff app and customer booking flow (D2). Public item pages are also rendered server-side by Frappe website routes for SEO and speed, then hand over to the Vue booking flow. Desk stays for setup doctypes.
4. **Market**: market-neutral. Multi-currency, per-type tax templates, i18n and RTL (Arabic ready), per-location timezone. Payments go through ERPNext Payment Request. No country-specific logic in core.
5. **Multi-company and branches**: supported in the data model from day one (`company` on every transaction, Location belongs to a Company, User Permissions by Location and Company). The UI defaults to a single company so small users see no extra fields.
6. **Distribution**: built as a reusable product, not a one-off. Licence GPL-3.0 (matches Frappe and ERPNext, allows Marketplace listing). No hard-coded business names, accounts or item types; install creates editable defaults.

## Technical defaults
Frappe v15 and ERPNext v15; Python 3.11; MariaDB 10.6; Redis. Developer tooling: `bench`, `ruff`, pre-commit, GitHub Actions CI. Tests with `FrappeTestCase`; frontend with Vite and `frappe-ui`. Semantic versioning, `develop` and `version-15` branches. Frappe Cloud compatible (no custom system packages).

## Updated roadmap (replaces `PLAN.md` section 10)

| Phase | Weeks | Deliverable |
|---|---|---|
| 0 Foundations | 1-2 | App skeleton, CI, Rental Type, Item, Unit (with identification and Asset/Serial links), Location, roles, accounting defaults |
| 1 Core booking | 3-9 | Booking, availability and overlap engine, pricing rules, calendar, Sales Order and Invoice sync, Frappe UI staff app shell (list, detail, calendar, availability) |
| 2 Money and operations | 10-16 | Billing plans and schedules (D6), deposits, cancellation policy, handover and return with scan, damage, Asset Movement and stock entries, late fees, allocation-to-availability integration, reports and dashboard |
| 3 Customer website and payments | 17-22 | Item pages, availability calendar, booking flow, payments, my bookings, notifications, REST API v1 |
| 4 Contracts and services | 23-29 | Terms library, templates, amendments, e-signature, allocations and call-off bookings (D7), Subscriptions, provider schedules, Project and Timesheet, visit scheduler |
| 5 Extensions | 30-35 | Metered usage, consolidated invoices, housekeeping, waitlist, multi-location polish, extra presets |
| 6 Hardening and release | 36-40 | Performance, security review, docs, demo data, Marketplace packaging, v1.0 |

Phases 0-3 give a sellable MVP (about 22 weeks) with one or two developers; the Frappe UI app adds roughly 4 weeks compared with desk-only.

## Module split (A019)
The app has 8 modules: Rental (booking, items, units, rates, locations), Rental Contracts, Rental Billing, Rental Operations, Rental Guarding, Rental Cleaning, Rental Machines and Meters, Rental Setup. Each has a workspace with shortcuts and a card per DocType; the list lives in `services/setup/modules.py` and `modules.txt` (tested to match). Reports, print formats and custom fields on ERPNext DocTypes stay in the `Rental` module. `website/src/content/docs/reference/plan.md` paths under `rental/doctype` now follow the module folders.

- **Desk fit (A020-A022).** The report-pack registry stays the source: Desk gets one generic Script Report (`Rental Report Pack`), Custom Number Cards (one per KPI) and a Dashboard Chart created idempotently on migrate, rather than one report file per registry entry (41 would drift from the registry). Desk buttons are thin JS calling the same whitelisted methods as the staff app.

## Code structure (A023 to A027)
- `services/` is grouped by module: `core`, `contracts`, `billing`, `operations`, `guarding`, `cleaning`, `machines`, `setup`. Import as `frappe_rental.services.<group>.<module>`. Shared helpers: `services/_common.py`.
- The `_check`, `_rows`, `_precision`, `_company`, `_lock` and `_post` helpers named in the audit mostly share a name but not a body (different arguments, tables or rules), so only the identical ones moved to `_common.py`. Forcing the rest together would add parameters and no clarity.
- Preset data lives in `rental/presets/data/` (JSON and one text table) loaded by `rental/presets/loader.py`. The report registry stays in code because each report is bound to its query function; only the pack groups moved to data.
- Split modules (`report_packs/`, `guarding/attendance.py`, `guarding/incidents.py`, `billing/invoice_rows.py`, `billing/consolidation.py`) re-export their public names from the original module; import through the original module, not the split file first.
