---
title: "Six scenarios from start to invoice"
sidebar:
  order: 6
---

One engine serves all six. Each scenario only changes the **Rental Type** and the data. The same six run as automated tests on Frappe and ERPNext v15 and v16 (`frappe_rental/tests/test_scenarios.py`), so what you read here is what the app does.

Load the sample data first (see [Your first booking](/Frappe-Rental/manual/00-getting-started/)). It makes a type, rate card, item and units for each scenario.

## 1. A hall by the hour

- **Type**: Hall. Billed per hour, deposit, check-in and return inspection.
- **Rate card**: EGP 400 per hour.
- **Flow**: New booking, item *Main hall*, 18:00 to 22:00. Four hours at 400 is **1,600**. Billing timing *At confirmation* makes the invoice when you confirm. Two orders cannot overlap on the hall: Availability shows the free hours and the second booking is refused.

## 2. A car by the day with meter overage

- **Type**: Car. Billed per day, one Serial No per car, kilometre meter, contract and deposit.
- **Rate card**: 900 per day, with an overage tier of 3 per kilometre. The line says how many kilometres are included (300 in the example).
- **Flow**: three days is **2,700**. At handover enter the odometer (10,000); on return enter it again (10,400). That is 100 km over the 300 included: **300** is queued as a *Billable Event*. A manager approves it in the **Inbox** and it joins the next invoice. Nothing is charged for use inside the allowance.

## 3. A tool by the week

- **Type**: Tool Pool. Billed per week, deposit, several identical units.
- **Rate card**: 250 per week.
- **Flow**: two weeks for one drill is **500**. Stock leaves the item's Warehouse in a native Stock Entry and the unit is supplied to the customer's Location. On return it goes back.

## 4. Copiers monthly, one counter per machine

- **Types**: *Copier Black and White* and *Copier Colour*, billed monthly with a **Pages** meter.
- **Rate card**: a default price per machine kind (colour 1,200, black and white 600 per month) and an overage rate per page. The price is copied onto the order line, so you can change it for one customer.
- **Flow**: sign the order with *Requested* lines ("two colour machines"). Rent starts at handover, when you give each line a real machine. Each machine has **one** Rental Meter. A technician reads it on a visit or at the end of the month. Extra pages over the included amount (1,000 in the example) are charged at the line's rate, wait for approval, then join the monthly invoice. A price change takes effect at renewal.

## 5. A guard post billed from Timesheets

- **Type**: Guard Post. A service billed per hour; each guard is a *Person* unit linked to an Employee.
- **Flow**: confirm the post's contract. Each shift is a native **Task** linked to the order. The guard (or the supervisor) logs the hours in a native **Timesheet**. **Bill timesheets** on the order queues one *Timesheet* charge per sheet: 10 hours at 80 is **800**. Running it again adds nothing. Approved charges join the monthly invoice.

## 6. A cleaning site

- **Type**: Cleaning Site. A service billed monthly with recurring visits.
- **Flow**: confirming the order plans the cleaning rounds ahead, once per date, as Tasks (open them on **Visits**). The cleaner completes each round and logs time on a Timesheet. Issues found on a round become native Issues. The monthly fee comes from the billing schedule.
