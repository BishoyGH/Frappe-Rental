# Task backlog for Claude Code

Work top to bottom. One task = one PR. Each task lists what to build (**Build**), how we know it is done (**Done when**), and **Needs** (earlier tasks). Rules are in `CLAUDE.md`. Docs referenced: P = `PLAN.md`, D = `DECISIONS.md`, F = `FINAL_DECISIONS.md`, I = `INVOICING.md`, C = `CONTRACTS.md`, V = `COMPATIBILITY.md`.

**Every task must pass on Frappe/ERPNext v15 and v16** (V). "Tests pass" below means the CI matrix on both versions.

## Phase 0: Foundations

- [x] **T00A Verify version requirements.** Build: read the official Frappe and ERPNext release notes and install docs for v15 and v16; create `ci/versions.yml` (per major: frappe and erpnext branch, Python, Node, MariaDB, Redis) and a short table in `docs/DEV.md`; decide the exact dependency bounds for `pyproject.toml`. Done when: every value cites its source link in a comment; no other file hard-codes these versions. Needs: none.
- [x] **T00B Dual-version dev environment.** Build: scripts and docs to create two benches (v15 and v16) side by side (`scripts/bench-setup.sh <15|16>`), optional devcontainer, helper to run tests on both. Done when: a fresh machine can run `scripts/bench-setup.sh 15` and `16` and both install ERPNext. Needs: T00A.
- [x] **T01 Repo and app skeleton.** Build: app layout (`pyproject.toml` with bounds from T00A, `hooks.py`, module Rental, `modules.txt`), GPL-3.0 licence, README stating supported versions with install steps for each, `.gitignore`, `develop` branch. Done when: the app installs and `bench migrate` is clean on v15 and v16 benches. Needs: T00B.
- [x] **T00C Compat layer.** Build: `frappe_rental/compat/` (`__init__.py` with `frappe_version()`, `IS_V15`, `IS_V16`; `frappe.py`, `erpnext.py`, `ui.py` stubs), docstring convention, test that imports every module on both versions, and a lint rule (ruff banned-api or a test) forbidding direct version checks outside `compat`. Done when: tests pass on both; the lint check fails on a sample violation. Needs: T01.
- [x] **T02 Tooling and CI.** Build: ruff and pre-commit; GitHub Actions matrix for v15 and v16 (MariaDB, Redis, versions from `ci/versions.yml`), jobs for lint, tests, frontend build placeholder, nightly job for oldest supported minors and an allowed-failure job for the next major; PR and issue templates (issue asks for Frappe/ERPNext versions); deprecation warnings surfaced and failing for our code. Done when: both matrix legs are required checks and green on an empty test. Needs: T01.
- [x] **T03 Test harness.** Build: shared test helpers (customer, item, company defaults, rental type, unit, booking factories) in `tests/utils.py`, using compat helpers where ERPNext differs. Done when: a sample test creates a full fixture set in under 5 s on both versions. Needs: T02, T00C.
- [x] **T04 Rental Settings and install defaults.** Build: Rental Settings single doctype; `after_install` creates Item Group `Rentals`, accounts (Rental Income, Customer Deposits (Rental), Late Fee Income, Damage Recovery, Deposit Forfeiture Income), warehouse `Rented Out`, Accounting Dimension `Rental Item Type`, roles (P section 6). Done when: install is idempotent on both versions and reinstall creates no duplicates; test asserts all records. Needs: T03.
- [x] **T05 Rental Location.** Build: Tree doctype with company, address, timezone, cost center auto-create. Done when: User Permission by Location works in a test. Needs: T04.
- [x] **T06 Rental Type.** Build: doctype with booking mode, billing units, durations, buffers, required steps, deposit and cancellation links, tax template, identification mode, custom fields child table that creates real Custom Fields on Item/Unit/Booking; preset loader (JSON) for Device, Apartment, Photographer, Maintenance, Hotel room, Storage, Vehicle, Event gear. Done when: a type with two custom fields adds them to Rental Item and shows in forms on both versions; presets install from a button. Needs: T04.
- [x] **T07 Rental Item.** Build: doctype linked to ERPNext Item (auto-create, rental item group, income account from type), images, amenities, attributes, publish flag and route. Done when: saving creates or syncs the Item; unpublish hides it; sync tests both ways. Needs: T05, T06.
- [x] **T08 Rental Unit and identification.** Build: doctype with unit code series, barcode/QR generation, serial_no, batch, asset link, external_ids child, parent unit tree, status, location; validation by identification mode (D4). Done when: modes None, Asset, Serial, Batch, Pooled each validated; lookup by any identifier API works; label print format exists. Needs: T07.
- [x] **T09 Roles, permissions, workspace.** Build: permissions for all doctypes so far, Rental workspace with shortcuts, number card stubs. Done when: permission matrix test per role (admin, manager, agent, accountant, customer, provider). Needs: T08.

## Phase 1: Core booking

- [x] **T10 Rate card and charges.** Build: Rental Rate Card, rates (unit, season, weekday mask, customer group, priority), Rental Charge, deposit rule, cancellation policy doctypes. Done when: CRUD and validation tests (no overlapping same-priority rules). Needs: T07.
- [x] **T11 Pricing service.** Build: `services/pricing.py` pure `quote()` implementing P 4.3 (all billing units, tiers, seasons, rounding modes, discounts, charges, taxes) plus `rental_pricing_hooks`. Done when: table-driven tests cover at least 40 cases including DST and month-end; no database writes. Needs: T10.
- [x] **T12 Rental Booking doctype.** Build: Booking, Booking Line, Booking Charge, statuses, totals via pricing service, company/cost center, validation of type rules. Done when: draft bookings price correctly in forms and API. Needs: T11, T08.
- [x] **T13 Availability cache and overlap engine.** Build: Rental Availability Cache, `services/availability.py` (exclusive, pooled, capacity, open-ended, buffers), row locking, Rental Block doctype. Done when: concurrency test with parallel bookings never double-books; edge tests (adjacent slots, buffers, DST, pooled sums). Needs: T12.
- [x] **T14 Hold, confirm, cancel lifecycle.** Build: workflow states, hold expiry job, confirm guards, submit/cancel hooks writing the cache. Done when: expired holds release units; cancel frees units; tests per transition. Needs: T13. *Done: `services/lifecycle.py`, API `create_hold`/`confirm`/`cancel`, 5-minute expiry job. Contract guard uses ERPNext Contract `is_signed` until the Rental Contract task; Checked Out/Returned/No Show transitions come with T27.*
- [x] **T15 Availability search API.** Build: `api.availability.search` and `calendar` per P section 8 with ranking and price. Done when: correct free units across mixed types; 5,000 units search under 300 ms. Needs: T13. *Done: `services/search.py`, `api.availability.search`/`calendar`; ranking is price, then requested location, then name; perf test asserts 5,000 units under 300 ms. Customer-group pricing in search results is deferred to the public pages (T34).*
- [x] **T16 ERPNext sync: Sales Order and Invoice.** Build: create Sales Order on confirm, one-off Sales Invoice, custom field fixtures on SO/SI/Asset/Item, idempotent sync, cancellation reversal; any field or behaviour difference between ERPNext v15 and v16 goes through `compat.erpnext`. Done when: totals and taxes match booking; reruns create no duplicates; passes on both versions. Needs: T14. *Done: `services/erpnext_sync.py`, custom fields created in code on install/migrate (`services/custom_fields.py`), compat shims for taxes, SO to SI mapping, credit notes and dimension fields. Paid invoices are reversed with a credit note; refunds of the payment itself come with T25/T26.*
- [x] **T16B Browser test harness.** Build: Playwright (not Cypress, see D-ui-tests) under `tests/e2e/` with a login fixture and per-test data seeded through `frappe_rental.api.*` or a test-only seed command, a CI job on both matrix legs that starts the bench and uploads traces on failure, and how to run it locally in `docs/DEV.md`. First specs cover the desk: Rental Type `Install Presets` button (T06 note) and a Rental Type custom field showing on the Rental Item form. Done when: the job is green on v15 and v16 and fails on a deliberately broken spec. Needs: T02, T06, T07. Note: the harness lives in `e2e/` (shared with the SPA specs) rather than `tests/e2e/`; desk specs are verified in CI only, because desk assets cannot be built offline here.
- [x] **T17 Frontend scaffold.** Build: `frontend/` Vite + Vue 3 + frappe-ui (versions pinned to work on both Frappe majors, Node from `ci/versions.yml`), served at `/rental`, login and role gate, sidebar shell like the mockups, CI build and a Playwright smoke spec (harness from T16B) on both matrix legs. Done when: shell loads for a logged-in user and redirects others on v15 and v16. Needs: T09, T02, T16B.
- [x] **T18 Staff app: bookings list and detail.** Build: list with filters/group/sort/columns, detail page with tabs, side panel (summary, deposit, linked docs, activity), create flow. Done when: matches mockups; Playwright smoke passes on both versions. Needs: T17, T14. Done: list (search, status/type/location/date filters, group by, sort, column picker), detail (Overview, Items, Payments, Documents, Handover tabs; summary, deposit, linked docs, activity), create with live quote and hold. Deferred: Payments tab actions to T25, Handover tab to T29, mobile sidebar to T29.
- [x] **T19 Staff app: calendar and availability.** Build: resource timeline with drag create/move, availability search page, quick book. Done when: conflicts rejected in UI; Playwright test. Needs: T15, T17. Done: 14-day resource timeline (units by location, bookings and blocks as bars) with drag create into a quick-book dialog and drag move of draft/held bookings; availability search with price and quick book. Deferred: moving confirmed bookings (needs amendment flow, T26), week/hour zoom to T29.
- [x] **T20 Staff app: setup screens.** Build: Item types builder (custom fields UI), Items, Units, Customers list/detail. Done when: the Boat example can be defined end to end in the UI. Needs: T17, T06, T08. Done: list and form screens for Item types (rules, needs, custom fields editor, presets), Items (custom fields of the type shown in the form, units on the side), Units and Customers (with their bookings), through an allowlisted `api.setup` read/write layer; Playwright defines the Boat example end to end. Deferred: rate card and settings screens to T29, image upload to the portal tasks.
- [x] **T21 Phase 1 acceptance.** Build: scenario tests and a demo-data command for Device and Apartment presets (book, invoice end to end); update `docs/DEV.md`. Done when: scripted scenario passes in CI on both versions. Needs: T16, T18, T19, T20. Done: `bench rental-demo` command (idempotent) and scenario tests for Device (3 days) and Apartment (1 month with signed contract): book, confirm, Sales Order, invoice, cancel. Serial numbers on v16 need the Stock Settings switch, handled by `compat.enable_serial_numbers`.

## Phase 2: Money and operations

- [x] **T22 Billing plan and schedule.** Build: Rental Billing Plan, Billing Schedule, generator for all frequencies, timings, alignment, proration (I). Done when: the quarterly device example produces 4 rows of 3,600; property tests for proration and month-end. Needs: T16. *Done: `services/billing_schedule.py` (pure generator: all frequencies, timings, alignments, proration, milestones, regeneration of un-invoiced rows with credit rows), `services/billing.py` (plan precedence booking > Rental Type > one-off, rebuild on date/total/plan change). Child doctypes Rental Billing Plan and Rental Billing Schedule on Booking and Rental Type. Deferred: Contract plan precedence to T40, Settings-level default plan and indexation to T44, Billing tab UI to T29.*
- [x] **T23 Invoicing job.** Build: daily job creating Sales Invoices from due rows, idempotent locking, grouping options, email, regeneration of un-invoiced rows on change, credit notes for invoiced adjustments. Done when: reruns never double-bill; tests for extension, shortening, early return. Needs: T22. *Done: `services/invoicing.py`: daily `run_due_invoices` (row lock, `rental_billing_row` on the invoice, a savepoint per row), period invoices split by line with taxes, one-off rows reuse the T16 Sales Order invoice, credit notes for negative rows, `reschedule()` for extension, shortening and early return, Settings `submit_scheduled_invoices` for drafts. Email via the T31 `invoice_created` event. Schedules bill net totals; taxes are added per invoice. Deferred: per-contract and per-customer grouping to T50.*
- [x] **T24 Billable events.** Build: Billable Event queue (late fee, damage, delivery, extension, termination fee) joining next invoice on correct income accounts. Done when: events invoiced once on correct accounts. Needs: T23. *Done: Rental Billable Event doctype and `services/billable_events.py` (`add` idempotent per source document, row locks, income account per type from Rental Settings: late fee, damage recovery, rental income). Events join the next period invoice; with no planned row left the daily job bills them on their own invoice (`invoicing.invoice_events`).*
- [x] **T25 Deposits and accounting.** Build: Rental Deposit, collection via Payment Entry, settlement (refund, apply to charges via Journal Entry, forfeit), accounts per D5, deferred revenue option; compat helpers for any Payment Entry or accounting-field difference. Done when: GL entries asserted in tests for each settlement path on both versions. Needs: T16. *Done: Rental Deposit (+ entries child), `services/deposits.py` request (on hold and confirm, idempotent), collect, refund, apply (to an income account or an invoice), forfeit, all by Journal Entry under a row lock (D-deposit-journal); `api.deposit`; GL assertions per path. Deferred revenue option on Rental Type sets service dates on scheduled invoices. Events `deposit_requested` and `deposit_received`.*
- [x] **T26 Cancellation engine.** Build: policy tiers, fee and refund calculation, preview API, credit notes, provider-cancel full refund. Done when: tier boundary tests; preview equals actual. Needs: T25, T23. *Done: `services/cancellation.py` (pure `compute` for tiers, fee, refund and amount due; `preview`; `cancel` settles exactly the preview: unpaid invoices cancelled, proportional credit note for the refunded part, cancellation-fee invoice when more is kept than invoiced, refund Payment Entry via `compat.erpnext.make_refund_entry`), provider cancel refunds all, API `cancellation_preview` and `cancel_with_policy`. The plain `cancel` API keeps the T16 full reversal. Deposits settle separately (T25).*
- [x] **T27 Handover and return.** Build: Rental Handover, checklist items, photos, signature, scan input, late detection, unit status rules; Asset Movement and stock entries (Material Issue/Receipt to `Rented Out`) per identification mode, with Asset and Serial No behaviour differences isolated in `compat.erpnext`. Done when: serial history shows customer per serial; asset location updates; tests per mode on both versions. Needs: T08, T14. *Done: Rental Handover (submittable; lines, checklist, photos, signature, scan input), `services/handover.py`: unit status rules, Material Transfer to and from `Rented Out` for stock items (serial, batch, pooled) via `compat.erpnext.stock_transfer`, Asset Movement to a `Rented Out` Location and back via `compat.erpnext.move_asset`, Serial No `rental_booking`/`rental_customer` while out plus `serial_history`, late detection with grace and a late-fee Billable Event (`late_fee_rate` % of net total per started day), hourly `check_overdue`. Events `handover_done`, `returned`, `overdue`. Meter readings are stored per line; billing them is T49.*
- [x] **T28 Damage report.** Build: Damage Report, estimate/approve, settle (deposit, invoice, write-off), Asset Repair link, auto Rental Block. Done when: settlement paths tested with GL assertions. Needs: T27, T25. *Done: Rental Damage Report and `services/damage.py`: raised from Damaged or Missing return lines, estimate, `approve`, `settle` by Deposit (Journal Entry to Damage Recovery), Invoice (Damage Billable Event billed at once) or Write-off (no GL), open-ended Maintenance Rental Block ended by `repaired_on`, draft Asset Repair via `compat.erpnext.make_asset_repair`.*
- [x] **T29 Staff app: handover/return, billing, deposits.** Build: scan-first handover screens, Billing tab with schedule editing, deposit and damage panels. Done when: matches mockups; Playwright flows. Needs: T17, T22, T27, T28. Note: Handovers screen (scan a booking, barcode or serial; pick units; condition on return; today's lists), booking tabs Billing (edit planned rows, total must equal net) and Deposit & damage (collect, refund, keep; approve, settle from deposit, invoice or write off). Backend `api.ops`. Playwright `e2e/handover.spec.js`. There are no mockup files in the repo, so the screens follow the existing Frappe UI pages.
- [x] **T30 Reports and dashboard.** Build: availability, occupancy, utilisation, revenue by type/branch, overdue returns, unit history, per-asset ROI; dashboard screen with KPI cards and charts. Done when: report totals reconcile to GL in tests. Needs: T23, T27. *Done (backend): `services/reports.py` and Script Reports Rental Revenue (by type or location, reconciled to GL in tests), Occupancy (utilisation), Overdue Returns, Unit History, Asset ROI, Availability; `api.dashboard.kpis` and `revenue` for the KPI cards. Deferred: the staff-app dashboard screen with charts goes with T29 (UI track).*
- [x] **T31 Notifications.** Build: Notification templates for confirmation, reminders, overdue, invoice, deposit; event hooks and webhooks (D3). Done when: events fire once; webhook payload documented. Needs: T14. Done: Rental Event Log with a unique event key, `services/events.emit`, `rental_event_handlers` hook, five disabled Notification templates, hold-expiry reminder job; payload in `docs/EVENTS.md`. Deposit, handover, return and overdue events are emitted by T25 and T27.
- [x] **T32 Phase 2 acceptance.** Build: scenario suite for full lifecycle (quarterly device, hotel stay, damage with deposit refund) and accountant review checklist. Done when: all pass on both versions; GL screenshots in docs. Needs: T26 to T31. Note: `tests/test_phase2_acceptance.py` and `docs/ACCEPTANCE_PHASE2.md` (GL tables instead of screenshots).

## Phase 3: Customer website and payments

- [x] **T33 REST API v1.** Build: `api/booking`, `pricing`, `payment`, `contract` endpoints per P section 8, idempotency keys, rate limiting, OpenAPI spec file. Done when: contract tests for every endpoint including permission failures. Needs: T26. Note: spec at `docs/api/openapi.yaml`; idempotency via `Idempotency-Key` (24 h, Redis); create calls rate limited to 60/min per IP. `contract.get` and `contract.sign` ship with T40–T41 (api/contract.py) and join the spec when that track merges. The gateway callback stays with the ERPNext Payment Request and gateway app. Pricing fix: a rate for a parent Customer Group (such as the root, which ERPNext sets by default) now applies to its sub-groups.
- [x] **T34 Public item pages.** Build: server-rendered `/rentals` and `/rentals/<item>` with SEO metadata, filters, gallery, price calculator, availability calendar; template features limited to what both versions support. Done when: Lighthouse performance 90+ on item page on both versions; tests. Needs: T33. *Done: `services/public_site.py`, guest `api.public.items/quote/calendar` (rate limited), `/rentals` catalogue with filters, item page with gallery, metatags, price calculator and calendar; published items only. Deferred: the Lighthouse 90+ check is not automated (no Lighthouse runner offline); pages are server-rendered with no extra JS bundle.*
- [x] **T35 Customer booking flow.** Build: Vue flow (select, dates, extras, details, sign, pay), guest checkout creating Customer and User. Done when: Playwright end-to-end booking as guest and as returning customer on both versions. Needs: T34. *Done: `services/checkout.py` + `api.checkout` (start, extras, summary, sign, finish), Vue flow at `/rental/book` (public route of the same SPA; `www/rental.py` opens `/rental/book` and `/rental/my-bookings` to guests). Guest checkout creates User, Customer and Contact and signs the guest in; an email with an account must sign in first. Extras are the rate card's optional charges. Types that require a contract get a Rental Contract signed in the flow (typed name, no countersignature). ERPNext side effects run as Administrator after the ownership check (DECISIONS). `e2e/book.spec.js` covers guest, returning customer and taken email. Online deposit payment arrives with T36.*
- [x] **T36 Payments.** Build: Payment Request integration, Stripe adapter, webhook handler, deposit collection, failure and retry paths; verify payment-gateway behaviour on both versions. Done when: sandbox payment test; webhook replay is safe. Needs: T35, T25. *Done: `services/payments.py` with a provider adapter registry and Stripe Checkout (hosted page, no card data touches the site), Rental Payment per attempt, signed webhook `api.payment.stripe_webhook` (HMAC, 5 minute tolerance), deposit collection into the deposit liability and balance Payment Entries via `compat.make_invoice_payment`; replayed events post once (row lock, Paid is final), failed or expired attempts are retried by starting a new one. The flow's Pay deposit step redirects and resumes on return. Settings: provider, clearing account, Stripe keys. Tests mock the Stripe API (no network in CI); a live sandbox run needs test keys and is left to the release checklist (T60).*
- [x] **T37 My bookings portal.** Build: list/detail, pay balance, change and cancel with refund preview, documents download. Done when: customer sees only own data (permission tests). Needs: T35. *Done: `services/portal.py` + `api.portal` (listing, detail, change, cancel_preview, cancel, download) and Vue pages `/rental/my-bookings` and `/rental/my-bookings/<name>`. Every call resolves the booking through `checkout.own_booking`, so another customer's booking looks like not found; invoices and the signed contract are reachable only through the booking's own links. Pay deposit and pay each open invoice go through T36 (`checkout.pay` with an optional invoice). Held bookings can change dates (re-priced); confirmed bookings are cancel-and-rebook, with the policy refund shown first. Deferred: editing a confirmed booking's dates (amendment flow). Permission tests in `tests/test_portal.py`; Playwright in `e2e/portal.spec.js`.*
- [x] **T38 Phase 3 acceptance and security pass.** Build: end-to-end suite, rate limit and permission review, dependency audit. Done when: no high findings; MVP tag `v0.1.0`. Needs: T36, T37. *Done: staff alerts (events `damage_reported`, `sla_breached`, `housekeeping_overdue`; default in-app alerts by role, optional email, rules in Rental Settings, Settings > Notifications screen with My alerts), security pass in `docs/SECURITY.md` with guard tests in `tests/test_security.py` (guest methods allowlisted and rate limited, every method names its HTTP verbs, state changes POST only; `booking.cancel`, `deposit.request`, `setup.install_presets` made POST only), `vue` upgraded to clear a high advisory, end-to-end specs in `e2e/` for booking, portal, handover, settings. Tag `v0.1.0` is left to the maintainer at release (T60).*

## Phase 4: Contracts and services

- [x] **T39 Clause library and templates.** Build: Rental Clause, Terms Template, Jinja rendering, language/RTL, preview (C). Done when: render tests with merge fields; template versioning. Needs: T33. *Done: Rental Clause, Rental Terms Template (+ ordered clause child), `services/terms.py` (sandboxed Jinja render with merge fields, per-contract overrides on editable clauses, mandatory check, RTL by language, template lookup by type and language with fallback, version bump on text or clause change), `api.terms.preview`. PDF snapshot at signing is T40.*
- [x] **T40 Rental Contract core.** Build: contract doctype with structured terms, lifecycle workflow, snapshot at signing, amendments; ERPNext Contract link via compat if fields differ. Done when: workflow tests; snapshot unchanged after template edit. Needs: T39, T22. *Done: Rental Contract (structured terms for term, money, usage, responsibility, SLA; clause overrides; billing plan; amendments child), `services/contracts.py` (transition map, render and snapshot at send-for-signature, `activate` mirrors a signed ERPNext Contract via `compat.erpnext.make_signed_contract`, terms frozen once signed, `amend` keeps the previous text, `terminate`), booking `rental_contract` link and contract plan precedence in billing. Allocations are T42; renewal and the termination fee are T44.*
- [x] **T41 E-signature.** Build: portal signing (typed/drawn, optional OTP), counter-signature, signed PDF, audit fields, reminders. Done when: signed contract immutable; tests. Needs: T40, T37. *Done (backend and API): `services/esign.py` (request with event, emailed 6-digit OTP stored as a salted hash for 10 minutes, typed or drawn signature with IP and browser audit, signer check via Contact link to the Customer, countersign activates the contract and attaches a private signed PDF of terms plus audit trail, signature fields immutable, reminder event every 3 days), `api.contract` (terms, request_signature, request_otp, sign, countersign), events `contract_signature_requested`, `contract_signature_reminder`, `contract_signed`. Deferred: the portal signing page goes with the portal UI (T37/T47 track).*
- [x] **T42 Allocations.** Build: allocation rows (unit, category, quantity, capacity, provider time), cache integration, over-allocation guards, swap/add/release with effective dates and billing regeneration. Done when: exclusive allocation blocks calendar; swap tested end to end. Needs: T40, T13. *Done: Rental Contract Allocation child (unit, category, quantity, capacity, provider time; exclusive, rate override, site, status, swap trail) and `services/allocations.py`: exclusive unit and pooled-quantity rows write availability cache rows (source Rental Contract) on activation, over-allocation guard under unit locks, `add`, `release` and `swap` with effective dates, release on termination. Deferred: Asset Movement on swap of a unit already handed over, and billing regeneration, to T43 (call-off bookings carry the billing).*
- [x] **T43 Call-off bookings and entitlements.** Build: bookings against allocations decrementing capacity/hours, inheriting rates and terms, overage billing. Done when: allowance and overage tests. Needs: T42. *Done: booking `contract_allocation`, `services/calloff.py`: active-contract, customer and period checks, allocated unit or item enforced, the contract's own cache rows ignored for its allocated unit, concurrent cap for Category and Quantity rows under a row lock, hours consumed from Capacity and Provider-time rows with overage as a Billable Event at the contract overage rate (returned on cancel), contract rate override. Availability `exclude` now takes a list.*
- [x] **T44 Renewal and termination.** Build: auto-renew, notice reminders, indexation, termination with fee, closure checklist. Done when: scheduled-job tests with frozen time. Needs: T40, T24. *Done: `services/renewal.py` daily `run(today)` (notice event and Ending at the notice date, auto-renew or End after the end date, allocations released), `renew` (next term, indexation on allocation rates and the plan's period amount, signed text and signature carried, allocations re-reserved, idempotent), `terminate` with the early-termination fee as a contract-level Billable Event (billed by `invoicing.invoice_contract_events` and the daily job), `closure_checklist`. Events `contract_notice`, `contract_renewed`, `contract_ended`.*
- [x] **T45 Provider scheduling.** Build: Rental Schedule, holidays, slot generation, provider role view, Project/Task/Timesheet link and billing from timesheets. Done when: photographer booking and visit scenarios pass. Needs: T13, T33. Note: `services/provider.py`, `api.provider.slots` and `my_schedule`. Bookings on Provider units must fit working hours; a submitted provider booking gets a Project (Project.rental_booking); submitted Timesheets on it queue a Timesheet Billable Event. Tasks are left to ERPNext's own Project screen. The visit scenario comes with T46, and the provider SPA screen with the frontend phases.
- [x] **T46 Maintenance visits.** Build: visit schedule generation from contract, technician assignment, completion, SLA tracking. Done when: quarterly HVAC scenario passes. Needs: T44, T45. Note: child Rental Contract Visit on the contract, `services/visits.py` (planned on activation and renewal, hourly `check_sla`), `api.contract.request_service`, `assign_visit` and `complete_visit`. Each assigned visit is a submitted booking under the contract on a Provider unit, so working hours and its Project (T45) apply.
- [x] **T47 Staff and portal contract screens.** Build: contract tabs (overview, terms, allocations, billing, bookings), portal `/my-contracts`. Done when: matches mockups; Playwright flows. Needs: T41, T42, T46. *Done: `services/contract_views.py` and `api.contract` (listing, detail with tabs overview, terms, allocations, billing, bookings and visits, amendments, actions; `my_contracts`, `my_contract`), staff pages `/contracts` and `/contracts/:name`, portal `/my-contracts` (sign with OTP, request a service visit, signed PDF via `api.portal.download_contract`). Customers see only offered contracts that belong to them. Deferred: Playwright flow for contracts goes into the T38 end-to-end suite.*
- [x] **T48 Phase 4 acceptance.** Build: scenario suite (12-month device quarterly billing with swap, photographer retainer, maintenance plan renewal). Done when: all pass on both versions; tag `v0.2.0`. Needs: T43 to T47. Note: backend suite `tests/test_phase4.py`. The contract screens (T47) have their own Playwright flows. Tag `v0.2.0` is left to the maintainer when the release is cut (T60).

## Phase 5: Extensions

- [x] **T49 Metered usage.** Build: readings at handover/API, allowance and overage billing. Done when: tests. Needs: T24. Note: Rental Meter Reading, `services/metering.py`, `api.metering.add_reading` and `summary`; meter unit, allowance and overage rate on Rental Type (per booking), overridden by the contract's usage terms. The allowance counts per booking, not pooled across a contract period.
- [x] **T50 Consolidated invoices.** Build: per-customer per-period grouping with per-line references. Done when: totals tests. Needs: T23. Note: opt-in per customer (`Customer.rental_consolidate_invoices`). Each run puts that customer's due period rows on one invoice per invoice month, company, currency and tax template; items carry `rental_booking` and `rental_billing_row`. Whole-booking, credit and leftover-event invoices stay per booking.
- [x] **T51 Housekeeping and turnaround.** Build: tasks on check-out, unit status automation, buffer integration. Needs: T27. Note: opt-in per Rental Type (`housekeeping_task`). A Good return creates a Rental Housekeeping Task due at return plus `buffer_after` and sets the unit to Turnaround; an overdue task adds an open Rental Block (hourly `check_overdue`) that closes when the task is done. API: `api.housekeeping.open_tasks` and `complete`.
- [x] **T52 Waitlist and substitutions.** Build: waitlist notify, substitute suggestions on conflict. Needs: T15. Note: backend, API and events only (`api.waitlist.add`, `substitutes`, `get_list`; event `waitlist_available`). The SPA waitlist screen and the substitute panel in New Booking come with the frontend phases.
- [x] **T53 Additional presets and import.** Build: CSV import for items/units/customers with identifiers; more presets. Needs: T08. Note: `api.setup.import_csv` (with dry-run preview) and `import_template`; presets Boat Charter, Bicycle, Meeting Room, Tool, Tour Guide. The SPA upload screen comes with the frontend phases.
- [ ] **T54b Postgres support (optional).** Build: enable the Postgres CI leg, fix SQL portability issues. Done when: tests pass on Postgres for both versions. Needs: T38. Progress (not ticked until green): CI job `tests-postgres` (allowed to fail), `postgres_image` per major in `ci/versions.yml`; SQL reviewed: `timestampdiff` ordering moved to Python in `staff_ops.find_booking`, `ifnull` became `coalesce`, staff alerts guard with a savepoint. Every other raw query is plain SQL that Frappe translates (backticks, `for update`, tuples). First Postgres run is still to do. *Status: not done, kept optional. Install works on Postgres for both majors (CI job `tests-postgres`, non-blocking), but about 77 tests fail on each: ERPNext's own Sales Invoice submit raises a GroupingError in `update_voucher_outstanding` on Postgres, which aborts the transaction and cascades. We cannot patch ERPNext. Postgres is therefore not in the supported list. Smaller own-code issues (NUL bytes in fuzz input, one injection probe test, missing User ids in fixtures) remain if Postgres is revisited after ERPNext fixes it.*

## Phase 6: Hardening and release

- [x] **T55 Performance.** Build: indexes, query review, caching, load test 100k bookings on both versions. Done when: targets in `docs/DEV.md` met. Progress: composite indexes (`services/indexes.py`), load script `frappe_rental.perf.load.run`, proposed targets in DEV.md; measured 2026-11-26 with 100k bookings over 500 units: is_available p95 0.8 ms (v15) and 0.6 ms (v16), search p95 251 ms (v15) and 215 ms (v16).
- [x] **T56 Security review.** Build: permission audit, input fuzz tests on public endpoints, secrets and PII review, dependency scan in CI; re-check that v16-specific permission or API changes are covered by tests. *Done: permission and verb audit (`docs/SECURITY.md`, guards in `tests/test_security.py`), fuzz tests of every guest endpoint with hostile input (`tests/test_fuzz.py`; fixed crashes on blank or garbage dates and non-text customer details), dependency audit and secrets scan in the CI lint job, PII review below. Both majors run the same tests, so v16 permission behaviour is covered.*
- [x] **T57 Accessibility and i18n.** Build: WCAG pass on website, Arabic translation file and RTL check, translation extraction in CI. *Done: Arabic file `frappe_rental/translations/ar.csv` (all customer-facing strings, the staff app UI, status names and staff alert labels; the staff-only server error messages stay English for now), the SPA reads it from the boot data in the session language, `lang` and `dir` are set on the page (RTL for ar, he, fa, ur), layout uses logical Tailwind classes so RTL mirrors, dates and numbers follow the page language, labels on every raw form control, `aria-current` on booking steps. `scripts/extract_messages.py` lists strings; CI fails if a customer-facing string lacks an Arabic translation. Screenshots `book-rtl-ar-t57.png`, `my-bookings-rtl-ar-t57.png`. Deferred: translating staff-only server messages and a screen reader pass with real assistive tech (needs a human).*
- [x] **T58 Documentation.** Build: user guide per role, admin setup guide, API reference, accounting guide (D5), upgrade notes, supported-versions page. Note: `docs/guide/` (README, admin-setup, roles, accounting, api, supported-versions, upgrade). The API page points at `docs/api/openapi.yaml`. Screenshots wait for the final screens.
- [x] **T59 Demo site and data.** Build: `bench rental-demo` command, seeded demo with all presets; works on both versions. Note: `bench --site <site> rental-demo` now runs `demo.make_full_demo` (`--basic` keeps the Device and Apartment set, `--with-bookings` adds a held booking). It adds an item for every preset, units for all but Vehicle (which needs an ERPNext Asset per unit, so you link your own), working hours for provider units, and an active maintenance contract with quarterly visits. Safe to run twice.
- [x] **T60 Release.** Build: version tags, changelog, Marketplace and Frappe Cloud packaging checks on both versions, upgrade/migration test from `v0.2.0` on both, promote or retire the next-major CI job. Done when: `v1.0.0` tagged and installs clean on v15 and v16. *Done: version 1.0.0, `CHANGELOG.md`, `docs/RELEASE.md` (upgrade, packaging and next-major steps), `tests/test_release.py` (migrate-time install is idempotent, version is in the changelog). Both majors run the same suite and every migrate in the bench runs exercised the upgrade path. Not done by Claude: the `v1.0.0` tag and Marketplace or Frappe Cloud submission, which need the maintainer (steps in RELEASE.md).*

## Standing tasks (any time)
- Keep `docs/TASKS.md`, mockups and docs in sync with what is built.
- Bugs get their own `fix/` PR with a failing test first, reproduced on both versions.
- Review the next-major (v17) CI job weekly once it exists; open a task for each new break.
- Remove compat shims when their removal condition is met.

> Note (2026-11-25): T00B, T01 and T00C were verified in a sandbox with MariaDB 10.11 on v15.128 and v16.61: install, `migrate` and `run-tests` pass on both. Still unverified: exact MariaDB 10.6/11.8, the v15 JS asset build, and CI. `develop` branch not yet created; deferred to the maintainer.
> T02 deferred: nightly oldest-minor and next-major (v17) jobs are placeholders (`.github/workflows/nightly.yml`) until oldest-minor pins are defined; making the matrix legs *required* checks is a GitHub branch-protection setting for the maintainer; the workflow has not run on GitHub yet (only YAML-validated).
> T03 deferred: Rental Type, Unit and Booking factories land with their doctypes (T06, T08, T12). First-ever setup on a bare site takes ~12 s (ERPNext wizard, `compat.erpnext.ensure_setup_complete`); the "under 5 s" budget applies once the site is set up.
> T04 deferred: Accounting Dimension `Rental Item Type` needs its target DocType and is created with Rental Type in T06. Tax templates are not created (no decision on tax setup yet). Accounts and warehouse are created for the first company (and for companies created later via a Company hook); multi-company selection uses `Rental Settings.default_company`.
> T06 deferred: deposit-rule and cancellation-policy links are added to Rental Type by T25 and T26 (their DocTypes do not exist yet). Custom fields only sync to target doctypes that exist, so the "shows in Rental Item forms" check is completed in T07 (the sync is tested here against an existing doctype). The `Install Presets` list button calls `api.setup.install_presets`; the JS button is not covered by a browser test yet.

> T07 deferred: `category` (Rental Category tree) has no task yet and is left out; `rate_card` is added by T10. Amenities are a free-text child table rather than a Rental Amenity master. The published page is tested by route resolution (publish/unpublish); full HTML rendering is not tested because test sites may lack built website assets. Rental Type gained an optional `income_account` that overrides the Rental Settings default.

> T08 deferred: the label prints a QR code (via `pyqrcode`, already a Frappe dependency) plus the unit code; a 1D barcode image is not generated. The label test renders the print format template directly because the full print view needs built assets. Serial No item matching and Asset status sync are left to T27 (handover), where stock and asset movements are written. `employee`, `supplier` and `warehouse` links are stored but not yet validated against `unit_type`; `working_hours` (Rental Schedule) has no task yet.

> T09 notes: the permission matrix lives in `services/permissions.py` and a test checks every doctype JSON against it, so later doctypes must add a row there. Customer has no desk rights and Provider has read on Rental Item and Unit only; their portal access (own bookings, own units via User Permission) comes with the portal tasks. Number cards are stubs (Available Units, Published Rental Items).

> T10 notes: rate rows overlap when time unit, priority, season, customer group and unit match, weekdays share a day, dates intersect and unit ranges `[min, max)` intersect (max 0 = open); an open-ended base row therefore needs a `max_units` or a different priority next to duration tiers. Different seasons count as disjoint by name (their date ranges are not compared). Adds Rental Season, and the deposit-rule and cancellation-policy links on Rental Type (earlier than the T06 note said) plus `rate_card` on Rental Item. Cancellation tiers are sorted longest notice first.

> T11 notes: `quote(request, card)` takes plain dicts (loading the card and context is T12's job). Rate choice: highest priority, then most specific (unit > customer group > season), then the cheapest total. Minute and Hour count real elapsed time; Day and Week count local wall-clock time, so a night across a DST change is one night; Month and Year use calendar months with the remainder pro-rated over the following month. Group and coupon discounts compound; percent charges apply after discounts; tax is one rate on the net total (per-item tax templates are applied when the Sales Invoice is built in T16). Coupons are passed in as a percent; resolving ERPNext Coupon Codes happens in T12. Hooks: `rental_pricing_hooks` in hooks.py, each `fn(request, result) -> result`.

> T12 notes: statuses exist on the doctype but transitions (Hold, Confirm, Cancel) are T14; availability is T13. Each line is priced from its Rental Item's rate card; booking-level charges come from each line's card, and manual charge rows (`is_manual`) survive repricing. Line `discount_pct` is the customer-group discount slot of the pricing engine; the coupon percent comes from the Coupon Code's Pricing Rule when it is a Discount Percentage rule. Tax is the sum of the template's On Net Total rows on the booking net total; full ERPNext tax calculation happens on the Sales Order/Invoice in T16. The Rental Type time unit Night is priced and validated as Day. Datetimes are treated as UTC and converted to the location timezone for pricing.

> T13 notes: `services/availability.py` provides `is_available`, `free_units`, `reserve_booking`, `reserve_block` and `release`; T14 calls them on hold, confirm and cancel. Writers lock the Rental Unit row and then use a locking read of the cache, because a plain read under REPEATABLE READ missed a parallel writer's rows (the concurrency test caught this). Units are locked before any plain read, because MariaDB 11.8 snapshot isolation rejects a locking read of rows changed after the snapshot (error 1020); local MariaDB 10.11 needs `innodb_snapshot_isolation=ON` to reproduce it. Pooled units are checked by peak concurrent quantity, not the sum of all overlapping rows. A Rental Block fills the unit completely, whatever its mode. The "capacity" case is covered by pooled `quantity_available`; a separate per-person capacity check (Rental Item `capacity_people`) is not enforced yet.

## Phase 7: Next-level features (approved 2026-11-27, all 250, one PR)

Source: the approved proposal list; numbers are stable IDs (F001 to F250). ⭐ = built first. Items needing an external provider ship as an adapter interface with a test double.


### A. Bookings (1-20)

- [x] **F001** ⭐ Recurring bookings: weekly or monthly repeat rule that creates a series of bookings with conflict report. (L) API and service; repeat controls in the booking form deferred.
- [x] **F002** ⭐ Group and multi-unit bookings: one booking, many units, split by guest or department. (M)
- [x] **F003** Booking templates: save a line set (unit, extras, duration) and reuse it. (S) New DocType Rental Booking Template; `api.booking.save_template` and `create_from_template`; booking page has a Save as template panel; a New from template screen is still deferred.
- [x] **F004** Quick rebook: "book again" from a past booking with new dates. (S) API plus a Book again panel on the booking page.
- [ ] **F005** Early check-in and late check-out requests with approve flow and fee. (M)
- [x] **F006** Booking amendment history with diff view and who changed what. (M) `api.booking.amendment_history` (services/amendments.py) lists field, line and charge changes from the Version log with read permission on the booking. Deferred: diff screen.
- [ ] **F007** Overbooking mode: configurable overbook percentage per type with auto-resolve suggestions. (M)
- [x] **F008** Minimum and maximum stay rules per season and per day of week. (M) Rental Type table `stay_rules` (Rental Stay Rule: season dates, arrival weekday, min and max days); every matching row applies, strictest wins.
- [x] **F009** Turnover-day restrictions (arrival and departure only on set weekdays). (S)
- [x] **F010** Booking source tracking (walk-in, web, phone, partner) with filter. (S) Source filter, column and grouping on the bookings list.
- [x] **F011** Internal notes and @mentions on bookings. (S) Notes are comments (shown in activity); `@email` mentions notify users who can read the booking.
- [x] **F012** Booking tags and colour labels shown on the calendar. (S) Colour label only; free-form tags use Frappe tags (see F020).
- [ ] **F013** Blocks UI: block a unit for maintenance or owner use from the calendar. (M)
- [ ] **F014** Split stay: move a guest between units mid-stay without rebooking. (M)
- [ ] **F015** Booking merge and split tools for staff. (M)
- [x] **F016** Auto-assign best unit: choose a unit by rules (least waste, closest, preferred floor). (M) `services/unit_assign.py` ranks free units by `least_waste`, `preferred_location` or `least_used`; `api.unit.best_unit`. Deferred: auto-fill in the booking form and a rule setting per type.
- [x] **F017** Customer preferences carried to bookings (accessible room, quiet floor). (S)
- [x] **F018** No-show detection job with fee and unit release. (S) No-show fee deferred (staff cancel under the policy).
- [x] **F019** Quote mode: send a priced quote that holds availability for N days and converts to a booking. (M) Quote (`Rental Quote`, `services/quotes.py`, `api.quote`): sending creates a held booking priced by the normal engine and keeps the hold to the end of the last valid day; accept confirms it, decline or a daily expiry releases it. Staff screen `/rental/quotes` (list, create, send, accept, decline) and an email to the customer when sent. Follow-up done: each sent quote has a secret link `/rental/quote/<token>` (in the email and returned by `send_quote`) where the customer accepts or declines without signing in (`api.quote.view_by_token`, `respond_by_token`, rate limited).
- [x] **F020** Bulk actions on bookings list (confirm, cancel, export, assign tag). (S) API only; list checkboxes and export deferred.

### B. Pricing and promotions (21-38)

- [x] **F021** ⭐ Rate card editor UI replacing the placeholder, with season and weekday grid. (L)
- [x] **F022** ⭐ Promo codes: percent, fixed, free night, usage limits, validity dates. (M)
- [ ] **F023** Dynamic pricing by occupancy: price rises as availability falls. (L)
- [x] **F024** ⭐ Last-minute and early-bird discount rules. (M)
- [x] **F025** Length-of-stay discounts (7+ nights, monthly). (S)
- [ ] **F026** Corporate rate agreements per customer group with negotiated price lists. (M)
- [x] **F027** Loyalty points: earn on spend, redeem as discount. (L) Points ledger `Rental Loyalty Entry` (`services/loyalty.py`, `api.loyalty`); settings in Rental Settings (off by default); a returned rental earns points once via the `rental_event_handlers` hook; points redeem into credit (F043). Points show and convert to credit on `/rental/my-account`; staff adjust them on the customer page. Deferred: tiers and point expiry.
- [x] **F028** Gift cards and vouchers sold on the website. (L) Staff issue cards (`api.gift_card.issue_card`), the holder redeems a code once into credit (F043); expiry job; codes are 12 characters without look-alikes. Staff screen `/rental/gift-cards` (issue, list, cancel); customers redeem on `/rental/my-account`. Deferred: selling cards on the website (needs a payment provider) and the emailed card design.
- [ ] **F029** Package deals: unit plus extras bundle at one price. (M)
- [ ] **F030** Tax rules per location and per customer (VAT exempt, tourist tax). (M)
- [x] **F031** Tourist or city tax per person per night line. (S) Charge basis `Guest-Time` (per guest per unit of time) and a `guests` field on the booking; the booking form and public quote do not ask for guests yet.
- [x] **F032** Price simulator screen: pick a unit and dates, see the full breakdown and which rules fired. (M) Price simulator screen under Setup (item, dates, qty, guests, coupon; shows the rule per line, charges, taxes, deposit); uses the pricing quote API, saves nothing.
- [x] **F033** Bulk price update with preview (raise all rates 5% from a date). (M) API; Bulk price screen under Setup (preview, then apply).
- [ ] **F034** Multi-currency quoting with locked exchange rate at booking. (M)
- [x] **F035** Price rounding rules (nearest 5, 0.99 endings). (S)
- [x] **F036** Surcharges: extra guest, pet, cleaning, with per-type config. (S) Charge basis `Guest` (per guest) covers extra guest fees; pets and cleaning are ordinary optional charges on the rate card; a pet count is deferred.
- [ ] **F037** Seasonal calendar visual editor with holiday import. (M)
- [x] **F038** Price change audit log and rollback. (S) Rental Price Change log written on every rate card save; history and rollback API (`bulk_price.price_history`, `rollback_price_change`). Deferred: rows added or removed are not logged or rolled back. Screen: staff page Price changes (`/rental/price-changes`) with roll back, screenshot `price-changes-f038.png`.

### C. Billing and subscriptions (39-54)

- [x] **F039** ⭐ Customer statement of account (PDF and portal) with open items. (M)
- [x] **F040** ⭐ Dunning: automated overdue reminder ladder with late-fee escalation. (M)
- [x] **F041** Proration for mid-cycle start, end and plan changes. (M) Proration helpers (`services/proration`); wiring into the billing schedule deferred.
- [x] **F043** Credit balance on account applied to the next invoice. (M) Ledger `Rental Credit Entry` (`services/credit.py`, `api.credit`: balance, statement, add_credit); `apply` uses credit up to the balance and never below zero. Balance and statement on the customer page (staff can add credit) and on `/rental/my-account`. Follow-up done: with Rental Settings `auto_apply_credit` on (default off), a new rental invoice takes the customer's credit off as a discount up to its total and writes an Applied ledger row once; cancelling the invoice gives the credit back.
- [x] **F044** ⭐ Invoice preview before the job runs, with edit and skip. (M)
- [x] **F045** Pause and resume a subscription with billing holiday. (M) `api.billing_holiday.pause/resume` skip and restore Planned rows in a date range; screen: staff page Activity feed (`/rental/activity-feed`), screenshot `activity-feed-f101.png`.
- [ ] **F046** Upgrade and downgrade of rented item mid-contract with credit. (L)
- [ ] **F047** Split billing: bill several payers (company and employee) per booking. (M)
- [x] **F048** Billing calendar view: all upcoming invoices by date and total. (S) `api.statement.upcoming`; the calendar screen is deferred. Screen: staff page Billing calendar (`/rental/billing-calendar`) with a Billing holiday panel for F045 pause and resume, screenshot `billing-calendar-f048.png`.
- [x] **F049** Invoice batching by customer email schedule. (S) Customer `rental_invoice_batch` (Weekly Monday, Monthly 1st) holds due period rows and sends one invoice on the batch day; no email-time setting yet.  Setting editable on the Customer 360 screen (with message language).
- [x] **F050** Recurring extras (monthly cleaning) as separate schedule lines. (S) Booking `recurring_extras` table; each extra gets its own tagged schedule rows (`extra_label`) and one invoice line per period; extras are not part of `net_total`. Desk form only, no portal screen.
- [x] **F051** Rent escalation by index with automatic notice letter. (M) `services/escalation.py`: preview with notice letter, apply once per effective date (amendment plus `rent_escalation_notice` event). Screen deferred.
- [x] **F052** Write-off wizard for small balances. (S) `services/write_off.py`: candidates and write-off by Journal Entry against Rental Settings write-off account, capped by the write-off limit (0 = off). Deferred: wizard screen, consolidated invoices. Screen: staff page Write off (`/rental/write-off`), pick invoices and write off, screenshot `write-off-f052.png`.
- [ ] **F053** Revenue recognition schedule for prepaid long stays. (L)
- [ ] **F054** Self-billing statements for owners or providers. (M)

### D. Payments (55-68)

- [x] **F055** ⭐ Card pre-authorisation hold and capture on check-in. (L) Stripe manual-capture adapter; UI for the check-in screen deferred.
- [x] **F056** ⭐ Second gateway adapter (regional, e.g. Paymob or Tap) behind the same adapter interface. (L)
- [x] **F058** Payment links by SMS or WhatsApp for outstanding balances. (S) WhatsApp link (SMS provider deferred); F065 deposit-only link uses purpose=Deposit.
- [x] **F059** Partial and instalment payment plans on a booking. (M) Plans split a booking total (or a given amount) into weekly or monthly instalments (`Rental Payment Plan`, `services/payment_plans.py`, `api.payment_plan`); staff record each payment; a daily job marks late ones Overdue with one `payment_reminder` each. Staff manage the plan in the booking's Payment plan tab. Follow-up done: the customer sees the plan, read-only, on their portal booking (`portal.detail.payment_plan`). Deferred: linking instalments to invoices automatically.
- [ ] **F061** Cash drawer and POS-style counter payment screen. (M)
- [x] **F062** Refund workflow with approval threshold. (M) Deposit refunds above `refund_approval_threshold` need a manager role; a full refund request and approval queue is deferred.
- [x] **F065** Pay-by-link for deposits only. (S)
- [x] **F067** Security deposit alternative: waiver insurance fee. (M) Rental Deposit Rule `waiver_percent` offers it; a booking with `deposit_waived` has a zero deposit and a manual "Deposit waiver" charge (percent of rent and other charges, recalculated on every pricing, `services/deposit_waiver.py`). `checkout.start` accepts `waive_deposit`. Deferred: the checkbox in the public booking flow and a real insurer (F153).
- [x] **F068** Surcharge for card payments, configurable per method. (S) `services/surcharge` calculates the fee from Rental Settings; charging it at the gateway is deferred.

### E. Customer portal and website (69-88)

- [x] **F069** ⭐ Customer self check-in with ID upload and e-signature before arrival. (L) Typed signature and private ID file; portal screen deferred.
- [x] **F070** Online document upload (ID, licence) with staff verification queue. (M) Rental Customer Document; portal upload on My account, staff queue page "Document verification" (verify or reject with reason). Deferred: expiry reminders for customer documents (`services/customer_documents.expiring` exists).
- [x] **F071** Saved guest profiles and companions. (S) `api.wishlist.companions/save_companions`; the booking form does not use them yet.
- [x] **F072** Reviews and ratings after return, moderated, shown on item pages. (M) Reviews (`Rental Review`, `services/reviews.py`, `api.review`): one per returned booking, starts Pending, staff approve or reject with an optional public reply; approved reviews, the average and the count show on the public item page (first name and initial only). Staff moderate on `/rental/reviews`; customers review a returned booking on its My bookings page.
- [x] **F073** Wishlist and compare items. (S) `api.wishlist` save and compare; the SPA screens are deferred.
- [x] **F075** Photo galleries with 360 or video embed. (S) Rental Item Image gains media type and embed URL (YouTube, Vimeo, Matterport, Kuula only); item page context returns `media`. Deferred: gallery rendering in the item page template.
- [x] **F076** Item calendar widget showing free dates on the public page. (S) Already delivered with the public item page (T34): a month calendar fed by `api.public.calendar` (see screens/public-item-page-t34.png).
- [ ] **F077** Multi-language public catalogue with per-language item text. (M)
- [x] **F078** SEO: structured data (schema.org Product and Offer) and sitemap. (S) Product and Offer JSON-LD on item pages; Frappe generates the sitemap for published web views.
- [ ] **F079** Embeddable booking widget for external sites (iframe or script). (M)
- [ ] **F080** Customer chat or message thread per booking. (M)
- [x] **F081** Upsell step in the booking flow (extras, insurance). (S) Rental Charge `is_upsell` and `upsell_blurb`; the Extras step shows them first as recommended add-ons. Insurance as a bookable product is F067.
- [x] **F082** Add-on shop: buy extras after booking. (M) `api.portal.addons_offered` and `buy_addon` (idempotency key, quantity 1 to 20): extras from the item's rate card are queued as billable events (type Other) on a confirmed or checked-out booking, so they join the next invoice. Portal booking page has an Add-ons section.
- [x] **F083** Referral links with reward. (M) One code per customer (`Rental Referral`, `services/referrals.py`, `api.referral`); a new customer applies it before their first rental; the referrer gets `referral_reward` as credit (F043) once, when that rental is returned. Self-referral and repeat referrers are refused. Code, referrals and applying a friend's code show on `/rental/my-account` (when the reward is above zero). Deferred: shareable link landing page and sign-up form field.
- [x] **F084** Magic-link login for guests. (S) `health.magic_link_enable` turns on Frappe's email sign-in link with a short expiry; login-page button copy deferred.
- [x] **F085** Portal: download invoices, receipts and contracts in one place. (S) `api.portal.documents`; the portal screen is deferred.
- [x] **F086** Portal: report an issue during the rental, with photo. (M) Rental Issue DocType; customers report on a confirmed or active booking with an optional photo (`api.issues`), staff alert `issue_reported`, staff page "Customer issues" to resolve.
- [x] **F087** Portal: request extension and see the price instantly. (M) `api.portal.extension_quote` shows the extra price and availability; submitting the extension request is deferred.
- [ ] **F088** Branded white-label theme settings (logo, colours, domain). (M)

### F. Staff app UX (89-108)

- [x] **F089** ⭐ Real dashboard replacing the placeholder: today arrivals, departures, overdue, revenue, occupancy. (L)
- [x] **F090** ⭐ Global search (Ctrl+K) across bookings, customers, units. (M)
- [x] **F091** Saved filters and views per user. (M) `api.staff_views.list_filters/save_filter/delete_filter`; list screens do not use them yet.
- [x] **F092** Keyboard shortcuts and command palette. (S) `api.staff_views.commands` lists the palette entries by permission; the Ctrl+K palette screen is deferred.
- [x] **F093** Dark mode. (S) Light, dark and auto theme (follows the system), toggle in the sidebar, kept per browser. Some alert boxes still use fixed light colours.
- [x] **F094** Today board: kanban of arrivals, in-house, departures. (M) `api.staff_views.today_board` data; the kanban screen is deferred. Screen: staff page Today board (`/rental/today-board`), screenshot `today-board-f094.png`.
- [ ] **F095** Calendar: zoom levels, week, month, grouping by location. (M)
- [x] **F096** Calendar: unit status colours (dirty, clean, maintenance). (S) Dot per unit status (available, occupied, turnaround).
- [ ] **F097** Inline edit on lists. (M)
- [x] **F098** Bulk CSV export from every list. (S) Bookings list has the button; other lists to follow through the report builder export.
- [x] **F099** ⭐ Customer 360 page: bookings, invoices, deposits, notes, timeline. (M)
- [x] **F100** Unit 360 page: history, utilisation, maintenance, photos. (M) `api.staff_views.unit_360` data (bookings, blocks, housekeeping, utilisation); the page is deferred. Screen: `/rental/unit-360/<unit>`, opened by the 360 view button on a unit, screenshot `unit-360-f100.png`.
- [x] **F101** Activity feed of everything happening, filterable. (M) `api.staff_views.activity_feed` data. Screen: staff page Activity feed (`/rental/activity-feed`), screenshot `activity-feed-f101.png`.
- [ ] **F102** Print layouts: handover form, contract, booking confirmation (custom per type). (M)
- [x] **F103** Undo toast for destructive actions. (S) `lib/undo.js` and `UndoToast.vue`: the action waits 6 seconds, Undo cancels it, leaving the page runs it. Used for cancelling a gift card and declining a quote; other destructive buttons can adopt `undoable()`.
- [x] **F104** Drag-and-drop attachments with preview. (S) Private files on bookings, handovers and damage reports (`api.attachments`); the upload widget is deferred.
- [x] **F105** Role-based home screens (front desk, manager, technician). (M) `api.staff_views.home_layout` by role; the SPA does not redirect on it yet.
- [x] **F106** User preferences: timezone, date format, default location. (S) Stored per user (`api.preferences`); the SPA settings screen is deferred.
- [x] **F107** Favourites and recent items sidebar. (S) Favourites and recent list API; the sidebar UI is deferred.
- [ ] **F108** Offline-tolerant forms with retry banner. (M)

### G. Notifications and communication (109-122)

- [x] **F109** ⭐ WhatsApp notifications through a provider adapter (templates, opt-in). (L)
- [x] **F111** Notification preferences per customer (channel, language). (S) Language override and muted events on the customer; applied to WhatsApp messages (email and SMS follow the same fields when added).
- [x] **F112** Digest email to managers (daily arrivals, overdue, alerts). (S) Opt-in in Rental Settings; daily job to Rental Managers.
- [ ] **F114** Template editor with live preview and test send. (M)
- [x] **F115** Automated review request after return. (S) `review_requested` event one day after return; the review form itself is F072.
- [x] **F116** Pre-arrival message with check-in instructions and door code. (S) `pre_arrival` event the day before; door codes are not stored yet, so the message carries the booking details only.
- [x] **F117** Escalation rules: alert unread for N hours goes to manager. (S) Hourly job; "Escalate unread alerts after (hours)" in Rental Settings (0 = off). Settings screen: "Message limits and escalation" section, screenshot `settings-limits-f121.png`.
- [x] **F118** ⭐ Slack and Teams webhooks for key events. (S) Posts `{"text": ...}` to one https URL after commit; per-event filter in Rental Settings.
- [x] **F119** Calendar invite (ICS) attached to confirmations. (S) `api.portal.calendar_invite` returns the .ics; attaching it to the confirmation email is deferred.
- [ ] **F120** Inbound email to booking thread. (M)
- [x] **F121** Quiet hours and rate limits for outbound messages. (S) Quiet hours (may cross midnight) and a per-customer hourly cap in Rental Settings; WhatsApp messages that must wait are parked and released by an hourly job. Email follows Frappe's own queue; Screen: Settings page, "Message limits and escalation" (`api.alerts.save_limits`), screenshot `settings-limits-f121.png`.
- [x] **F122** Notification log with delivery status and resend. (S) `notification_log.list_messages` and `resend` (staff API) over the Email Queue rows of Rental Event Log. Screen: staff page Notification log (`/rental/notification-log`) with status filter and Resend, screenshot `notification-log-f122.png`.

### H. Reporting and analytics (123-140)

- [x] **F123** ⭐ Report builder UI over the existing report services: pick columns, filters, group. (L) Fixed set of sources; saving report definitions deferred.
- [x] **F124** Forecast report: expected occupancy and revenue for the next 90 days. (M) `analytics.forecast` and API; chart deferred.
- [x] **F125** RevPAR, ADR and occupancy KPIs for stay-based types. (S) API and tests; screen deferred.
- [x] **F126** Cohort and repeat-customer report. (M) New vs repeat split and top customers; cohort retention table deferred.
- [x] **F127** Channel and source performance. (S) API and tests; report screens deferred.
- [x] **F128** Cancellation and no-show analytics. (S) API and tests; report screens deferred.
- [x] **F129** Damage cost per unit and per customer. (S) API and tests; report screens deferred.
- [x] **F130** Utilisation heatmap by unit and weekday. (M) Hours per unit and weekday; heatmap screen deferred.
- [x] **F131** Price vs demand chart. (M) `analytics.price_vs_demand` and `api.analytics.price_vs_demand` give per-day occupancy and average price. Screen: staff page Price vs demand (`/rental/price-vs-demand`), occupancy bars and average price line in plain SVG, screenshot `price-vs-demand-f131.png`.
- [ ] **F132** Scheduled reports by email as PDF or CSV. (M)
- [x] **F133** Margin report: revenue minus maintenance and cleaning cost. (M) Margin per unit: revenue minus cleaning, maintenance (finished housekeeping tasks, new `cost` field) and damage cost; API and screen. Deferred: a cost on blocks and maintenance plans, and a per-type view.
- [x] **F134** Deposit liability and aging report. (S) API and tests; report screens deferred.
- [x] **F135** Tax summary report for filing. (S) API and tests; report screens deferred.
- [x] **F136** Booking funnel (search, quote, hold, confirm). (M) Held, confirmed and cancelled from the event log; search and quote steps need tracking first.
- [x] **F137** Staff performance (bookings, handover time). (S) Bookings and handovers per user; handover time deferred.
- [ ] **F138** Custom dashboards: drag tiles, save per role. (L)
- [x] **F140** Benchmark against previous year with comparison toggles. (S) Revenue only, API and tests; toggle UI deferred.

### I. Integrations (141-156)

- [x] **F141** ⭐ Channel manager sync (iCal in and out, then OTA connector interface). (L) iCal in and out; OTA connector interface deferred.
- [ ] **F143** Accounting export beyond ERPNext (QuickBooks, Xero) via journal CSV. (M)
- [ ] **F146** Zapier and n8n friendly webhooks catalogue with signed payloads. (M)
- [ ] **F147** Outgoing webhook UI with delivery log and retry. (M)
- [ ] **F148** Public REST API keys with scopes and usage metering. (M)
- [ ] **F149** OpenAPI spec and generated TypeScript client. (M)
- [ ] **F155** ERPNext HR link: staff schedule vs handover load. (M)
- [ ] **F156** ERPNext Project and Asset sync for long-term rentals. (M)

### J. Mobile and field (157-168)

- [x] **F157** ⭐ Installable PWA for staff with camera scan for handover. (L)
- [ ] **F158** Technician mobile view for visits and checklists. (M)
- [ ] **F159** Offline handover with sync on reconnect. (L)
- [ ] **F160** Photo annotation for damage. (M)
- [ ] **F161** Signature pad optimised for touch. (S)
- [ ] **F162** Voice notes on handover and visits. (M)
- [x] **F163** Geolocation stamp on handover and return. (S) Latitude, longitude, accuracy on the handover via `checkout`/`checkin`; "Stamp my location" button on the Handovers screen, screenshot `handover-fuel-location-f224.png`.
- [ ] **F165** Mobile today view with swipe actions. (M)
- [ ] **F166** NFC tag support for units. (M)
- [ ] **F167** Biometric unlock for the PWA. (S)
- [ ] **F168** Low-bandwidth mode. (S)

### K. Security and compliance (169-180)

- [x] **F169** ⭐ Audit trail UI: who viewed or changed sensitive fields, exportable. (M) Change log API and CSV export; "who viewed" is not recorded by Frappe core, deferred.
- [x] **F170** Two-factor enforcement for staff roles. (S) `health.two_factor_enforce` flags staff roles and System Settings; wizard step deferred.
- [x] **F171** Field-level masking of ID numbers and PII with reveal log. (M) `services/pii.py` masks Rental Check In `id_number`; `reveal_id` needs a reason, is limited to Admin or Manager and logs a comment. Deferred: masking in the screens and other PII fields.
- [x] **F172** GDPR tools: export and erase a customer's data. (M) `services/gdpr.py`, `api.customer.export_data` and `erase_data` (System Manager or Rental Manager): export lists customer, consent, contacts, bookings, check-ins, credit, reviews; erase anonymises, removes contacts and ID files, refused while a booking is open, repeatable. Invoices and bookings stay. Deferred: staff screen.
- [x] **F173** Data retention policies with scheduled purge of ID images. (M) Rental Settings `id_retention_days` (0 keeps); daily `retention.purge_expired` deletes the private ID file and number of check-ins whose booking ended that many days ago; status and signature stay. Deferred: other file types.
- [x] **F174** IP allow-list for the staff app. (S) Rental Settings `staff_ip_allowlist` (addresses or CIDR); a `before_request` hook refuses staff-role users (not System Managers) on the rental API and desk from other addresses. A typo-only list is ignored so nobody is locked out.
- [ ] **F175** Approval workflows (discount, refund, write-off over limits). (M)
- [ ] **F176** Signed and timestamped contract PDFs with verification page. (M)
- [x] **F177** Rate limit dashboard and blocklist. (S) Blocklist done: Rental Settings `ip_blocklist` refused on rental API and public pages (System Managers exempt). Deferred: the rate-limit hit dashboard (Frappe does not log hits).
- [ ] **F178** Secrets rotation helper for gateway keys. (S)
- [x] **F179** Consent records (marketing, terms version) per customer. (S) Customer custom fields and `customer.record_consent`; portal consent checkbox deferred.
- [ ] **F180** Penetration-test checklist and automated ZAP run in CI. (M)

### L. Performance and reliability (181-190)

- [ ] **F181** Redis cache for availability search hot paths. (M)
- [x] **F182** Background job dashboard (queued, failed, retry). (M) System status page, tab Background jobs: queued, running and failed RQ jobs, failed scheduled jobs with retry for this app's own jobs (`services/job_monitor.py`).
- [ ] **F183** Archive old bookings to cold tables. (L)
- [ ] **F184** Search index with fast fuzzy match. (M)
- [ ] **F185** Load tests in CI with budget thresholds. (M)
- [x] **F186** Health-check endpoint and status page. (S) Public `health.check` (database, cache) for monitors; status page UI deferred.
- [x] **F187** Idempotency keys on all public POSTs. (S) `@idempotent` now on every record-creating POST (booking template, rebook, notes, waitlist, service requests, on top of create, checkout, payment request); guard test lists them.
- [x] **F188** Lock monitoring for availability contention. (M) `services/lock_monitor.py` times the unit lock in availability; slow waits, deadlocks and timeouts per day and per unit on the System status page.
- [x] **F189** Database maintenance command (reindex, vacuum). (S) `bench rental-db-maintenance` runs ANALYZE on rental tables; reindex and vacuum left to the DBA.
- [ ] **F190** Bundle size budget and lazy loaded routes. (S)

### M. Accessibility and i18n (191-200)

- [ ] **F191** More languages: French, Spanish, Turkish, Urdu starter packs. (M)
- [x] **F192** Translation management screen with missing-string report. (M) System status page, tab Translations: missing strings per language and saving a translation as a Translation record (`services/translations.py`).
- [ ] **F193** Hijri and Gregorian dual calendar display. (M)
- [ ] **F194** Locale-aware number, date and currency formats everywhere. (S)
- [ ] **F195** Screen-reader audit of the staff app, fixes. (M)
- [ ] **F196** High-contrast theme and reduced-motion mode. (S)
- [ ] **F197** Keyboard-only booking flow audit. (S)
- [ ] **F198** RTL check for PDFs and emails. (S)
- [x] **F199** Per-customer language on documents and notifications. (S) Customer language applies while customer Notifications and WhatsApp render; PDF print language deferred.
- [ ] **F200** Plain-language mode for the booking form. (S)

### N. Testing and developer experience (201-210)

- [x] **F201** ⭐ Visual regression tests with Playwright screenshots across both versions. (M) Screens saved per version as CI artifacts; no pixel baselines (they flake across hosts).
- [ ] **F202** Property-based tests for pricing and availability. (M)
- [ ] **F203** Mutation testing on services. (M)
- [ ] **F204** Seed data profiles (small, hotel, equipment, 100k load). (S)
- [ ] **F205** Dev container and one-command setup. (M)
- [ ] **F206** Storybook for shared Vue components. (M)
- [x] **F207** Compat shim inventory report in CI. (S) `scripts/compat_inventory.py` (`--check`); CI step deferred.
- [ ] **F208** API contract tests from OpenAPI. (M)
- [ ] **F209** Flaky-test tracker. (S)
- [x] **F210** Changelog automation from commit messages. (S) `scripts/changelog.py`; release workflow hook deferred.

### O. Onboarding and documentation (211-218)

- [x] **F211** ⭐ Guided setup wizard by business type with sample data. (M) Wizard buttons on Getting started.
- [ ] **F212** In-app product tour and tooltips. (M)
- [x] **F213** Sample data reset and clear buttons. (S) `services/sample_data.py`: clear unused sample items, units and rate cards (kept if in use) and reset by business type; buttons on Getting started.
- [ ] **F214** Import wizard with column mapping and dry run. (M)
- [ ] **F215** Template gallery (hotel, car, equipment, studio). (M)
- [ ] **F216** Embedded help and docs search. (M)
- [ ] **F217** Video walkthrough scripts and screenshots auto-generated. (S)
- [x] **F218** Setup health check page listing missing config. (S) API `health.setup_issues`; page deferred.

### P. Assets, maintenance and fleet (219-230)

- [x] **F219** ⭐ Preventive maintenance schedules per unit (hours, days, usage) with auto tasks. (L) Day-based intervals; usage-based intervals deferred.
- [x] **F220** Maintenance work orders and cost tracking. (M) `api.analytics.maintenance_cost` rolls finished maintenance task cost up by unit and month. Deferred: screen.
- [ ] **F221** Spare parts and consumables stock link to ERPNext stock. (M)
- [x] **F222** Unit lifecycle: purchase cost, depreciation, resale. (M) Rental Unit `purchase_date`, `useful_life_years`, `salvage_value`; straight-line `api.unit.depreciation`, `sell_unit` records sale and gain. Deferred: ledger posting and screen.
- [x] **F223** Warranty and service contract tracking. (S) Warranty and service contract dates on the unit with expiry alerts. Screen: staff page Unit expiry (`/rental/unit-expiry`), screenshot `unit-expiry-f223.png`.
- [x] **F224** Fuel and charge level on handover. (S) `fuel_level` on handover lines; Handovers screen has a Fuel / charge % column (`booking.checkout/checkin` lines accept `fuel_level`), screenshot `handover-fuel-location-f224.png`.
- [x] **F225** Odometer and hours capture with billing link. (S) Already delivered by T49: handover lines record `meter_reading` (odometer or hours), billed as overage.  No new code.
- [x] **F226** Inspection templates per type with pass or fail. (M) Rental Inspection Template per rental type and task type; new housekeeping tasks copy it as a checklist with Pass or Fail per check.
- [x] **F227** Recall and out-of-service flag cascading to future bookings. (M) `services/out_of_service.py`: `api.unit.flag_out_of_service` adds an open Maintenance block, sets the unit to Maintenance and comments on every held or confirmed future booking; `clear_out_of_service` and `bookings_needing_unit`. Deferred: auto-reassign and a staff screen.
- [x] **F228** Cleaning checklist with photo proof. (M) Checklist rows can require a photo (private file); a task cannot be Done until every check is answered; Housekeeping page in the staff app.
- [x] **F229** Unit documents (insurance, registration) with expiry alerts. (S) Insurance and registration dates with the same alert (`unit_document_expiring`); file attachments use F104.
- [x] **F230** Total cost of ownership per unit. (M) Rental Unit `purchase_cost`; `api.analytics.unit_cost_of_ownership` adds it to lifetime cleaning, maintenance and damage cost against lifetime revenue (net, paid back). Deferred: screen and depreciation (F222).

### Q. Contracts and services (231-240)

- [x] **F231** ⭐ Contract renewal proposals with side-by-side changes and e-sign. (M) Preview and accept API with term and indexation overrides; side-by-side screen and customer e-sign of proposals deferred.
- [x] **F232** Contract amendments approval workflow. (M) Rental Amendment Request DocType; request, approve (a second manager or admin applies it through `contracts.amend`) or reject with note; `api.contract_ops`; screen Amendment approvals (`amendment-approvals-f232.png`).
- [x] **F233** Service level tracking and credit for missed SLA. (L) `services/sla.py`: report per contract and `sla_credit_percent` of one billing period credited per breached visit (once each). Screen deferred.
- [x] **F234** Provider payouts and commission statements. (L) Rental Provider Payout DocType, `commission_percent` on Provider units, statement, create (idempotent) and mark paid. Screen deferred.
- [x] **F235** Contract milestones and reminders. (S) Milestones table on the contract and a daily `contract_milestone` reminder event; Contract screen has a Milestones tab (also lists price overrides), screenshot `contract-milestones-f235.png`.
- [x] **F236** Multi-site contracts with per-site schedules. (M) Visits are planned per allocation `site` and `site_schedule` groups allocations and visits by site. Screen deferred.
- [x] **F237** Clause library versions with change comparison. (M) Rental Clause Version rows and `version` on clauses; compare API; screen Clause library (`clause-library-f237.png`).
- [x] **F238** Bulk contract generation from templates. (M) `services/contract_bulk.py` creates draft contracts for many customers from a terms template, safe to rerun. Screen deferred.
- [x] **F239** Customer-specific price override on contracts. (S) `price_overrides` table (item, optional unit, rate) on the contract; `rate_overrides` key in `pricing.quote`; allocation rates still win; contract screen deferred.
- [x] **F240** Contract expiry heatmap and renewal pipeline. (S) `contract.renewal_pipeline` API (ending per month, auto-renew count); heatmap screen deferred.

### R. Automation and AI assistance (241-250)

- [x] **F241** ⭐ Rule engine: "when X then Y" automations with UI (tags, fees, alerts). (L) Rules with condition on the document: notify role, add tag, post to chat; fee and field-set actions deferred.
- [ ] **F245** Demand forecasting suggestions for pricing. (L)
- [x] **F246** Anomaly alerts (unusual refunds, discount abuse). (M) `services/anomalies.py` daily run emits `anomaly_detected` for discounts over a Rental Settings percentage and refunds far above average. Deferred: dashboard tile.
- [x] **F248** Smart overdue prediction for customers. (M) `services/overdue_risk.py` score and ranking; screen Overdue risk (`overdue-risk-f248.png`).
- [x] **F249** Auto-generated contract summaries for customers. (S) `contract.summary` builds the text from contract fields; customer portal block deferred.
- [x] **F250** Weekly "what changed" digest written by AI for managers. (S) Monday email of weekly counts vs the week before, for managers with the daily digest on; AI-written wording deferred.

> F039 notes: statement of account is data plus API (`api.statement.get` for staff, `mine` for the portal); a PDF print format and the portal screen follow with the portal batch. F040 notes: dunning fires a `payment_reminder` event per overdue invoice at 1, 7, 14 and 30 days past due (email template is installed disabled); automatic late-fee escalation is deferred to a follow-up on top of T24 billable events.
