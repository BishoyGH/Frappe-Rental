# Checkpoint: Phase 7 (F001 to F250)

Last updated 2026-12-06 (batch AA, platform and performance: F148, F149, F208, F181, F184, F183, F185, F178). Earlier 2026-12-06 (batch Z, field and offline: F108, F159, F166, F167, F079, F212, F215, F138). Earlier 2026-12-06 (batch Y, contracts and booking money: F014, F046, F047, F120, F155, F156, F176, F198, F221, plus the batch X leftovers). Earlier 2026-12-06 (batch X, timesheets: F251 to F258). Earlier 2026-12-04 (batch R: F013, F053, F054, F196 and screens for F233, F234, F236, F238, F051; batch P: F070, F086, F182, F188, F192, F213, F226, F228; batch O: F006, F016, F171, F220, F222, F246). Earlier: 2026-12-03 (after F121, F122, F187, F235). Read this first when picking the work up on a new thread.

## Where things are
- Work lands on `main` in batches: one draft PR per batch (about 8 features), one commit per feature (`F###: summary`), `docs/TASKS.md` ticked in the same commit. Threads run one at a time in a queue.
- Test locally first: `scripts/cloud-bench.sh test 16|15 --module ...`, `lint`; CI on v15 and v16 stays the authority.
- Progress: run `grep -c "\[x\] \*\*F" docs/TASKS.md`. Latest batch landed F121 (quiet hours, `services/outbound.py`), F122 (`services/notification_log.py`), F187 (`@idempotent` on creating POSTs, guard in `test_idempotent_posts.py`) and F235 (`services/milestones.py`). F239 was skipped: contract price overrides need a hook in booking pricing first.
- Rewards batch (F019, F027, F028, F043, F059, F072, F083) added credit, gift card, loyalty, referral, payment plan, quote and review DocTypes with services and APIs. Their screens now exist: staff Quotes, Gift cards and Reviews pages, a Payment plan tab on the booking, credit/points/referral on the customer page; portal `/rental/my-account` and a review form on a returned booking. Customer-facing ledger writes use `ignore_permissions` inside the service (the API checks ownership); `test_rewards_portal` runs them as a portal user. Credit auto-apply, the quote accept link and the portal payment plan were finished in the follow-up batch (below).
- Not yet done: screenshots of new screens into `/mnt/project-files/screens/`, README "Try it locally" refresh.

## Batch X (2026-12-06, timesheets, with screens)
F251 to F258. New DocTypes: Rental Timer (one per user), Rental Visit Part, Rental Timesheet Rate (child of Rental Settings, "Hourly rate rules"). Settings: `timesheet_approval_required`, `unbilled_hours_days`. Custom fields on Timesheet (`rental_approval`, `rental_billed`, `rental_hours_drawn`, `rental_reject_reason`); `hours_logged` on Rental Contract Allocation; Billable Event gained `hours`, `hourly_rate`, `provider` and the type Parts. Services `timesheets.py` (rates, draw-down, approval, unbilled), `time_entry.py` (log, totals, timer), `visit_parts.py`; API `api/timesheets.py`; page Time entry (tabs My time, Approvals, Unbilled hours), Today board alert, hours on the portal booking and contract. Spec `e2e/batch-x.spec.js` (not re-runnable on the same data: it approves and bills the fixture rows). Decisions in DECISIONS.md. Deferred: a screen for the rate rules (desk form), a parts list on the booking page, logging against a contract without picking a booking.

## Batch Y (2026-12-06, with screens)
F014, F046, F047, F120, F155, F156, F176, F198, F221, plus the batch X leftovers (rate rules page, Parts tab on the booking, hours logged on a contract without a booking). New DocTypes: Rental Stay Change, Rental Booking Payer (child of the booking), Rental Task Part (child of the housekeeping task). Services `split_stay.py`, `split_billing.py`, `contract_verify.py`, `rtl.py`, `inbound_email.py`, `spare_parts.py`, `project_asset.py`, `hr_load.py`; APIs `stay_changes.py`, `hr_load.py`, `spare_parts.py`, `contract.verify_signed`. Pages Staff load, Spare parts, Rate rules; booking tabs Changes, Payers, Parts; public `/rental/verify/<contract>/<code>`. Page headers take `icon` and `hint` (a plain explanation under the title): use them for new groupings (F264). Custom fields: Sales Invoice `rental_payer_group` and `rental_payer_share`, Asset `rental_customer` and `rental_contract`, Project `rental_contract`, Item `rental_spare_part`. Spec `e2e/batch-y.spec.js`. Decisions in DECISIONS.md. Local note: v16 tests need `sites/assets/assets.json` (`{}`) in the bench or custom-field installs fail on the island check.

## Batch Z (2026-12-06, field and offline, with screens)
F108, F159, F166, F167, F079, F212, F215, F138. Frontend `lib/outbox.js` (`apiWrite` queues a change with an idempotency key when the network is down, `flush` on `online`, `cached` keeps the last copy of a read) and `OfflineBanner.vue`; used by the handover page (offline check-out and return, cached due list and booking states) and the staff booking form. `NfcButton.vue` (Web NFC) and the Rental Unit field `nfc_tag` (`find_unit` and handover lines know it). `lib/biolock.js` + `LockScreen.vue` (WebAuthn platform lock, per device, toggled in Settings "This device"). `lib/tour.js` + `ProductTour.vue` + `Tip.vue` (tour skipped for automated browsers). Embeddable widget: `services/embed.py` (allowed origins in Rental Settings, CSP `frame-ancestors` through an `after_request` hook), `public/js/rental_embed.js`, public route `/rental/embed`, page Booking widget. Template gallery: `wizard.gallery()` with new wizard kinds hotel, cars, studio; page Template gallery. Custom dashboards: DocType Rental Dashboard Layout (per user or per role), `services/dashboards.py`, Dashboard page Customise mode (drag, hide, save for me or for a role). Spec `e2e/batch-z.spec.js`. Unticked left: run `grep -c '^- \[ \] \*\*F' docs/TASKS.md`.

## Batch AA (2026-12-06, platform and performance, with screens)
F148, F149, F208, F181, F184, F183, F185, F178. New DocTypes: Rental API Key, Rental API Usage, Rental Secret Rotation, Rental Booking Archive; Rental Settings `archive_after_days` and `secret_max_age_days`. Services `api_keys.py`, `api_gateway.py` (decorator + registry for `api/v1.py`), `openapi.py`, `secret_rotation.py`, `search_cache.py`, `fuzzy_index.py`, `booking_archive.py`; `perf/budget.py` with `ci/perf-budget.json` and `.github/workflows/perf.yml`. Pages API access and Archive; generated `docs/openapi.json` and `clients/typescript/rental-api.ts` (run `python scripts/gen_openapi.py` with the bench Python after touching `api/v1.py`; a test fails otherwise). `hooks._also()` adds doc-event handlers without replacing existing ones. Spec `e2e/batch-aa.spec.js` (re-runnable). Decisions in DECISIONS.md. Deferred: archive of bookings that have invoices; a UI for `archive_after_days` (desk form only). Local note: a v15 site left half set up by the setup wizard fails with `country None`: set System Settings country and currency, then re-run the tests.

## Plan for the remaining queue (2026-12-06)
25 features left after batch Y (F014, F046, F047, F155, F156, F176, F198, F120, F221 are done). Three batches, one fresh thread each, about 8 to 10 features per draft PR, ordered by dependency. Estimate: 3 threads for Z, AA and AB, then AC (F259 to F268).

- **Batch Y, contracts and booking money (9): done.**
- **Batch Z, field and offline (8): done.** Was: F108, F159, F166, F167, F079, F212, F215, F138. F108 then F159 (offline handover reuses the retry queue). F138 is the large one; put it last and cut scope if needed.
- **Batch AA, platform and performance (8): done.** Was: F148, F149, F208, F181, F184, F183, F185, F178. F149 before F208 (contract tests use the OpenAPI spec); F148 feeds F149. F183 is large: needs a migration patch and a test on both versions.
- **Batch AB, quality and polish (9):** F191, F195, F197, F202, F203, F205, F206, F217, F180. Mostly tests, audits and tooling; F180 and F203 add CI jobs, so keep them optional or scheduled to protect CI time. F217 last (screens come from the finished app).
- **Batch AC, Egypt market, Arabic and calendars (F259 to F268, approved 2026-12-06; spec in `docs/EGYPT_PRESETS.md`):** order AC1 F259, F260; AC2 F261, F262; AC3 F263, F264 (icons and plain explanations for every category and preset); AC4 F265, F266 (data batches); AC5 F267, F268. Roughly 5 to 6 threads after Y, Z, AA, AB. Numerals both, switchable in Settings; churches only through rentals and subscriptions.

Rules: fresh thread per batch, one at a time; docs-only commits skip CI; status post after every 5 finished threads; screenshots into `/mnt/project-files/screens/` for every new screen. Carry-over from the deferred list above can ride along with the batch that touches the same area.

## Batch W (2026-12-04, with screens)
F007, F015, F061, F097, F158, F160, F162, F165, plus Print buttons on handovers and contracts (`lib/print.js`) and an indicative display currency in the public booking flow (`public.quote(display_currency=)`, not locked; the guest is charged in the booking currency). New DocTypes: Rental Cash Session (+ Rental Cash Entry); Rental Type `overbook_percent`. Services `cash_drawer.py`, `overbooking.py`, `technician.py`, `booking_tools.py`; `availability.capacity` and `is_available(overbook=)`; `attachments` accepts audio. Pages Cash drawer, Overbooked, My jobs, Mobile today (`SwipeRow.vue`), Files tab with `FilesPanel.vue` (voice notes, photo markup), inline edit on setup lists, Split or merge on a draft or held booking. Spec `e2e/batch-w.spec.js`. Unticked left: run `grep -c '^- \[ \] \*\*F' docs/TASKS.md`.

## Batch V (2026-12-04, with screens)
F077, F102, F114, F132, F143, F214, F216 and the quote-currency picker in the staff booking form (F034 carryover). New DocTypes: Rental Scheduled Report, Rental Item Translation (child of Rental Item); Rental Type gained three print format links. Services `print_layouts.py`, `accounting_export.py`, `scheduled_reports.py` (daily job), `template_editor.py`, `help_center.py` (articles in `frappe_rental/help/`), wizard functions in `importer.py`. Pages Import data, Accounting export, Scheduled reports, Email templates, Help; Print button on the booking. Spec `e2e/batch-v.spec.js`. Local screenshots need `sites/assets/frappe_rental` symlinked to the app's `public` folder, and that folder removed again before running `get_print` tests. Unticked left: run `grep -c '^- \[ \] \*\*F' docs/TASKS.md`.

## Batch U (2026-12-04, with screens)
F023, F026, F034, F037, F245, F193, F194 (frontend: `lib/format.js`, `lib/access.js` Hijri switch) and the package picker in the staff booking form. New DocTypes: Rental Occupancy Rule, Rental Rate Agreement; booking fields `quote_currency`, `exchange_rate`, `quoted_total`. Services `demand_pricing.py`, `currency_quote.py`, `seasons.py`; API `api/demand_pricing.py`; pages Demand pricing and Seasons. Spec `e2e/batch-u.spec.js`. Screens can be made locally: `scripts/cloud-bench.sh frontend`, then as the `frappe` user run e2e fixtures, `rental-demo --with-bookings`, `bench serve`, and `PW_CHROMIUM=/opt/pw-browsers/chromium npx playwright test` in `e2e/` (installs with yarn). Unticked left: run `grep -c '^- \[ \] \*\*F' docs/TASKS.md`.

## Batch T (2026-12-04, with screens)
F029, F030, F095, F161, F168, F175 (gap closed: discount limit on booking save, over-limit write-off with a covering approval), F200, F204. New DocTypes: Rental Tax Rule, Rental Package (+ Rental Package Extra); `rental_package` field on the booking. API `api/pricing_rules.py`; page Pricing rules; calendar zoom and grouping; Lite and plain-language switches; signature pad on the portal contract; `rental-seed` command. Spec `e2e/batch-t.spec.js`. Unticked left: run `grep -c '^- \[ \] \*\*F' docs/TASKS.md`.

## Batch S (2026-12-04, with screens)
F005, F080, F088, F146, F147, F175, F190, F209. New DocTypes: Rental Approval Request, Rental Time Request, Rental Booking Message, Rental Webhook, Rental Webhook Delivery. API in `api/webhooks.py`, `approvals.py`, `time_requests.py`, `booking_messages.py`, `branding.py`; pages Webhooks, Approvals, Time requests, a Messages tab on the booking and on the portal booking, Branding in Settings. Every rental event now also feeds `webhooks.dispatch`. Scripts `bundle_budget.py` (CI) and `flaky_tracker.py`. Spec `e2e/batch-s.spec.js`. Unticked left: run `grep -c '^- \[ \] \*\*F' docs/TASKS.md`.

## Batch R (2026-12-04, with screens)
Screens for earlier API-only features: contract tabs Service levels (F233), Sites (F236) and Escalation (F051); pages Provider payouts with self-billing statements and CSV (F234, F054) and Bulk contracts (F238). New: Blocks page (F013), Deferred revenue (F053), high-contrast and reduced-motion toggles (F196). API in `api/blocks.py` and `api/contract_ops.py`; spec `e2e/batch-r.spec.js`. Unticked left: run `grep -c '^- \[ \] \*\*F' docs/TASKS.md`.

## Batch Q (2026-12-04, with screens)
F232, F233, F234, F236, F237, F238, F051, F248. New DocTypes: Rental Amendment Request, Rental Clause Version, Rental Provider Payout. API in `api/contract_ops.py`; screens Clause library, Amendment approvals, Overdue risk. Unticked left: run `grep -c '^- \[ \] \*\*F' docs/TASKS.md`.

## Batch P (2026-12-04, with screens)
New DocTypes: Rental Inspection Template (+ checklist rows on Rental Housekeeping Task), Rental Customer Document, Rental Issue. New staff pages: Housekeeping (checklists, photo proof), System status (jobs, lock contention, translations), Document verification, Customer issues; portal: documents on My account, report a problem on a booking. `lock_unit` in `services/availability.py` now feeds `services/lock_monitor.py` (cache counters, best effort). Screenshots are in `/mnt/project-files/screens/` (names end in the feature id). Unticked features left: run `grep -c '^- \[ \] \*\*F' docs/TASKS.md`.

## Follow-up batch (2026-12-03, no-provider features)
F043 credit auto-apply (setting `auto_apply_credit`), F019 quote link `/rental/quote/<token>`, F059 portal payment plan, F067 deposit waiver fee, F082 add-on shop (portal), F103 undo toast (`lib/undo.js`). New e2e spec `e2e/followups.spec.js`. Waiver checkbox in the public booking flow done (`checkout.waiver_offer`). Still open here: instalment-to-invoice link.

## Working in several threads
- Take a feature that is still unticked. To avoid clashes, tell the others which ids you take (one line in the PR or the project chat). Do not edit the same feature twice.
- Branch from the PR branch head, push small commits to it, or push to your own `claude/...` branch and let the main thread merge. Always `git fetch && git merge` before pushing; never force-push.
- Conflicts to expect: `docs/TASKS.md` (tick lines), `frappe_rental/services/permissions.py` MATRIX, `rental/workspace/rental/rental.json`, `translations/ar.csv`, `api/booking.py` imports. Resolve by keeping both sides.

## Run tests locally first
Run `scripts/cloud-bench.sh setup 16` once (and `15`), then `scripts/cloud-bench.sh test <15|16> --module <module>` and `lint` before every push. Details in CLAUDE.md, section "Local test bench in the cloud sandbox".

## Loop for each feature
1. Implement in `services/`, thin API in `api/`, DocType JSON for schema. User-facing strings in `_()`.
2. Add a test. Add the new strings to `frappe_rental/translations/ar.csv`.
3. `scripts/cloud-bench.sh test 16 --module ...` (and 15), then `ruff check --fix . && ruff format .` (run both, check the output before committing), then `python scripts/extract_messages.py --check ar`.
4. Tick the id in `docs/TASKS.md` with a short note on what is deferred.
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

## Deferred follow-ups (UI or provider work noted in TASKS.md)
Statement PDF and portal screen (F039), late-fee escalation (F040), repeat controls in the booking form (F001), saved report definitions (F123), side-by-side renewal and e-sign (F231), usage-based maintenance (F219), OTA connector (F141), fee and set-field automation actions (F241), "who viewed" audit (F169), card hold check-in UI (F055), portal self check-in screen (F069), source filter UI (F010), book-again button (F004), bulk-price screen (F033), no-show fee (F018), SMS provider (F058), preferences and favourites screens (F106, F107), attachments widget (F104), portal documents screen (F085), billing calendar screen (F048), template buttons (F003).

## Good next picks (small, backend first)
F031, F036 (both need a guest count on the booking), F049, F050, F068, F071, F073, F076, F081, F084, F092, F093, F103, F125 to F140 (reports), F179, F186, F189, F199, F218, F239 (needs pricing hook). Timesheet batch F251 to F258 is done (batch X).

- Workspace JSON: bump its `modified` when adding a DocType link, or `migrate` does not re-sync it.
