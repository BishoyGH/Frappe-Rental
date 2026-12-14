---
title: "Handover, meters and visits"
sidebar:
  order: 4
---

## Handover

A **Rental Handover** moves units to the customer (*Check-out*) or back (*Return*). Scan or pick the units, tick the checklist from the Rental Type, add photos and the customer's signature, enter the meter reading and press **Complete**. Completing it is the moment rent starts: the order becomes *Active*, the billing schedule starts for lines supplied after signing, the unit is deployed to its Location and stock moves natively from its Warehouse to the Rented Out warehouse. Doing it twice changes nothing.

On return, a unit marked *Damaged* or *Missing* becomes an **Issue** and a repair Task, and the damage charge waits for approval like extra use.

## Meters

Each machine has **one** Rental Meter. Readings are taken at handover, on a visit and at the end of a term, and a counter never runs backwards unless you mark it as replaced. Use above the included amount becomes an unapproved Billable Event.

## Visits, rounds and shifts

A visit, cleaning round or guard shift is a native **Task** with three extra fields (order, unit, kind). Hours are native **Timesheets**. Types with *Visit every N days* plan their visits ahead, once per date. Take a unit out of service with a Block; finishing the repair puts it back.

## Waitlist, templates and packages

If an item is fully booked, add the customer to the **Waitlist**: they are told when it frees up. Save an order as a **Booking Template**, and sell lines at one price with a **Package**.
