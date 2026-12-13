---
title: "Edge cases and things people miss"
sidebar:
  order: 13
---

The tutorials cover the normal day. This page covers what goes wrong, or surprises people, when a rental is not normal. Each entry says **what happens** and **what to do**.

## Dates, time and holds

**A hold runs out while the customer is thinking.** A hold keeps the unit only until **Hold expires** (default 15 minutes, set in *Rental Settings* as hold expiry minutes). Then the unit is free again and, if someone is waiting, they are told. Confirm before it expires, or hold again.

**A customer never collects the booking.** If *no show after hours* is set in Rental Settings (0 means off), a confirmed booking not collected that many hours after its start becomes **No Show** and frees its units. The no-show fee is not charged automatically: cancel the booking under the policy if a fee applies.

**Arrival or departure on a forbidden weekday.** An item type can limit arrivals and departures to certain weekdays (for example flats that change over on Saturdays only) and set minimum and maximum stays. The booking is refused with a message naming the rule. The weekday is the one at the unit's location, not where you sit.

**The customer is in another time zone.** Dates are stored in UTC and shown in the **Location** time zone. A booking for 10:00 means 10:00 where the unit is. Set the right time zone on each Location before the first booking.

**Hours and minutes matter.** A rental from 10:00 to 10:00 two days later is 2 days, not 3. Late return beyond the grace period (Rental Settings) adds a late fee as a percentage of the daily rate.

## Availability and capacity

**The unit looks free in Availability but the booking is refused.** Buffers before and after each booking (cleaning, transport), *Blocks* and contract allocations all take time that the bare booking dates do not show. Open the Calendar: blocks are red, contract allocations show against the customer. Ask for different dates, or remove the Block.

**Two people book the last unit at the same moment.** One wins. The other sees a clear message and is offered substitutes: other units of the same item that are free for the same dates, and the waitlist.

**More booked than you own (overbooking).** For pooled stock such as 10 chairs, an item type can allow an overbook percentage (10 units at 20% accept 12). **Rentals > Overbooked** lists the days where the load goes above the real quantity and suggests other units for each booking. Nothing moves by itself: staff choose.

**A unit breaks while future bookings depend on it.** Flag the unit out of service: an open-ended maintenance Block starts from the moment you choose, the unit's status becomes *Maintenance*, and every held or confirmed booking that needs it gets a comment so staff can reassign. Running it twice only reports. Clearing the flag ends the block.

**A pooled item (200 chairs) as one unit.** Use *Quantity (pooled)* on the Unit and book a quantity. Barcodes and serial numbers do not apply to a pool.

## Changing a booking

**The customer wants another unit halfway through.** Use the booking's split action to end the reservation on the old unit and continue on the new one. The booking, its order and its invoices stay. The new unit must be free for the rest of the stay, otherwise nothing changes.

**The customer upgrades or downgrades the item.** Swapping to another item of the same type prices the remaining period on both. An upgrade adds an *Upgrade* charge to the next invoice; a downgrade adds the difference to the customer's credit.

**Extend, shorten or reprice after invoicing.** Posted invoices are never edited. Extending adds rows; shortening or an early return rebuilds the rows not yet billed and issues a **Credit Note** for anything over-billed. Look at the *Changes* tab to see what happened.

**Two bookings should be one, or one should be two.** *Split or merge* on a held booking does this without losing history.

**Cancelling.** The refund is decided by the cancellation policy and the notice given. The tier with the largest threshold that the notice still meets applies, and exactly at the threshold the tier applies. The preview you see before accepting is exactly what will be settled. If you cancel on the provider's side the customer gets everything back, no fee. With no policy the refund is full.

## Returns, damage and deposits

**The unit comes back damaged.** Record it on **Deposit & damage**. Damage is deducted from the deposit; the unit can be blocked until repaired. A deposit can be collected, applied to an invoice, refunded, or kept as forfeited income.

**Part of the deposit is kept.** Refund the rest. Each movement is a journal entry, so your accountant can see it.

**VAT on a deposit you keep.** It is not posted automatically; post it by hand if your rules require it.

**The return is late.** After the grace period the late fee is queued and joins the next invoice; the booking shows as overdue on the Dashboard and the Today board.

**No connection at the counter.** Handovers work offline; changes are sent when the connection returns. Check the booking afterwards if two people worked on it.

## Money

**The customer pays in another currency.** Use *Quote in another currency* on the booking. The rate is locked with the quote, so what you promised is what is converted.

**An invoice must not be edited.** It never is. Use a credit note and a new invoice, or a billable event on the next invoice.

**Tiny unpaid balances.** Use **Billing and cash > Write off**. Over the limit, the write-off needs a manager in **Approvals**.

**The same job runs twice.** Billing rows are invoiced once, even when the daily job runs again. Calls that create records accept an idempotency key, so a retry from another system does not create a second booking.

**Consolidated invoices.** A customer set to consolidate gets one invoice per month, company, currency and tax template, with each line naming its booking. A customer-wide batch holds its rows until the batch day.

## Contracts

**A unit is already booked for part of the contract.** The allocation is refused; it cannot overlap a booking or a block. Free the unit first, or shorten the allocation.

**A signed contract needs a change.** Create an amendment; the previous terms are kept. Changes beyond the approval limit wait in **Amendment approvals**.

**Template changed after signing.** Signed contracts keep the snapshot taken at signature, so nothing changes under the customer.

**Renewal with a price increase.** The Renewal tab shows current and proposed rent per unit. Rent follows the indexation percent; allowances and over-use rates stay unless you edit them.

**A contract unit is swapped.** The old row closes and a new one opens; billing adjusts from the swap date.

## Specialist businesses

### Printers and copiers

- **Colour and mono on one contract** have separate rent, allowance and over-use rate per machine. An empty value uses the contract's.
- **Over-use is billed after the period ends**, on the invoice, never on the Sales Order.
- **A pooled allowance** gives one charge for the whole contract; the *Per machine* layout then has nothing to split it by. Use per-machine terms for that.
- **A placeholder is misspelled** in the invoice line text: it is printed as typed so the mistake is visible, and the Machines page warns while you type.
- **A part is not mapped** to a stock Item: it cannot be issued on a visit. Map it, or press *Make Item*.

### Meters

- **A reading goes backwards or jumps too far** and is sent to *To review* instead of being billed.
- **The meter rolls over or is replaced.** Use swap or reset on the meter; the history is kept and usage continues correctly.
- **A reading is missing** at period end: the app estimates, and alerts you about missed and near-limit readings.

### Security guarding

- **A licence expires** and the guard cannot be rostered; alerts arrive before the date.
- **A post is not fully staffed.** The shortfall takes a percentage off the monthly bill as a credit line.
- **A guard cannot check in** because there is no signal: check-in works offline and is sent later.
- **Night, holiday and overtime** have their own premiums on the bill.

### Cleaning

- **A visit is missed** and an alert is raised; plan a replacement visit from **Today**.
- **A client scores 2 or less**: this counts as a complaint.
- **Extra visits and deep cleans** have their own rate and are billed with the month.

## People and access

**A user can open a screen but not a record.** Screens follow ERPNext permissions. Check the user's Rental role in the Desk, then the document's permissions.

**A provider should not see other people's bookings.** Give the *Rental Provider* role only; they see their own schedule and jobs.

**An action needs a manager.** Refunds and write-offs above the limit go to **Approvals**; the manager approves or rejects.

**An item you retired still appears in old bookings.** That is correct: old bookings keep their items. Disable the item or move old bookings to **Archive** rather than deleting.
