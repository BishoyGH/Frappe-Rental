---
title: "Contracts and recurring billing"
sidebar:
  order: 6
---

Use a **contract** when the rental is longer than a single booking: a copier on a three-year lease, a flat for a year, a maintenance plan with four visits. One contract can cover many bookings and many units, and carries the billing plan.

## The contract screen (Contracts > Contracts)

Open a contract to see its tabs:

| Tab | What you do there |
|---|---|
| Overview | Parties, term, status, signatures |
| Terms | The clauses, with a live preview |
| Allocations | Which units are reserved for the customer, and at what rent |
| Billing | The billing plan and the schedule of invoices |
| Milestones | Invoice by milestone (for example 50% up front, 50% on delivery) |
| Service levels | Response times and credits |
| Sites | Where the units are used |
| Escalation | Who is told when something is late |
| Bookings and visits | Call-off bookings and maintenance visits |
| Renewal | Appears when a renewal is due: next term and proposed prices |

## Life of a contract

`Draft > In Review > Awaiting Signature > Active > Ending > Ended`, or *Terminated* or *Renewed*.

1. **Write the terms.** Build clauses in **Contracts > Clause library** and put them in a terms template. Each contract stores a snapshot of the text when it is signed, so later template changes never alter a signed contract.
2. **Reserve the units** on the *Allocations* tab. A unit that is already booked or blocked for those dates is refused. Each row can have its own rent.
3. **Set the billing plan** on the *Billing* tab (below).
4. **Send for signature.** The customer signs in the portal (typed or drawn); you counter-sign. The contract becomes *Active*.
5. **Renew or end.** The *Renewal* tab shows the next term and, per unit, the current and proposed rent. Rent follows the indexation percent. **Contracts > Amendment approvals** holds changes that need a manager.

Other screens in the group: **Bulk contracts** (create many at once), **Contract profit** (income against costs), **Review queue** (renewals to check), **Unit expiry** (units whose rental ends soon), **Document verification** (customer documents waiting for a check).

## The billing plan

| Choice | Options |
|---|---|
| Frequency | One-off, weekly, monthly, quarterly, semi-annual, yearly, custom interval, milestones |
| Timing | In advance, in arrears, at check-in, at check-out, at confirmation |
| Proration | None, daily pro-rata, full first period |
| Grouping | One invoice per booking, per contract, or one consolidated invoice per customer per period |

**Example.** A device rented 1 January to 31 December at 1,200 a month, billed quarterly in advance, gives four invoices of 3,600 on 1 Jan, 1 Apr, 1 Jul and 1 Oct. The schedule is previewed on the *Billing* tab and each row can be edited until it is invoiced.

A daily job creates each invoice when it is due. Each row is invoiced once, even if the job runs twice. Posted invoices are never edited: a change creates an adjustment or a credit note.

Watch the schedule on **Billing and cash > Billing calendar**.

## Usage allowances (meters)

A contract can include an allowance (pages, hours, km) with a price for use above it. Readings come from handover, the portal or an API, and are kept on the unit's **meter** (**Catalog > Meters**, tabs *Usage*, *Meters*, *To review*). A reading that goes backwards or jumps too far is sent to *To review*. Use above the allowance is billed once per finished period.

## Check yourself

- The Billing tab shows every future invoice with its date and amount.
- After signing, the contract status is *Active* and the units show as reserved on the Calendar.
