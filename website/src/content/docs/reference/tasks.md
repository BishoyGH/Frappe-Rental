---
title: "Task backlog"
---


Open tasks only; ticked tasks (T00 to T60, F001 to F338) are in git history. Work top to bottom, one fresh thread per phase. Rules are in `CLAUDE.md`; the behaviour docs are `DECISIONS.md`, `INVOICING.md`, `CONTRACTS.md` and `COMPATIBILITY.md` (v15 and v16). Every task must pass on both versions.

## Open

- [ ] **T54b Postgres support (optional).** Build: enable the Postgres CI leg, fix SQL portability issues. Done when: tests pass on Postgres for both versions. Needs: T38. Progress (not ticked until green): CI job `tests-postgres` (allowed to fail), `postgres_image` per major in `ci/versions.yml`; SQL reviewed: `timestampdiff` ordering moved to Python in `staff_ops.find_booking`, `ifnull` became `coalesce`, staff alerts guard with a savepoint. Every other raw query is plain SQL that Frappe translates (backticks, `for update`, tuples). First Postgres run is still to do. *Status: not done, kept optional. Install works on Postgres for both majors (CI job `tests-postgres`, non-blocking), but about 77 tests fail on each: ERPNext's own Sales Invoice submit raises a GroupingError in `update_voucher_outstanding` on Postgres, which aborts the transaction and cascades. We cannot patch ERPNext. Postgres is therefore not in the supported list. Smaller own-code issues (NUL bytes in fuzz input, one injection probe test, missing User ids in fixtures) remain if Postgres is revisited after ERPNext fixes it.*

## Audit batch (A001 to A0xx, 2026-12-07): clean up, extend native, restructure

Approved by Bishoy 2026-12-07. Rule: extend native Frappe and ERPNext (custom fields, links, hooks) wherever it serves the purpose; keep an own DocType only when native cannot express the behaviour, and record why in `DECISIONS.md`. PDF handouts are dropped. No client has installed the app, so no data-migration patches are needed: replaced DocTypes are deleted with their code and tests. Docs-only tasks do not run CI. One fresh thread per phase.

Phase 0: repo cleanup (docs only)
- [x] **A001** Retire dead docs. (S) Delete `website/src/content/docs/reference/handouts.md`, `website/src/content/docs/reference/egypt_presets.md`, `docs/ACCEPTANCE_PHASE2.md` (move its one-paragraph summary into the test docstring), `website/src/content/docs/reference/niche_pack.md` (keep user-facing facts in `website/src/content/docs/reference/machines.md` and `docs/guide/`), `docs/guide/supported-versions.md`, `docs/api/openapi.yaml` (and its mention in `DECISIONS.md`). Fix every link to them.
- [x] **A002** Merge small docs. (S) `FINAL_DECISIONS.md` into `DECISIONS.md`; `PENTEST.md` into `SECURITY.md` (update `zap.yml` and `test_security.py` references); `RELEASE.md` into `DEV.md`; `INDUSTRIES.md` into `docs/guide/admin-setup.md` (update the README link).
- [x] **A003** Shrink the big docs. (M) `TASKS.md`: keep open tasks and this batch only (git history keeps the ticked ones). `CHECKPOINT.md`: replace with a status page of about 3 kB and move subsystem notes (report packs, guarding, machines) into the docs of those features. `PLAN.md`: trim to the data model and API reference. Update the source-of-truth list in `CLAUDE.md` and the README links. Keep `docs/guide/walkthroughs/` (video scripts stay).
- [x] **A004** Remove handout tooling. (S) Close PR 91 if still open; make sure no `docs/handouts/`, handout scripts or handout wording is on `main` (README, `CLAUDE.md`).

Phase 1: safety
- [x] **A005** Uninstall hooks. (S) `before_uninstall` removes our custom fields, Print Formats, Notifications, roles and workspace; test installs then uninstalls on both versions.
- [x] **A006** Shared permission guard. (M) One `require_roles(...)` helper used by every whitelisted endpoint (about 465), no logic change beyond the check; test fails for any endpoint without one. Resolve the inconsistent patterns (service-level, `_staff()` only blocking Guest, none).
- [x] **A007** Bare `ignore_permissions=True`. (S) Add the required comment and a test to each of the 17 that lack one (e.g. `industry_presets.py`, `ical.py`, `metering.py`), or remove the flag.
- [x] **A008** Patch convention. (S) Keep `patches.txt` ready (header and one example comment), document in `DEV.md`; make `after_migrate` cheaper by skipping steps that are already applied.

Phase 2: extend native (each task: bench-check the native feature on v15 and v16, extend with custom fields and hooks, delete ours with its code and tests, add a one-line reason to `DECISIONS.md` for anything kept)
- [x] **A009** Webhook: extend the Frappe Webhook (custom fields plus hooks for signing, retries and the delivery log); drop Rental Webhook and Rental Webhook Delivery if the extension covers them.
- [x] **A010** Auto Email Report replaces Rental Scheduled Report; update `scheduled_reports.py`, the API and the page.
- [x] **A011** Issue replaces Rental Issue (booking link as custom field); one path with `cleaning.py` which already creates native Issues.
- [x] **A012** Quotation replaces Rental Quote if it can carry booking dates, units and the expiry and accept flow; otherwise keep and document why. Checked, kept; reason in DECISIONS.md.
- [x] **A013** Pricing Rule and Coupon Code replace Rental Promo Code and Rental Discount Rule; rental-only conditions (duration, season) as custom fields. Checked, kept; reason in DECISIONS.md.
- [x] **A014** Loyalty Program and Loyalty Point Entry replace Rental Loyalty Entry; referrals stay. Checked, kept; reason in DECISIONS.md.
- [x] **A015** Asset Maintenance replaces Rental Maintenance Plan for asset-backed units; decide and document the plain-unit case. Checked, kept; reason in DECISIONS.md.
- [x] **A016** Native Workflows replace Rental Approval Request for Booking, Contract, Amendment and Renewal approvals. Checked, kept; reason in DECISIONS.md.
- [x] **A017** Check Rental Timer, Rental Cash Session and Rental Credit Entry against Timesheet, POS Opening and Closing Entry and native advances; replace or keep with a recorded reason. Checked, kept; reason in DECISIONS.md.
- [x] **A018** Reason log. (S) `DECISIONS.md` gets one line per own DocType that stays (booking, unit, contract, rate card, handover, meter, guard, shift, gift card and the rest) saying why native cannot do it.

Phase 3: modules
- [x] **A019** Split the single `Rental` module into about 8 (Rental, Rental Contracts, Rental Billing, Rental Operations, Rental Guarding, Rental Cleaning, Rental Machines and Meters, Rental Setup): `modules.txt`, each DocType's `module`, one workspace per module with shortcuts and number cards, custom fields `module` value. Align with the SPA sidebar groups. Tests on both versions.

Phase 4: Desk fit
- [x] **A020** Report packs as native Script Reports, Number Cards and Dashboard Charts (the registry stays the source). One Script Report `Rental Report Pack` (pick the report), one Custom Number Card per KPI and a Revenue Dashboard Chart, created on migrate by `services/operations/desk_cards.py`.
- [x] **A021** Desk form buttons on Booking, Contract and Handover (confirm, invoice, hand over) calling the same services as the SPA. Booking: Hold, Confirm, Create Invoice; Contract: Countersign, Invoice Due Charges (new `api.contract.invoice_due`); Handover: Hand over.
- [x] **A022** Print Formats for invoices, receipts and the handover form where the three bundled layouts do not cover them. Added `Rental Invoice` (Sales Invoice) and `Rental Receipt` (Payment Entry); the handover form already existed.

Phase 5: code structure
- [x] **A023** Group `services/` (190 files) into subpackages matching the modules, with temporary re-export shims; update `hooks.py`, docs, tests and the OpenAPI generator. Done: 9 subpackages (core, contracts, billing, operations, guarding, cleaning, machines, setup) and every import, hook, doc and workflow path rewritten, so no shims were needed.
- [x] **A024** `services/_common.py` for the helpers repeated in 3 to 9 files (`_check`, `_rows`, `_precision`, `_company`, `_lock`, `_post`). Done: `services/_common.py` holds the helpers that were identical (`day_bounds`, `lock_doc`, `require_any_role`, `require_permission`); the other same-named helpers differ in behaviour and stay (DECISIONS.md).
- [x] **A025** Move presets (`industries.py`, `egypt.py`, `i18n.py`) and the report-pack registry to data files with a loader. Done: preset data and report-pack groups are JSON/text under `rental/presets/data/` read by `rental/presets/loader.py`; the module APIs are unchanged. The report registry stays decorator based (it binds each report to its function).
- [x] **A026** Split `report_packs.py`, `guarding.py` and `invoicing.py`. Done: `report_packs/` package (registry, business, guarding, cleaning, machines), `guarding` into attendance and incidents, `invoicing` into invoice_rows and consolidation; public names re-exported from the original module.
- [x] **A027** Coverage and `vulture` run to find real dead code and delete it; rename `test_batch*.py` files by feature; remove the shims from A023. Done: 4 unreferenced functions deleted, `test_batch*.py` renamed by feature. Left (used only by tests): `invoice_contract_events`, `plan_change`, `revenue_gl_total`, `signed_contract`. No shims existed to remove.
