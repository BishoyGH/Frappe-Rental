---
title: "Edge cases and things people miss"
sidebar:
  order: 13
---

The tutorials cover the normal day. This page covers what goes wrong, or surprises people, when a rental is not normal. Each entry says **what happens** and **what to do**.

## Dates, time and holds

**A hold runs out while the customer is thinking.** A hold keeps the unit only until **Hold expires** (default 15 minutes, set in *Rental Settings* as hold expiry minutes). Then the unit is free again and, if someone is waiting, they are told. Confirm before it expires, or hold again.

**A customer never collects the order.** If *no show after hours* is set in Rental Settings (0 means off), a confirmed order not collected that many hours after its start becomes **No Show** and frees its units. The no-show fee is not charged automatically: cancel the order under the policy if a fee applies.

**Arrival or departure on a forbidden weekday.** An item type can limit arrivals and departures to certain weekdays (for example flats that change over on Saturdays only) and set minimum and maximum stays. The order is refused with a message naming the rule. The weekday is the one at the unit's location, not where you sit.

**The customer is in another time zone.** Dates are stored in UTC and shown in the **Location** time zone. A order for 10:00 means 10:00 where the unit is. Set the right time zone on each Location before the first order.

**Hours and minutes matter.** A rental from 10:00 to 10:00 two days later is 2 days, not 3. Late return beyond the grace period (Rental Settings) adds a late fee as a percentage of the daily rate.

## Availability and capacity

**Two people book the last unit at the same moment.** One wins. The other sees a clear message and is offered substitutes: other units of the same item that are free for the same dates, and the waitlist.

**A unit breaks while future orders depend on it.** Flag the unit out of service: an open-ended maintenance Block starts from the moment you choose, the unit's status becomes *Maintenance*, and every held or confirmed order that needs it gets a comment so staff can reassign. Running it twice only reports. Clearing the flag ends the block.

**A pooled item (200 chairs) as one unit.** Use *Quantity (pooled)* on the Unit and book a quantity. Barcodes and serial numbers do not apply to a pool.

## Changing a order


**The customer upgrades or downgrades the item.** Swapping to another item of the same type prices the remaining period on both. An upgrade adds an *Upgrade* charge to the next invoice; a downgrade adds the difference to the customer's credit.

**Extend, shorten or reprice after invoicing.** Posted invoices are never edited. Extending adds rows; shortening or an early return rebuilds the rows not yet billed and issues a **Credit Note** for anything over-billed. Look at the *Changes* tab to see what happened.

## Returns, damage and deposits

**Part of the deposit is kept.** Refund the rest. Each movement is a journal entry, so your accountant can see it.

**VAT on a deposit you keep.** It is not posted automatically; post it by hand if your rules require it.

**The return is late.** After the grace period the late fee is queued and joins the next invoice; the order shows as overdue on the Dashboard and the Today board.

## Money

**An invoice must not be edited.** It never is. Use a credit note and a new invoice, or a billable event on the next invoice.

**The same job runs twice.** Billing rows are invoiced once, even when the daily job runs again. Calls that create records accept an idempotency key, so a retry from another system does not create a second order.


## Orders

**A signed order needs a price change.** Prices of a signed order never follow the rate card. Renew the order with a percent or per-line change; the new prices start at the renewal.

**A requested machine does not exist yet.** The line stays a request. Cancelling before it is assigned is free; rent starts at handover.

**An item you retired still appears in old orders.** That is correct: old orders keep their items. Disable the item or move old orders to **Archive** rather than deleting.
