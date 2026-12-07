# Niche pack: metering, security guarding, cleaning, niche reports (F269 to F296)

Approved by Bishoy 2026-12-06. Order does not matter. Each group can be one fresh thread, after batch AC.

## Decisions
- Meters are a first-class concept, separate from timesheets. Timesheets measure people's time (guards, cleaners, technicians); meters measure a unit's use (hours run, km, pages, kWh). Both feed the same Billable Event path.
- Each niche ships ready-made Script Reports and a dashboard tab. They switch on with the preset (installing a preset enables its reports and dashboard, uninstalling hides them). Reports are Query or Script Reports run through the public report API so the SPA can list them.
- Official job titles are data in the preset (per language), never hard-coded.

## Official titles (researched 2026-12-06)
Security guarding. Law 86 of 2015 (حراسة المنشآت ونقل الأموال), Art. 1 to 4: the company is "شركة حراسة المنشآت ونقل الأموال" (joint-stock, licensed by the Interior Minister); the person is "القائم بأعمال الحراسة"; the head is "مدير الشركة". Licensed activity: "حراسة المنشآت" and "نقل الأموال". Rules for personnel: age 21 or more, literate, military service met or exempt, medically fit, a training course for the assigned work type. Licence can be suspended up to 3 months (Art. 14) or cancelled (Art. 15). The law defines no supervisor title; "مشرف أمن" and "قائد وردية" are market terms: label them as such. UI default wording: "القائم بأعمال الحراسة" (short: "فرد الحراسة"). Still to confirm from the executive regulations before F276: required licence and course certificate names. Source: https://lawyeregypt.net (text of Law 86/2015).
Cleaning. No licensing law found. Market titles: "عامل نظافة", "مشرف نظافة", "مدير موقع", "فني نظافة"; services: "نظافة دورية", "نظافة عميقة", "نظافة ما بعد التشطيب". Mark as market terms.
Machine rental. No official titles; use the existing Rental Type terms.
Open: confirm the above with Bishoy or a legal source before release.

## A. Full metering (F269 to F274)
- [x] **F269** Meter per unit. (M) Rental Meter (unit, kind, unit of measure, start value, rollover limit); handover and API readings link to it; reading history. Done: `Rental Meter` (unit, kind, unit of measure, start value, rollover limit, largest believable jump, status), `Rental Meter Reading` links to it (`meter`, found from the unit when blank) so handover and API readings join it; reading history API and screen. One active meter per unit and kind.
- [x] **F270** Contract allowance pooled across the period. (L) Monthly, quarterly or yearly allowance per contract (per unit or pooled over all units), carry-over and expiry rule; replaces the per-booking-only count where the contract says so. Done: contract fields `allowance_period` (Per booking, Monthly, Quarterly, Yearly), `allowance_scope` (pooled or per unit), `carry_over` with `carry_expiry_periods` (oldest carried allowance is used first), `alert_percent`; `services/meter_periods.report`; a booking under a period contract no longer settles on its own. Readings of the contract's own bookings only count, so keep contract units with one customer at a time.
- [x] **F271** Overage billing from meters. (M) Billable Event per period for use above the allowance; tiered rates; minimum charge; invoice line shows start, end, allowance, extra. Done: `meter_periods.bill_period` queues one Overage Billable Event on the contract per finished period (daily job also trues up the last two periods: a pending charge is updated, a higher total adds the difference); tiers in `overage_tiers`, `minimum_charge`; description shows period, start and end reading, allowance and extra and reaches the invoice line.
- [x] **F272** Periodic readings and reminders. (M) Reading schedule per contract, portal and mobile entry, missed-reading alert, estimated reading flag with true-up. Done: contract `reading_frequency` (Weekly, Monthly, Quarterly); daily `meter_periods.remind` fires `meter_reading_missed` (staff alert rules), `meter_near_limit` at the warning percent; customers send readings from the contract page (`metering.my_add_reading`), staff from the Meters page; estimated readings (`metering.estimate`) are replaced by the true reading. Meters meet timesheets on the Time entry page: a technician enters hours and meter readings in one step (`timesheets.log_time` `readings`, `booking_meters`); each reading keeps its `rental_timesheet` and `source_visit`; hours bill from the Timesheet and extra use from the readings, never both. Deferred: a separate mobile reading page (the Meters page is responsive).
- [x] **F273** Meter swap, reset and rollover. (S) Replace or reset a meter without losing history; rollover on a full dial; reading sanity checks (lower than last, jump too large) go to approval. Done: `metering.swap` (old meter Replaced, history kept, use continues on the new one), `reset` (restart reading adds no use), dial rollover (counted round the dial), readings that go back or jump past the meter's limit are saved Pending and a manager accepts or rejects them (`To review` tab); Pending and Rejected never count.
- [x] **F274** Meters screen and usage report. (M) Staff page and portal view with usage against allowance, near-limit alert, Meter usage script report. Done: Meters page (Usage, Meters, To review tabs, plain hint), portal section on the contract page, script report `Rental Meter Usage` (contract, unit, dates). Screens: `meters-usage-f274`, `meters-history-f269`, `meters-review-f273`, `my-contract-meters-f274`.

## B. Security and guarding (F275 to F284)
- [x] **F275** Security preset and terms. (M) Preset with the official titles above, service types (fixed post, patrol, escort, event security), per-language names. Done: four presets in Services (Fixed Post Guarding, Mobile Patrol Service, Escort Security, Event Security Cover) with Arabic names (حراسة منشآت، دوريات، مرافقة وتأمين، تأمين حفلات) and clauses citing Law 86/2015 (trained, licensed, medically fit; replacement guard; incident notice). Deferred: official certificate names (still to confirm from the executive regulations).
- [x] **F276** Guard register and licences. (M) Each guard with licence, training certificate, medical, expiry alerts; cannot be rostered when expired. Done: `Rental Guard` (role, licence, training certificate and medical dates), `guarding.problems` blocks rostering when any is missing, expired or the guard is not Active, daily `guard_licence_expiring` alert (30 days), Guards tab with the problems shown.
- [x] **F277** Posts (client sites). (M) Post per site with required headcount per shift, equipment, instructions; links to contract sites (F236). Done: `Rental Post` (customer, contract, shift length 8 or 12, guards per day and night shift, equipment, instructions), Posts tab. Deferred: link to a named contract site (F236) beyond a free label.
- [x] **F278** Shift roster. (L) 8 and 12 hour patterns, rotations, weekly rest, cover for absence, replacement guard, conflict and overtime check. Done: `Rental Shift`, 8 and 12 hour patterns (Day, Evening, Night), `guarding.generate` (rotate or fixed team, safe to repeat, empty slots stay visible), `replace` (original marked Absent, cover shift linked), rules: licence valid, no overlap, 8 hours rest between shifts, one rest day in seven; weekly hours above 48 shown as overtime, not blocked. Roster tab and Today board.
- [x] **F279** Attendance and handover of post. (M) Check-in and out, late and absent flags, post log, incident entry; reuses the time entry and offline queue. Done: check in and out (phone time kept when queued offline, repeat-safe), late minutes, hourly `mark_absent` with `guard_absent` alert, post log on check-out. Deferred: guard hours into a Timesheet (billing comes with F280).
- [ ] **F280** Billing per guard, per shift or per hour. (L) Rates by post and shift, night and holiday premium, overtime, billed through the timesheet path.
- [ ] **F281** Minimum coverage and shortfall credit. (M) Contract promises headcount; unfilled shifts create a credit or penalty line.
- [x] **F282** Incident reports. (M) Photo, severity, client notification, portal view for the client. Done: `Rental Incident` (photo, severity, post, guard), `incident_reported` alert, share with the client (`client_notified`), customer sees shared incidents on their contract page. Deferred: email to the client on share.
- [x] **F283** Security equipment issue. (S) Radios, uniforms, torches issued to guards and returned, through handovers. Done: `Rental Guard Equipment` (issue, return with condition, serial number checked, a guard with equipment cannot be set to Left). Deferred: issue through the handover screen (a separate list under each guard instead).
- [ ] **F284** Security reports and dashboard. (M) See section E.

## C. Cleaning companies (F285 to F290)
- [ ] **F285** Cleaning preset and terms. (S) Titles above, service types, per-language names.
- [ ] **F286** Cleaning crews and sites. (M) Crew with members and supervisor, site list per contract, area in square metres.
- [ ] **F287** Recurring visit schedule. (M) Daily, weekly, monthly patterns per site; missed-visit alert; makes housekeeping tasks (F226 checklists) per visit.
- [ ] **F288** Supplies and machines used. (M) Consumables and machine hours per visit through parts (F258) and meters (A).
- [ ] **F289** Client quality score. (S) Client or staff rates each visit, score trend, complaint link to Customer issues (F086).
- [ ] **F290** Billing per site, per square metre or per hour. (M) Rate types, extra visits and deep-clean one-offs.

## D. Niche report packs (F291 to F294)
- [ ] **F291** Report pack engine (after F263, which adds preset uninstall and update). (L) Preset declares its reports and dashboard tab; install enables, uninstall hides; permission per report; saved filters per user.
- [ ] **F292** Packs for guarding, cleaning and machines. (M) Built as part of B, C, A.
- [ ] **F293** Packs for the biggest existing niches. (L) Vehicles, equipment, halls and events, housing and stays, tools; about 5 reports and 4 KPI cards each.
- [ ] **F294** Pack for each remaining preset group. (L) Generic pack by archetype so every installed preset has at least utilisation, revenue, overdue and customer reports.

## E. Reports per niche
- Guarding: coverage vs required, absences and replacements, overtime, licence expiry, billing vs payroll hours, incidents. Dashboard: today's posts filled, expiring licences, open incidents.
- Cleaning: visits done vs planned, quality score by site, supplies cost, margin per site. Dashboard: today's visits, missed visits, low scores.
- Machines: usage vs allowance, overage to bill, readings due, hours run per machine, utilisation. Dashboard: near-limit contracts, readings due, overage this month.
- Every pack also has: revenue, receivables, overdue, top customers.

## F. Closing (F295, F296)
- [ ] **F295** Arabic strings and icons for the packs (S) through F261 and F264.
- [ ] **F296** Screens and e2e spec per group (S).
