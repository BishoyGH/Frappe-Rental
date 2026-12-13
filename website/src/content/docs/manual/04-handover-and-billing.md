---
title: "Hand over, take back and invoice"
sidebar:
  order: 4
---

## Hand out and take back (Rentals > Handovers)

The **Handovers** page is the front-desk screen. Two lists show the day's work: **To hand out** and **To take back**.

![Handovers: scan box, To hand out, To take back.](/Frappe-Rental/figures/handovers.en.png)

1. Type or scan a booking number, a unit barcode or a serial number in **Scan a booking, barcode or serial**, then press **Find**. A tapped NFC tag works too.
2. Follow the steps on the booking: checking the unit and photos at hand-out, and an inspection at return when the item type needs one. Readings for meters (hours, pages, km) are taken here.
3. Finish the step. The booking moves to *Checked out*, and later *Returned*.

The page works offline. Changes are saved on the device and sent when the connection returns.

If the return finds damage, record it on the **Deposit & damage** tab. The unit can be *blocked* so nobody books it until it is repaired.

## Deposits

When the item type needs a deposit, the right-hand panel of the booking shows **Required** and **Held**. Take the deposit before hand-out; after a clean return, release it. Damage is deducted on the **Deposit & damage** tab.

## Invoice a booking

On a confirmed booking press **Create invoice**. The app creates the ERPNext Sales Invoice from the booking and links it: look under **Linked** on the Overview tab.

Long rentals and contracts bill on a schedule instead: see [Contracts and recurring billing](/Frappe-Rental/manual/06-contracts-billing/).

## Cash and small balances

| Screen (Billing and cash) | Use it to |
|---|---|
| Cash drawer | Open the drawer with an opening float, take or move cash, see the expected cash, and close with a count |
| Write off | Set the largest balance to write off, find matching invoices, tick them and write them off together |
| Overdue risk | A 0 to 100 score per customer from open overdue invoices, age of the oldest, and past late payments |
| Gift cards | Sell and redeem gift cards |
| Approvals | Refunds and write-offs above the limit need a manager: ask here, the manager approves or rejects |
| Accounting export | Export invoices and payments for your accountant |

## Check yourself

- After return, the booking status is *Returned* and the unit is free again on the Calendar.
- After *Create invoice*, **Linked** shows a Sales Invoice.
