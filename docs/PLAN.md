# Frappe Rental: data model and API reference

Trimmed in the audit cleanup (A003): goals, workflows, roadmap, risks and open questions were retired (git history has them). Behaviour is defined in `DECISIONS.md`, `INVOICING.md`, `CONTRACTS.md` and `COMPATIBILITY.md`, which override this file where they differ. The current DocType list is the `frappe_rental/rental/doctype/` folder.

## 2. The generic rentable model

Two kinds of thing are booked, so the model has one abstraction with two modes.

| Concept | Resource mode | Service mode |
|---|---|---|
| Examples | Apartment, hotel room, camera, storage unit | Photographer, cleaner, maintenance contract |
| What is reserved | A specific unit (or N of a pooled quantity) | A provider's time slot, or a recurring visit entitlement |
| Capacity | 1 per unit, or pooled quantity | 1 per provider per slot, with working hours |
| Stock/Asset link | Asset (serialised) or Stock Item (pooled) | None (Service Item) or Timesheet |
| Billing basis | Per hour/day/night/week/month | Per hour/session/package, or monthly retainer |

Key design: **Rental Item** (what customers see) -> **Rental Unit** (the reservable thing) -> **Rental Booking** (a reservation of a unit for a time range). Services use *Rental Units of type Provider* (a person or a team). A maintenance contract is a **Rental Contract** that generates scheduled visits (bookings) and recurring invoices.

### Rental Type (template, drives behaviour)
Per business line: `Apartment`, `Hotel Room`, `Device`, `Storage Unit`, `Photographer`, `Maintenance Contract`.
Flags: `mode` (Resource/Service/Contract), `time_unit` (Hour/Day/Night/Month), `min_duration`, `max_duration`, `buffer_before`, `buffer_after` (cleaning/turnaround), `requires_deposit`, `requires_contract`, `requires_checkin`, `requires_return_inspection`, `allow_quantity`, `cancellation_policy`, `custom fields` (child table) such as bedrooms, megapixels, sqm, speciality.

## 3. DocTypes

Module `Rental`. Submittable docs use Frappe Workflow where noted.

### 3.1 Master data
**Rental Type** (above).

**Rental Item** (customer-facing listing; links to ERPNext `Item`)
- `item_code` (Link Item, auto-created: non-stock, service flag), `item_name`, `rental_type`, `description`, `images` (child), `category` (Tree: Rental Category), `location` (Link Rental Location), `capacity_people`, `amenities` (child: Rental Amenity), `rate_card` (Link Rental Rate Card), `is_published`, `route` (portal URL), custom attributes (child table `Rental Attribute Value`).

**Rental Unit** (the reservable thing)
- `unit_name`, `rental_item`, `unit_type` (Asset/Stock Pool/Provider/Space), `asset` (Link Asset), `employee` or `supplier` (Link, for providers), `warehouse`, `quantity_available` (pooled), `status` (Available/Occupied/Maintenance/Blocked/Retired), `location`, `parent_unit` (Tree, e.g. Building -> Floor -> Apartment), `working_hours` (Link Rental Schedule for providers).

**Rental Location** (branch, building, city; Tree; address, geo, timezone).

**Rental Schedule** with child **Rental Schedule Slot** (weekday, from, to) and holiday list for providers and seasonal closures.

**Rental Rate Card** with child **Rental Rate** rows
- `time_unit`, `rate`, `min_units`, `valid_from`, `valid_to`, `weekday_mask`, `season`, `customer_group`, `priority`.
- **Rental Charge**: cleaning fee, delivery, insurance; fixed or percent, per booking or per unit-time, tax template.

**Rental Cancellation Policy** with child rows (hours_before_start, refund_percent, fee).

**Rental Deposit Rule** (percent or fixed; refundable; held in a liability account).

**Rental Settings** (single): default accounts (deposit liability, rental income), default price list, grace period for late return, late fee rate, hold expiry minutes (default 15), auto-invoice toggle, portal toggles, payment gateway, timezone.

### 3.2 Transactions
**Rental Quotation** (optional; becomes Booking; can link ERPNext Quotation).

**Rental Booking** (submittable; workflow below)
- Header: `customer`, `contact`, `booking_type`, `status`, `source` (Portal/Desk/API/Phone), `from_datetime`, `to_datetime`, `all_day`, `rental_type`, `location`, `company`, `cost_center`, `currency`, `price_list`.
- Child **Rental Booking Line**: `rental_item`, `rental_unit` (auto-assigned or chosen), `qty`, `from/to` (override), `time_unit`, `units` (computed), `rate`, `discount_pct`, `amount`, `applied_rule`.
- Child **Rental Booking Charge**: extras and fees.
- Totals: `net_total`, `taxes_and_charges` (template), `grand_total`, `deposit_required`, `deposit_paid`, `balance`.
- Links: `sales_order`, `sales_invoice` (dynamic table), `contract`, `project` (services), `payment_entries`.
- Cancellation: `cancelled_on`, `cancellation_reason`, `refund_amount`.
- Hold: `hold_expires_on` (status Hold).

**Rental Contract** (submittable) wraps ERPNext `Contract` for signatures
- `customer`, `contract_type` (Fixed term / Evergreen / Maintenance plan), `start_date`, `end_date`, `auto_renew`, `renewal_notice_days`, `billing_interval` (Monthly/Quarterly/Yearly), `billing_amount`, `subscription` (Link Subscription), `erpnext_contract` (Link Contract), `terms` (Link Contract Template), `signed_by`, `signed_on`, `status`.
- Child **Rental Contract Item**: covered items/units/sites, with SLA fields (response_hours, visits_per_period).
- Child **Rental Visit Schedule**: planned visit date, assigned technician, linked booking/task, status.

**Rental Handover** (check-out/delivery/check-in; one doc per event)
- `booking`, `type`, `datetime`, `performed_by`, child **Rental Handover Item** (condition, photos, accessories checklist, meter readings), `customer_signature` (Signature field), `notes`.

**Rental Damage Report**: `booking`, `unit`, `description`, `photos`, `estimated_cost`, `charge_to_customer`, `deduct_from_deposit`, `sales_invoice`, `maintenance_request` (Asset Maintenance / Asset Repair).

**Rental Deposit** (ledger of a held deposit): `booking`, `amount`, `payment_entry`, `status` (Held/Partially Refunded/Refunded/Forfeited), `deductions` (child), `journal_entry`.

**Rental Block** (maintenance, owner use, blackout; reduces availability): `unit`, `from`, `to`, `reason`.

**Rental Waitlist Entry** (v2): customer, item, desired dates, notify flag.

### 3.3 Support
**Rental Availability Cache** (hidden, indexed): `unit`, `slot_start`, `slot_end`, `source_doc`, `source_type` (Booking/Block/Hold). A materialised view maintained by hooks for fast overlap queries.
Notifications use Frappe's built-in Notification doctype (no new doctype).

## 5. ERPNext integration map

| ERPNext doc | How we use it |
|---|---|
| Item | One non-stock Item per Rental Item (rental income account, item group "Rentals"); service flag for services |
| Customer / Contact / Address | Booking customer; portal user links to Customer |
| Quotation | Optional link from Rental Quotation |
| Sales Order | Created on confirm; carries lines and deposit via Payment Schedule |
| Sales Invoice | Final billing, monthly rent, damage, late fee; credit notes for cancellations |
| Payment Entry / Payment Request | Deposits, prepayments, refunds, portal payments |
| Asset / Asset Movement / Asset Maintenance | Serialised devices, storage units and property as assets; handover moves; damage repairs |
| Subscription / Subscription Plan | Recurring rent and maintenance retainers |
| Contract / Contract Template | Legal text, e-signature, fulfilment tracking |
| Project / Task / Timesheet | Service delivery (photo shoot, maintenance visit); billable hours via Timesheet can feed an invoice |
| Stock (Warehouse, Bin, Stock Entry) | Pooled equipment or consumable counts (optional mode) |
| Employee / Supplier | Provider backing record, payroll or payout |
| Journal Entry | Deposit conversion and adjustments |
| Pricing Rule / Coupon Code | Reused for discounts where possible |
| Notification / Email Template / Print Format | Confirmations, reminders, invoices, handover sheets |

Extension approach: **custom fields via fixtures** on Sales Order, Sales Invoice, Asset, Item (`rental_booking`, `rental_item`, `is_rental`) and **doc_events hooks** for sync only. No core controller overrides.

## 6. Roles and permissions

| Role | Access |
|---|---|
| Rental Admin | Everything, settings, rate cards, policies |
| Rental Manager | Bookings, contracts, blocks, pricing overrides, approvals, reports |
| Rental Agent (Front Desk) | Create and modify bookings, handovers, returns; cannot edit rates or waive fees above a limit |
| Rental Provider | Sees only own schedule, visits and shoots (User Permission on Rental Unit/Employee); completes jobs, uploads deliverables |
| Rental Accountant | Invoices, deposits, refunds (read bookings) |
| Rental Customer | Portal only; own bookings via User Permission on Customer |

User Permission on Rental Location supports multi-branch. Field-level permlevel on `rate`, `discount_pct` and deposit waivers. Workflow transitions are role-restricted; approval is needed above a discount threshold.

## 8. REST API (whitelisted methods, token auth)

Base: `/api/method/frappe_rental.api.<module>.<fn>`; standard `/api/resource/Rental Booking` also works with permissions.
- `GET availability.search` (type, item, from, to, qty, location, filters)
- `GET availability.calendar` (unit/item, month) -> day/slot map
- `POST pricing.quote` (items, dates, coupon) -> breakdown
- `POST booking.create_hold`, `booking.confirm`, `booking.modify`, `booking.cancel` (`preview=1` for refund calculation)
- `POST booking.checkout`, `booking.checkin`
- `GET booking.get`, `booking.list_mine`
- `POST payment.create_request`; webhook `payment.gateway_callback`
- `GET contract.get`, `POST contract.sign`
- Outbound events via Frappe Webhook doctype: `booking.confirmed`, `booking.cancelled`, `handover.completed`.
- Idempotency key on create calls; rate limiting on public endpoints (`frappe.rate_limiter`).

