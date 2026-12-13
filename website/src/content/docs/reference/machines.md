---
title: "Printers and copiers design"
---


How to set up a copier lease, step by step, and how each choice changes the invoices.

## 1. Brands, models and parts (Machines page)
- **Brands and models**: loaded once on install (Kyocera, Xerox, Canon, HP, Ricoh, Sharp, Konica Minolta, Brother, Epson, Toshiba, Lexmark, Samsung, OKI, Pantum and more). Add your own brand or model there. Picking a model on a machine fills its print type.
- **Spare parts**: toners by colour, drum, fuser, rollers, transfer belt, waste box, maintenance kit. Map each to the ERPNext stock Item you really keep, or press Make Item. Mapped parts are used on visits and tasks (`machines.parts_for_unit` lists the ones that fit a machine's print type, brand and model).
- **Invoice line text**: see section 4.

## 2. The machine
A Rental Unit has `print_type` (Mono or Colour), `brand` and `model_name`, and one meter of kind Pages (F269). A contract can hold both kinds.

## 3. The contract
- Each allocation row has its own **rent** (`rate_override`), **allowance** (`included_allowance`) and **over-use rate** (`overage_rate`). Blank means the contract's own value. A colour machine can have 500 free pages at 0.50 a page, a mono machine 2,000 at 0.10, on one contract.
- When any row has its own allowance or rate, over-use is priced per machine (tiers apply to rows without their own rate, the minimum charge applies per machine) and one over-use charge is queued for each machine. The charge carries the machine, so invoice lines name it.
- **Invoice layout** (contract field):
  - Standard: as before.
  - Per machine: one rent invoice and one over-use invoice for each machine (60 machines, 60 + 60). A booking with several machines is split by line.
  - Rent and over copies separate: one rent invoice for the whole contract, one over-use invoice, a row per machine.
  - Combined: one invoice with the rent rows and the over-use rows. If no rent is left to bill, over-use goes out on its own.
- **Timing**: rent is in advance or in arrears (billing plan `timing`); over-use is billed only after its period ends (the charge is dated the last day of the period).
- Over-use is never on the Sales Order. The order carries the rent lines; over-use lives on the invoice.
- Pooled allowances (scope Pooled, no per-machine terms) give one contract-level charge; a Per machine layout then has no machine to split it by.

## 4. Items and text
- **Items**: `rent_item` and `overage_item` on the contract, else on the Rental Type, else the Item of the rental item (rent) or the event type (over-use).
- **Text**: a template with placeholders in curly braces, looked up on the contract, then the Rental Type, then Rental Settings. Empty keeps the built-in text.
  - Rent line: `{unit} {item} {brand} {model} {serial} {print_type} {contract} {customer} {site} {booking} {qty} {period_from} {period_to} {period} {amount}`
  - Over-use line: the same without booking and quantity, plus `{start_reading} {end_reading} {used} {allowance} {extra} {rate} {meter_unit}`
  - An unknown name is kept as typed so the mistake is visible; the Machines page warns while you type.

## 5. Renewal
The Renewal tab on the contract shows the next term and, for each machine, the current and proposed rent, allowance and over-use rate. Rent follows the indexation percent; allowance and rates stay unless edited. `contract.renew_now` accepts `prices` ({allocation row: {field: value}, "contract": {...}}). The new contract gets a comment naming what was set.

## Limits
- Per machine rent invoices follow the bookings of the contract; the over-use machine split needs per-unit scope or per-machine terms.
- A customer-wide invoice batch (F049) still holds rows until its batch day; the layout applies when they go out.

## Implementation notes

Printer and copier batch (F297 to F305, 2026-12-07, PR 83): design and setup steps in `website/src/content/docs/reference/machines.md`. Rental Unit `print_type`, `brand`, `model_name` (picking a model fills the print type); brand, model and spare part catalogue loaded on install (`machines.install_catalogue`); allocation rows carry their own rent, allowance and over-use rate (`meter_periods.unit_terms`), over-use is then priced and queued per machine; contract `invoice_layout` (Standard, Per machine, Rent and over copies separate, Combined); invoice line text templates on Settings, type and contract (`services/setup/line_text.py`); renewal preview with new prices per machine (`contract.renewal_preview`, `renew_now`, Renewal tab on the contract page). Page `MachinesPage.vue` (Brands and models, Spare parts with ERPNext Item mapping, Invoice line text). Screens `machines-brands-f303`, `machines-parts-f304`, `machines-line-text-f301`, `contract-machine-prices-f298`, `contract-layout-f299`, `contract-renewal-f302`. Spec `e2e/quality-machines.spec.js` (added with the niche reports batch).
