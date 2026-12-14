---
title: "Native-first decisions (R0 spike)"
sidebar:
  order: 14
---

Before the native-first rewrite, each candidate swap was prototyped on real Frappe and ERPNext **v15 (15.130)** and **v16 (16.65)** benches. Every prototype saved and passed on both versions unless noted. Verdicts: **fits** (use native as is), **fits with extension** (native plus custom fields, hooks or a small helper), **keep ours** (native cannot express it).

| Rental need | Native candidate | Verdict | Reason |
|---|---|---|---|
| Rentable kind and rate list | Item, Item Price per UOM (Hour, Day, Week, Month) | Fits with extension | Item Price per UOM gives period rates. No minimum duration or deposit, so those stay on our Rental Type and Rate Card. |
| Unit (one physical machine, guard post, room) | Item with Serial No | Fits with extension | Serial No saved with Item on v15 and v16. On v16 it first needs Stock Settings, Enable Serial and Batch No for Item, switched on, so setup must do that (compat helper, feature-detected). Availability and status fields stay ours as custom fields. |
| Unit as fixed asset | Asset | Keep ours (use Serial No) | Asset requires category, purchase date and depreciation data a renter does not have. Link an Asset only for owners who already track one. |
| Service visit | Task | Fits | Task saved with start, end, status, priority, expected and actual time, Issue and Project links. Assignee is the native ToDo. Extra fields (meter reading, customer signature) as custom fields. |
| Instalment plan on a contract | Payment Schedule on Sales Order | Fits with extension | Four monthly rows saved on the Sales Order. Native makes one invoice per order, not one per row, so a small scheduled service creates each invoice from its row (idempotent). |
| Rate cards and customer prices | Pricing Rule | Fits with extension | Rate by customer group, date window and quantity tier saved. It has no hour, day, week period logic. Rate Card keeps the period maths and writes a plain rate onto the contract line, which Pricing Rule can override per customer. |
| Recurring billing | Subscription | Keep ours | Subscription saved and activates, but its plan has one fixed quantity and rate per period, with no usage overage and no proration from the real handover date. We keep the billing service, creating native Sales Invoices. |
| Where stock is held vs where it is deployed | Warehouse and Location | Fits with extension | See below. |
| Meter (one counter per machine) | none | Keep ours | The only native meter-like doctype is Asset Maintenance Log. Nothing holds black-and-white and colour channels per machine. One small Meter Reading DocType. |
| Lines supplied after signing | Sales Order, Update Items | Fits | Adding a line by saving a submitted order is blocked. The native Update Items action (`update_child_qty_rate`) adds a line to a submitted order on both versions. Requested, Sourcing and Assigned stay as a custom status on the line. |
| Extra fields on contract lines | Custom Field on Sales Order Item | Fits | Unit link, meter channel and rent start date as custom fields shipped as fixtures. |
| Staff API (order, handover, booking) | Whitelisted DocType methods | Fits | Order detail, hold, confirm, sign, complete, cancel, cancellation preview, assign unit and handover form are methods on Rental Order, called with `run_doc_method`. Booking is `rental_order.book`, handover is `rental_handover.create_and_complete`. Permission checks come with the document. The flat `api` module keeps only what is not bound to one document: availability, calendar, today, booking options, link search, the inbox, and three Number Card methods. Orders, visits, items, units and reports are native list views and workspace cards (Phase 2); the Inbox stays custom because it joins three lists. |

## Where stock is held and where it is deployed

Bishoy's rule: the goods leave from a warehouse, but are supplied to a location. Both are native and are tied together like this.

- **Warehouse** says where a unit is held in stock and moves out of (Stock Entry or Delivery Note). A Serial No already carries a warehouse field.
- **Location** says where the unit is deployed (customer site, branch, post). Serial No also has a location field on v15 and v16, and the tree structure of Location lets a site sit under a branch.
- A line on the rental contract carries both: a Warehouse (source) and a Location (deployment). The unit's current Location is updated at handover and cleared at return.

No custom Rental Location DocType is needed.

## Rental Order and billing (R4)

- **No Sales Order.** The Rental Order is the contract. A Sales Order would repeat every line and the schedule, and Update Items is not needed because requests live on our line.
- **Payment Schedule** is used on the Sales Invoice through a Payment Terms Template. The rows that split a contract over time are our own billing schedule on the order, because native makes one invoice per order.
- **Recurring billing is our own service** creating native Sales Invoices. Subscription has one fixed rate and quantity per period, no overage and no proration from handover.
- The old booking, contract, payment plan, amendment, cash session and credit helper DocTypes are removed. Their jobs are covered by the order, the billing schedule, native Payment Entry and Journal Entry.

## Handover, visits and service (R5)

- **Rental Handover** (with its units and checklist) is our own DocType. A Delivery Note moves stock but cannot start rent, meters and billing on an order line, take the customer's signature or check a checklist copied from the Rental Type. It calls the order services (`lines.assign`, `lines.start`) so rent starts at handover. Stock still moves natively: a Material Transfer from the unit's Warehouse to the Rented Out warehouse, and the unit is deployed to a Location.
- **Rental Meter and Rental Meter Reading** stay our own: one counter per machine, readings at handover, at a technician's visit and at the end of a term. Extra use becomes an unapproved Billable Event until a manager approves it. No native DocType holds a counter.
- **Visits, cleaning rounds and guard shifts are native Tasks** with three custom fields (order, unit, kind). Hours are native Timesheets linked to the Task and the order. Recurring types plan their visits ahead, once per date.
- **Damage and incidents are native Issues** with the order and unit attached. A damage charge waits for approval like extra use.
- **Maintenance** is a Rental Block plus a repair Task. When the unit is an Asset, finishing the repair files a native Asset Repair. Asset Maintenance schedules are not used: a renter's units rarely have the asset data it needs, and the Task already carries the date and the person.
- **Waitlist, booking templates and packages** are small own DocTypes. Nothing native holds "tell this customer when the item frees up", "start an order like that one" or "these lines at one price".

## Staff app, release and sample data (R6 to R8)

- **The staff app is a thin Vue shell over a small API** (`frappe_rental.api`). Each method checks permission and calls a service. Setup stays in the Desk, where the native forms already do the job, so there is no custom setup UI.
- **Reports are native Script Reports** listed in the Rental workspace. Nothing is built in a custom report page.
- **Guard hours are native Timesheets.** *Bill Timesheets* on the order turns each sheet into a Timesheet charge at the hourly rate (one charge per sheet). Payroll is not touched.
- **Sample data is code, not fixtures.** `seed_demo` creates the six starters with rate cards, items, units (Serial Nos, Employees) and a customer through the normal documents, so it follows every validation and is safe to run twice.

## Online access

The online access pack (portal, public site, magic links, e-sign, API) is removed completely. There is no pack, no stub and nothing planned for it.

## What this means for the next steps

- No new DocType is needed for Item, unit, visit, rate list or contract lines.
- Our own DocTypes stay only for Rental Type, Rate Card, Meter Reading, the availability engine and the billing run.
- A compat helper is needed for the v16 Serial and Batch No setting.

## Rental Item merged into Item (Phase 3)

The own **Rental Item** DocType is gone. An ERPNext **Item** with a **Rental Type** is a rental item. Parity check before the deletion, field by field:

| Rental Item had | Now on Item |
|---|---|
| name, description, image | native `item_name`, `description`, `image` (no more two-way sync) |
| Rental Type, Rate Card, Capacity | custom fields `rental_type`, `rate_card`, `capacity_people` |
| Location | custom field `rental_location` |
| Images and media (image, 360, video with checked embed address) | table `rental_images`; the first image becomes the Item image |
| Amenities, Attributes, Translations | tables `rental_amenities`, `rental_attributes`, `rental_translations` (renamed because Item already has `attributes`) |
| Item code link, income account | the Item itself; income account set from the Rental Type or Rental Settings on save |
| Type custom fields (Applies To "Rental Item") | Applies To "Item" |
| Permissions per rental role | Custom DocPerm rows on Item (`native_perms.GRANTS`) |

An Item made from only a name and a Rental Type gets the name as code, is a non-stock service Item, and gets the default group and UOM. An Item made on the form keeps what the user typed, so a physical machine can be a stock Item and the handover Stock Entry moves it. Fields on orders, units and waitlist entries keep the name `rental_item` and now link to Item. Nothing was dropped. No installed sites exist, so no data patch.

## Phase 3 verdicts for the remaining candidates (N02 to N13)

Each one was checked against the HARD RULE (no function dropped). Where the native document cannot do everything the own one does, the own one stays and the reason is written here. Nothing in this table was deleted except the two unused helpers at the end.

| Candidate | Verdict | Reason |
|---|---|---|
| N02 Rate Card, Rate, Season, Stay Rule | Keep | Item Price and Pricing Rule have no per-time-unit tiers, season windows, stay rules or per-kind prices (colour and black-and-white copies). The tier engine in `pricing.py` and `rate_card.py` stays. |
| N03 Deposit, Deposit Entry, Deposit Rule | Keep | The deposit ledger holds hold, partial refund, forfeit and approval-covered refund against one order. A Payment Entry cannot show the balance still held, so the ledger stays, linked to the Payment Entry. |
| N04 Billing Plan, Charge, Billable Event | Keep | Payment Schedule on a Sales Order has no meter-driven or renewal-driven lines, proration or consolidated billing runs. Billable Event stays for usage. |
| N05 Alert Rule, Automation Rule | Keep | A native Notification creates its log against the Rental Event Log, not the order, so the alert feed, the link to the order and the unread escalation would stop working. Alerts already use the native Notification Log. |
| N06 Approval Request | Keep | A Workflow approves a state change of one document. Our request covers an amount for a reference, may be used once, and is checked when a refund, discount or write-off happens. A Workflow cannot express "covers this amount, then used". |
| N07 Package, Package Extra | Keep | A Product Bundle holds Items with no fixed price and cannot hold Rental Charges as extras. Our package scales the order lines to one price and lists the included charges. |
| N08 Tax Rule | Keep | The native Tax Rule has no Rental Location criterion and is applied to Sales documents, not to a Rental Order. The rule picks the template on the order, which then flows into the invoice as normal. |
| N09 Clause, Terms Template | Keep | Terms and Conditions has no clause library with versions; the order keeps a snapshot of the clause versions signed. |
| N10 Waitlist Entry, Booking Template | Keep | No native equivalent. |
| N11 Dashboard Layout, Availability Cache, Event Log | Keep | Layout is per user, per role or global. The cache is the indexed table the availability search joins. The Event Log feeds webhooks and alerts. |
| N12 Cancellation Policy, Block, Meter, Handover | Keep | No native equivalent. |
| N13 Custom fields, hooks, Property Setters | Keep, tidy | All fields come from `custom_fields.py` and are created idempotently; there are no Property Setters in the app. |
| F01 to F04 screen preferences | Keep | Theme, contrast, motion, low data and calendar are browser-only choices that start from the system setting. A server copy would add an API call per page with no gain. `brand.js` and `translate.js` are still used by the shell. |

Two helpers served the removed portal and nothing calls them any more, so they are deleted with their test: `guest_profiles` (saved companions) and `customer_settings` (a wrapper over two Customer fields that the Customer form edits directly). `bulk_price` stays because the price audit test uses it.
